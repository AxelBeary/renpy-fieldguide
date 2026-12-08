# -*- coding: utf-8 -*-
"""字体覆盖告警：各语译文"实际会渲染的字" × "实际渲染字体"的字码表(cmap) 交叉比对。

定位（2026-09-03 用户拍板）：**告警，不是拦发布的硬闸门**。默认退出码恒为 0，
只打印缺字清单供人工判断；显式加 --strict 时才以退出码 1 失败（供自愿当闸门用）。

为什么必须有这个脚本：Ren'Py **没有自动缺字回退**——字体字码表里没有的码点，
玩家看到的就是空心方块(tofu)。本项目泰语版曾因此把神秘角色的名牌显示成方块
（说话人名是全角问号 U+FF1F，而泰语字体 Sarabun 不含该码点）。

三条硬要求（违反任一条就会误报一片，来自本项目实测）：
1. **必须解析内联 {font=...}...{/font} 段**：制作名单里未翻的中文名是用内联标签
   强制走中文字体渲染的。不剔除就会对 ko/th 报出几十个假缺字（实测 ko 13 / th 48）。
2. **必须排除不渲染的行**：`#` 注释行是原文键、`old "..."` 是 UI 查找键，都不显示给玩家。
3. **必须走 thaic90 护栏**：language 取 thaic90 时引擎会把泰文重编码到私有区 U+F700+
   （见 renpy/text/extras.py 的 thaic90()），此时"译文用字 × cmap"模型整体失真，
   脚本直接拒绝出 PASS，提示需人工核引擎源码分支。

用法：
    python font_coverage.py <game目录>                  # 告警模式（默认）
    python font_coverage.py <game目录> --strict         # 有缺字则退出码 1
    python font_coverage.py <game目录> --lang th_TH     # 只查某一语言
    python font_coverage.py <game目录> --json out.json  # 另存机器可读结果

已知局限（跨项目复用时注意）：
- 不解析 renpy.config.font_name_map 的字体别名；别名项目需先把 style_fonts 写成真实文件名。
- 插值 [var] 的运行时值无法静态判定，只列出变量名供人工确认。
- 只覆盖 style 层的字体设置；screen 内 text 语句自带的 font 属性不在扫描范围。

SCOPE 边界（M21 自述：管什么 / 不管什么）
  管：各语译文「实际会渲染的字」× 「实际渲染字体的 cmap」交叉，产出缺字形清单。
      本批新增 M11：被跳过的注释行/old 行/读取失败**全部计数**（永不静默）；
      M26：量化「被跳过的非渲染行里有多少非 ASCII 字符」——那正是若继承「不跳过」
      习惯就会拿原文汉字去比泰文/韩文字体而产生的**假缺字噪声**，是信息项非闸门。
  不管：不判译文质量、不删任何注释（M26 治理的是「静默跳过导致漏检」，不是删注释）；
      不做码点/标点/术语扫描；thaic90 通路直接拒判（护栏），不猜私有区映射。
      ⚠️ M26 基线容忍注释行增加：M4a（丙路）会给 custom_strings.rpy 补护栏注释，
      新增注释只会让「跳过_注释行」计数上升，本脚本绝不据此判 FAIL/WARN。

INPUTS / OUTPUTS
  输入：<game 目录> [--lang 单语] [--strict] [--json 输出] [--skip-common]
  输出：按语言的缺字形文本清单 + 跳过计数（M11）+ 噪声量化（M26）；可选 --json

EXIT CODES
  0  PASS（无缺字），或 WARN 且非 --strict（告警模式默认不拦发布）
  1  BLOCKED（thaic90 通路/字体找不到，拒出可信判定），或 --strict 下有缺字
  2  配置错误（非有效 game 目录 / 缺 fontTools 依赖）
"""
import io
import os
import re
import sys
import glob
import json
import argparse

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

try:
    from fontTools.ttLib import TTFont
except ImportError:
    print("[font_coverage] 需要 fontTools：pip install fontTools")
    sys.exit(2)

# language 属性取值：只有这些是"码点直通"的，cmap 校验才可信
SAFE_LANGUAGES = {"unicode", "western"}
# 这些取值会重编码或改变字符处理通路，cmap 校验不可信
UNSAFE_LANGUAGES = {"thaic90"}

DEFINE_FONT_RE = re.compile(
    r'^\s*define\s+gui\.(text_font|name_text_font|interface_text_font|'
    r'button_text_font|choice_button_text_font|system_font)\s*=\s*"([^"]+)"')
ASSIGN_FONT_RE = re.compile(
    r'^\s*gui\.(text_font|name_text_font|interface_text_font|'
    r'button_text_font|choice_button_text_font|system_font)\s*=\s*"([^"]+)"')
# language 属性写法有两种：字面量 language "thaic90"，或变量引用 language gui.language。
# 变量引用不是通路取值，须回溯到 gui.language 的 define 值，否则会把 "gui" 误判成通路名。
LANGUAGE_RE = re.compile(r'\blanguage\s+(?:"([a-zA-Z0-9\-]+)"|([A-Za-z_][\w.]*))')
GUI_LANGUAGE_RE = re.compile(r'^\s*define\s+gui\.language\s*=\s*"([^"]+)"')
INLINE_FONT_RE = re.compile(r'\{font=([^}]*)\}(.*?)\{/font\}', re.S)


# ---------------------------------------------------------------- 字体解析

def resolve_font_path(game_dir, value):
    """把 style 里的字体值解析成真实文件路径。

    本项目两种写法都存在：gui.rpy 写裸文件名 "AlibabaPuHuiTi-3-45-Light.otf"，
    style_fonts.rpy 写带目录的 "fonts/Sarabun-Light.ttf"。Ren'Py 的 loader 会在
    多个位置搜索，这里同样做多级兜底，找不到返回 None。
    """
    if not value:
        return None
    base = os.path.basename(value.replace("\\", "/"))
    candidates = [
        os.path.join(game_dir, value),
        os.path.join(game_dir, "fonts", base),
        os.path.join(game_dir, base),
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    hits = glob.glob(os.path.join(game_dir, "**", base), recursive=True)
    return hits[0] if hits else None


_cmap_cache = {}


def font_cmap(path):
    """读字体字码表，返回 {码点: 字形名}。读失败返回 None。"""
    if path not in _cmap_cache:
        try:
            _cmap_cache[path] = TTFont(path, fontNumber=0, lazy=True).getBestCmap()
        except Exception as exc:                                  # noqa: BLE001
            print("  [!] 字体读取失败 %s：%s" % (path, exc))
            _cmap_cache[path] = None
    return _cmap_cache[path]


def collect_fonts(game_dir, lang):
    """返回 {字体角色: (字体值, 真实路径)}：gui.rpy 默认 + tl/<lang>/style_fonts.rpy 覆盖。"""
    fonts = {}
    gui_rpy = os.path.join(game_dir, "gui.rpy")
    if os.path.isfile(gui_rpy):
        for line in open(gui_rpy, encoding="utf-8-sig").read().split("\n"):
            m = DEFINE_FONT_RE.match(line)
            if m:
                fonts[m.group(1)] = m.group(2)
    override = os.path.join(game_dir, "tl", lang, "style_fonts.rpy")
    if os.path.isfile(override):
        for line in open(override, encoding="utf-8-sig").read().split("\n"):
            m = ASSIGN_FONT_RE.match(line)
            if m:
                fonts[m.group(1)] = m.group(2)
    return {role: (val, resolve_font_path(game_dir, val)) for role, val in fonts.items()}


def check_language_pathway(game_dir, lang):
    """thaic90 护栏：返回 (可信?, 说明)。"""
    values = {}
    gui_rpy = os.path.join(game_dir, "gui.rpy")
    if os.path.isfile(gui_rpy):
        for line in open(gui_rpy, encoding="utf-8-sig").read().split("\n"):
            m = GUI_LANGUAGE_RE.match(line)
            if m:
                values["gui.rpy: gui.language"] = m.group(1)
    for p in glob.glob(os.path.join(game_dir, "**", "*.rpy"), recursive=True):
        if os.path.basename(p) == "gui.rpy":
            continue
        try:
            txt = open(p, encoding="utf-8-sig").read()
        except Exception:                                          # noqa: BLE001
            continue
        for i, line in enumerate(txt.split("\n")):
            if "language" not in line or line.strip().startswith("#"):
                continue
            for m in LANGUAGE_RE.finditer(line):
                if m.group(2):
                    continue        # 变量引用（如 gui.language），由上面的 define 扫描负责
                v = m.group(1)
                if v in UNSAFE_LANGUAGES or v not in SAFE_LANGUAGES:
                    key = "%s:%d" % (os.path.relpath(p, game_dir), i + 1)
                    values[key] = v
    bad = {k: v for k, v in values.items() if v in UNSAFE_LANGUAGES}
    odd = {k: v for k, v in values.items()
           if v not in UNSAFE_LANGUAGES and v not in SAFE_LANGUAGES}
    if bad:
        return False, "检测到重编码通路 language=%s（%s）" % (
            sorted(set(bad.values())), ", ".join(sorted(bad)[:3]))
    if odd:
        return True, "检测到非默认通路 language=%s（%s）——不重编码，cmap 校验仍可信，但请人工确认断行/字形行为" % (
            sorted(set(odd.values())), ", ".join(sorted(odd)[:3]))
    return True, "language 通路正常（%s）" % (sorted(set(values.values())) or ["未显式设置"])


# ---------------------------------------------------------------- 文本解析

def visible_chars(body):
    """剥掉不渲染的部分，返回真正会显示的字符列表。

    - {xxx} 标签体不渲染（标签名不是文本）
    - {font=A}...{/font} 整段交给调用方按 A 单独校验，这里跳过
    - [var] 插值运行时才有值，这里跳过
    - \\n \\" 等转义还原成真实字符
    """
    out = []
    i, n = 0, len(body)
    while i < n:
        c = body[i]
        if c == "{":
            j = body.find("}", i)
            if j < 0:
                out.append(c)
                i += 1
                continue
            if body[i + 1:j].startswith("font=") and "{/font}" in body[j:]:
                i = body.index("{/font}", j) + len("{/font}")
                continue
            i = j + 1
            continue
        if c == "[":
            j = body.find("]", i)
            if j >= 0:
                i = j + 1
                continue
        if c == "\\" and i + 1 < n:
            out.append(body[i + 1])
            i += 2
            continue
        out.append(c)
        i += 1
    return out


def iter_rendered_strings(game_dir, lang, skip_stats=None):
    """遍历该语译文中真正会渲染的字符串，产出 (相对路径, 行号, 串体, 是否内联段, 内联字体)。

    M11/M26：被跳过的非渲染行（#注释/old 键/读取失败）写入 skip_stats 计数，
    并统计其非 ASCII 字符数（= 若不跳过会产生的假缺字噪声），永不静默。
    """
    if skip_stats is None:
        skip_stats = {}
    for p in sorted(glob.glob(os.path.join(game_dir, "tl", lang, "**", "*.rpy"),
                              recursive=True)):
        rel = os.path.relpath(p, game_dir)
        try:
            txt = open(p, encoding="utf-8-sig").read()
        except Exception as exc:                                   # noqa: BLE001
            print("  [!] 读取失败 %s：%s" % (rel, exc))
            skip_stats["read_fail"] = skip_stats.get("read_fail", 0) + 1
            continue
        for i, line in enumerate(txt.split("\n"), 1):
            s = line.strip()
            # 注释行 = 原文键；old = UI 查找键。两者都不渲染给玩家。
            # M11：计数（永不静默）；M26：统计被跳过的非 ASCII 字符——若不跳过，
            # 这些原文汉字会被拿去比泰/韩字体 cmap 而产生成片假缺字。
            if s.startswith("#") or s.startswith("old "):
                key = "comment_line" if s.startswith("#") else "old_line"
                skip_stats[key] = skip_stats.get(key, 0) + 1
                nonascii = sum(1 for c in line if ord(c) > 127)
                if nonascii:
                    skip_stats["skipped_nonascii"] = skip_stats.get("skipped_nonascii", 0) + nonascii
                continue
            for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', line):
                body = m.group(1)
                for fm in INLINE_FONT_RE.finditer(body):
                    yield rel, i, fm.group(2), True, fm.group(1)
                yield rel, i, body, False, None


def scan_language(game_dir, lang):
    """返回该语的缺字清单与统计。"""
    fonts = collect_fonts(game_dir, lang)
    if not fonts:
        return {"lang": lang, "error": "未找到任何 gui.*_font 设置", "missing": []}

    # 正文/名牌/界面各角色字体；缺角色回退到 text_font
    def role_font(role):
        for key in (role, "text_font"):
            if key in fonts:
                return fonts[key]
        return next(iter(fonts.values()))

    text_val, text_path = role_font("text_font")
    name_val, name_path = role_font("name_text_font")
    text_cmap = font_cmap(text_path) if text_path else None
    if text_cmap is None:
        return {"lang": lang, "error": "正文字体文件找不到：%s" % text_val, "missing": []}
    name_cmap = font_cmap(name_path) if name_path else text_cmap

    inline_cmaps = {}
    stats = {"chars": set(), "inline_chars": set(), "interp": set(),
             "files": 0, "strings": 0}
    skip_stats = {}   # M11/M26：被跳过的非渲染行计数
    missing = {}     # (ch, 缺它的字体) -> [(文件, 行号, 次数)]
    stats["files"] = len(glob.glob(os.path.join(game_dir, "tl", lang, "**", "*.rpy"),
                                   recursive=True))

    for rel, lineno, body, is_inline, inline_font in iter_rendered_strings(game_dir, lang, skip_stats):
        stats["strings"] += 1
        for im in re.finditer(r'\[([^\]]*)\]', body):
            stats["interp"].add(im.group(1))
        chars = visible_chars(body)
        if is_inline:
            # 内联段用它自己指定的字体校验
            key = os.path.basename(inline_font.strip())
            if key not in inline_cmaps:
                ip = resolve_font_path(game_dir, inline_font.strip())
                inline_cmaps[key] = font_cmap(ip) if ip else None
                if inline_cmaps[key] is None:
                    print("  [!] %s 内联字体找不到：%s" % (lang, inline_font))
            cmap = inline_cmaps.get(key)
            if cmap is None:
                continue
            for ch in chars:
                if ord(ch) > 127:
                    stats["inline_chars"].add(ch)
                    if ord(ch) not in cmap:
                        missing.setdefault((ch, key), []).append((rel, lineno))
            continue

        # 说话人名走 name 字体、正文走 text 字体；两者相同则只按 text 判
        for ch in chars:
            if ord(ch) <= 127:
                continue
            stats["chars"].add(ch)
            if ord(ch) not in text_cmap:
                missing.setdefault((ch, os.path.basename(text_val)), []).append((rel, lineno))
            elif name_cmap is not text_cmap and ord(ch) not in name_cmap:
                missing.setdefault((ch, os.path.basename(name_val) + "(名牌)"), []).append((rel, lineno))

    out = []
    for (ch, fontname), where in sorted(missing.items(), key=lambda kv: -ord(kv[0][0])):
        out.append({
            "char": ch, "codepoint": "U+%04X" % ord(ch), "missing_in": fontname,
            "occurrences": len(where),
            "where": ["%s:%d" % w for w in sorted(set(where))][:8],
        })
    return {
        "lang": lang,
        "fonts": {r: v for r, (v, _) in fonts.items()},
        "stats": {"非ASCII用字": len(stats["chars"]),
                  "内联段用字": len(stats["inline_chars"]),
                  "插值变量": len(stats["interp"]),
                  "译文文件": stats["files"], "串数": stats["strings"],
                  "跳过_注释行": skip_stats.get("comment_line", 0),
                  "跳过_old行": skip_stats.get("old_line", 0),
                  "读取失败": skip_stats.get("read_fail", 0),
                  "跳过_非ASCII噪声字符": skip_stats.get("skipped_nonascii", 0)},
        "interp": sorted(stats["interp"]),
        "missing": out,
    }


# ---------------------------------------------------------------- 主流程

def main():
    ap = argparse.ArgumentParser(description="各语译文用字 × 实际字体 cmap 交叉告警")
    ap.add_argument("game_dir", help="game 目录路径")
    ap.add_argument("--lang", help="只查某一语言（如 th_TH）")
    ap.add_argument("--strict", action="store_true",
                    help="严格模式：有缺字则退出码 1（默认告警模式恒 0）")
    ap.add_argument("--json", help="把结果另存为 JSON")
    ap.add_argument("--skip-common", action="store_true",
                    help="忽略 tl/<lang>/common.rpy（引擎公共词条，多为开发工具，非正片可见）")
    args = ap.parse_args()

    game_dir = os.path.abspath(args.game_dir.rstrip("/\\"))
    if not os.path.isdir(os.path.join(game_dir, "tl")):
        print("[font_coverage] 不是有效的 game 目录（无 tl/）：%s" % game_dir)
        sys.exit(2)

    langs = [args.lang] if args.lang else sorted(
        d for d in os.listdir(os.path.join(game_dir, "tl"))
        if os.path.isdir(os.path.join(game_dir, "tl", d)) and d != "None")

    print("=" * 74)
    print("字体覆盖告警  game=%s  语言=%d 个  模式=%s"
          % (game_dir, len(langs), "STRICT(可拦)" if args.strict else "告警(不拦发布)"))
    print("=" * 74)

    results, blocked, total_missing = [], [], 0
    for lang in langs:
        ok, note = check_language_pathway(game_dir, lang)
        print("\n== %s ==" % lang)
        if not ok:
            # thaic90 护栏：直接拒出 PASS
            print("  [护栏] 拒绝出 PASS：%s" % note)
            print("         此通路下 cmap 校验不可信，需人工核引擎源码分支"
                  "（renpy/text/extras.py 的 thaic90 会重编码到私有区 U+F700+）。")
            blocked.append(lang)
            results.append({"lang": lang, "blocked": note})
            continue
        print("  [护栏] %s" % note)

        r = scan_language(game_dir, lang)
        results.append(r)
        if r.get("error"):
            print("  [!] %s" % r["error"])
            blocked.append(lang)
            continue
        print("  正文字体：%s" % r["fonts"].get("text_font"))
        if r["fonts"].get("name_text_font") != r["fonts"].get("text_font"):
            print("  名牌字体：%s" % r["fonts"].get("name_text_font"))
        s = r["stats"]
        print("  译文文件 %d 个 / 串 %d 条 / 非ASCII用字 %d 种 / 内联段用字 %d 种 / 插值 %d 个"
              % (s["译文文件"], s["串数"], s["非ASCII用字"], s["内联段用字"], s["插值变量"]))
        # M11/M26：跳过计数与噪声量化（信息项，不驱动退出码；容忍注释行增加）
        print("  [SKIP-M11] 注释行 %d / old 行 %d / 读取失败 %d ｜ [M26] 被跳过行内非ASCII %d 字"
              "（若不跳过=拿原文汉字比泰/韩字体的假缺字噪声）"
              % (s.get("跳过_注释行", 0), s.get("跳过_old行", 0),
                 s.get("读取失败", 0), s.get("跳过_非ASCII噪声字符", 0)))

        miss = r["missing"]
        if args.skip_common:
            _before = len(miss)
            miss = [m for m in miss
                    if not all(w.split(":")[0].replace("\\", "/").endswith("common.rpy")
                               for w in m["where"])]
            _filtered = _before - len(miss)
            if _filtered:
                # M11：整文件跳过（--skip-common）也是跳过，计数不静默
                print("  [SKIP-M11] --skip-common 过滤掉 %d 种缺字形（均在 common.rpy，计数不静默）" % _filtered)
        if not miss:
            print("  >>> 缺字形 0 种  ✅")
            continue
        print("  >>> 缺字形 %d 种  ⚠️" % len(miss))
        total_missing += len(miss)
        for m in miss:
            print("      %r %s  在 %s 中无字形  出现 %d 次  %s"
                  % (m["char"], m["codepoint"], m["missing_in"],
                     m["occurrences"], ", ".join(m["where"])))
            if m["where"] and m["where"][0].split(":")[0].replace("\\", "/").endswith("common.rpy"):
                print("         注：命中在 common.rpy = Ren'Py 引擎公共词条（多为 Interactive"
                      " Director 等开发工具），发行版玩家通常不可见，一般不算风险。")
        if r["interp"]:
            print("      插值变量(运行时值,静态不可判,请人工确认)：%s"
                  % ", ".join(r["interp"][:8]))

    print("\n" + "=" * 74)
    if blocked:
        print("结论：BLOCKED —— %d 个语言无法给出可信判定：%s"
              % (len(blocked), ", ".join(blocked)))
        print("      （护栏拒判不等于没问题，须人工处理后才能谈覆盖）")
        rc = 1
    elif total_missing:
        print("结论：WARN —— 共 %d 种缺字形（详见上方）" % total_missing)
        print("      告警模式不拦发布；请人工逐条判断是玩家可见还是开发词条。")
        rc = 1 if args.strict else 0
    else:
        print("结论：PASS —— 各语译文用字在实际渲染字体中全部有字形")
        rc = 0
    print("=" * 74)

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(results, fh, ensure_ascii=False, indent=2, default=list)
        print("JSON 已写入 %s" % args.json)
    sys.exit(rc)


if __name__ == "__main__":
    main()
