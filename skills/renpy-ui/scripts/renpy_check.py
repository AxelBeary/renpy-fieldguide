#!/usr/bin/env python3
"""Ren'Py 脚本启发式静态检查（renpy-ui / renpy-script 共用）。

检查项（都是 lint 不覆盖或 AI 高频错误）：
- screen 块内出现脚本语句（say/jump/call/show/scene/play/menu/while）；含裸字符串/角色台词式 say
- label 顶层出现 screen 组件语句（vbox/textbutton/frame/...）
- Python 2 残留（print 语句、xrange、iteritems、raw_input、unicode( ）
- Tab 缩进
- 重复 label / screen 定义（**跨文件**全局判定；screen 按 variant 归组——
  官方模板的同名多 variant 双版式合法不报）；同名 style 重复为 **WARN**（只认
  顶层缩进 0 的定义语句；screen/ATL 内的 `style x` 是属性行不是定义）。官方模板
  大量合法重定义同名 style（gui/screens.rpy 的 input 等，属性合并语义），故不设
  ERROR；WARN 提示后一次属性可能静默覆盖前一次。块/单行 kind 归组，
  `style x is y`（单行）+ `style x:`（属性块）的官方惯用同名组合不算重复）
- 空 ATL 块（show x: 后无内容，Ren'Py 8.2+ 报错）
- 对话行内出现 ATL 关键字（linear/ease 开头的行被误当对话）
- menu 块结构（菜单项层只允许 选项/caption/set/if；演出语句混入菜单项层即 ERROR；menu 无真选项即 ERROR）
- 特殊 screen 必需 id：say 必含 id "what"，input 必含 id "input"（nvl 排除：
  官方模板 nvl 用变量形式 id d.what_id 传 id，字面量检查不适用）
- CLI 路径不存在 → ERROR（防“目录打错却静默 0 问题”的假绿灯）

用法：
  python renpy_check.py <game目录或.rpy文件>... [--json]

退出码：有 ERROR 为 1，否则 0。WARN 不影响退出码。
"""

import json
import re
import sys
from pathlib import Path

SCREEN_ONLY_FORBIDDEN = {
    "jump", "call", "show", "scene", "hide", "play", "queue", "stop",
    "menu", "pause", "while", "window show", "window hide",
}
SCREEN_COMPONENTS = {
    "vbox", "hbox", "fixed", "grid", "frame", "text", "textbutton",
    "imagebutton", "button", "bar", "vbar", "viewport", "vpgrid",
    "input", "key", "timer", "mousearea", "imagemap", "hotspot",
    "side", "null", "drag", "draggroup", "add", "transclude", "has",
}
ATL_KEYWORDS = ("linear ", "ease ", "easein ", "easeout ", "parallel ", "repeat")
PY2_PATTERNS = [
    (re.compile(r"^\s*print\s+[^(=].*$"), "Python2 print 语句（8.x 需 print()）"),
    (re.compile(r"\bxrange\s*\("), "xrange（Py3 用 range）"),
    (re.compile(r"\.iteritems\s*\("), "iteritems（Py3 用 items()）"),
    (re.compile(r"\braw_input\s*\("), "raw_input（Py3 用 input）"),
    (re.compile(r"\bunicode\s*\("), "unicode()（Py3 直接用 str）"),
]
# label 定义必须形如 `label 名字:` 或 `label 名字(参数):`；
# 屏幕内的按钮属性 `label _("...")` 不是定义，不得误判（否则跨文件重复误报刷屏）
DEF_LABEL = re.compile(r"^label\s+([A-Za-z_]\w*)\s*(\([^)]*\))?\s*:")
DEF_SCREEN = re.compile(r"^screen\s+([A-Za-z_]\w*)")
# `screen x(): variant "touch"` 同行 variant 形式（screens.html：variant 是 screen 的设备变体标记）
DEF_SCREEN_INLINE_VARIANT = re.compile(r"^screen\s+[A-Za-z_]\w*[^:]*:\s*variant\s+(.+?)\s*$")
# screen 块顶层的 variant 语句行
VARIANT_LINE = re.compile(r"^\s*variant\s+(.+?)\s*$")
# style 语句：`style x:`（块）/ `style x is y`（单行继承）/ `style x is y:`（块带继承）。
# 官方模板惯用「单行 is 父类 + 冒号块属性」的同名组合，重复判定按 块(block)/单行(stmt) 分 kind
DEF_STYLE = re.compile(r"^style\s+([A-Za-z_]\w*)")
STYLE_BLOCK = re.compile(r"^style\s+[A-Za-z_]\w*[^:]*:")
TRANSFORM_DEF = re.compile(r"^transform\s+[A-Za-z_]")
SAY_LINE = re.compile(r"^[A-Za-z_]\w*\s+[\"']")
MENU_ITEM_CLAUSES = {"set", "if", "elif", "else"}


def strip_line(line: str) -> str:
    """去掉注释与引号内容，用于关键字判断（尽力而为）。"""
    s = line
    # 简单处理：先去字符串，再去 # 注释（# 在字符串外才有效，这里够用）
    s = re.sub(r'"(?:[^"\\]|\\.)*"', '""', s)
    s = re.sub(r"'(?:[^'\\]|\\.)*'", "''", s)
    idx = s.find("#")
    if idx >= 0:
        s = s[:idx]
    return s.strip()


def block_kind_of(name: str) -> str:
    if DEF_LABEL.match(name):
        return "label"
    if DEF_SCREEN.match(name):
        return "screen"
    return "other"


# 特殊 screen 的必需 id（screen_special.html：say 的 what、input 的 input 为 "must"——
# 缺失不报解析错，但自动前进/CTC 静默失效。nvl 不查：官方模板用 `id d.what_id` 变量形式
# 传给子 screen nvl_dialogue，字面量检查必然误报）
SPECIAL_REQUIRED_IDS = {"say": "what", "input": "input"}


def _screen_variants(lines: list, def_ln: int) -> list:
    """收集 screen 块顶层的 variant 语句（缩进深于定义行的 `variant ...` 行）。
    def_ln 为定义行号（1 基）。返回 strip 后小写的表达式文本列表。"""
    def_line = lines[def_ln - 1]
    def_indent = len(def_line) - len(def_line.lstrip())
    out = []
    for raw in lines[def_ln:]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        ind = len(raw) - len(raw.lstrip())
        if ind <= def_indent:
            break
        m = VARIANT_LINE.match(raw)
        if m:
            out.append(m.group(1).strip().lower())
    return out


def _check_special_ids(entry: tuple, path: Path, problems: list) -> None:
    name, start_ln, _indent, seen_ids = entry
    required = SPECIAL_REQUIRED_IDS[name]
    if required not in seen_ids:
        problems.append(
            (str(path), start_ln, "ERROR",
             f"screen '{name}' 缺少必需 id \"{required}\"（screen_special.html：must；"
             f"缺失不报解析错，但自动前进/CTC/NVL 当前行更新会静默失效）"))


def check_file(path: Path, problems: list, seen_labels: dict, screen_defs: dict,
               seen_styles: dict, char_defs: set) -> None:
    try:
        # utf-8-sig：兼容带 BOM 的文件（否则首行 label/define 会被 \uf0eff 吞掉导致漏判）
        raw = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        # 非 UTF-8 文件（如 GBK）：用本机中文环境编码兜底读，字符级检查才有意义
        try:
            raw = path.read_text(encoding="gb18030")
        except Exception as e:
            problems.append((str(path), 0, "ERROR", f"无法读取文件（既非 UTF-8 也非 GB18030）: {e}"))
            return
    except Exception as e:
        problems.append((str(path), 0, "ERROR", f"无法读取文件: {e}"))
        return

    lines = raw.splitlines()
    block_stack = []  # (kind, indent)
    prev_unbalanced = False  # 上一非空行括号/花括号未闭合 → 本行是多行表达式续行
    open_special = []  # (screen名, 起始行, 起始缩进, 块内已见 id 集合)

    for i, line in enumerate(lines, 1):
        if "\t" in line[: len(line) - len(line.lstrip())]:
            problems.append((str(path), i, "ERROR", "Tab 缩进（Ren'Py 要求空格）"))

        code = strip_line(line)
        if not code:
            continue
        indent = len(line) - len(line.lstrip())

        # 维护块栈
        while block_stack and block_stack[-1][1] >= indent:
            block_stack.pop()
        # 特殊 screen 块结束：校验必需 id
        while open_special and open_special[-1][2] >= indent:
            _check_special_ids(open_special.pop(), path, problems)
        m_label = DEF_LABEL.match(code)
        m_screen = DEF_SCREEN.match(code)
        if m_label:
            name = m_label.group(1)
            if name in seen_labels:
                problems.append((str(path), i, "ERROR", f"label '{name}' 重复定义（上次: 行{seen_labels[name]}）"))
            else:
                seen_labels[name] = i
            block_stack.append(("label", indent))
            continue
        if m_screen:
            name = m_screen.group(1)
            # 重名判定挪到 main 聚合做（variant 感知）：这里只登记 (文件, 行, variant 集合)，
            # 同名不同 variant 的官方双版式（手机/桌面两版）不是重复
            variants = set(_screen_variants(lines, i))
            m_iv = DEF_SCREEN_INLINE_VARIANT.match(code)
            if m_iv:
                variants.add(m_iv.group(1).strip().lower())
            screen_defs.setdefault(name, []).append((str(path), i, tuple(sorted(variants))))
            block_stack.append(("screen", indent))
            # 特殊 screen 的必需 id：块结束时校验（screen_special.html：say 的 what 与 input
            # 的 input 为 must；nvl 用变量形式传 id，不适用字面量检查）
            if name in SPECIAL_REQUIRED_IDS:
                open_special.append((name, i, indent, set()))
            continue
        if TRANSFORM_DEF.match(code) or re.match(r"^(init|python|image|define|default)\b", code) or (
                indent == 0 and DEF_STYLE.match(code)):
            # 同名 style 重复定义（SKILL 第 9 条的“静默叠加”风险）：WARN 级。
            # ① 只认顶层缩进 0 的定义——screen/ATL 内的 `style <名>` 是属性行
            #    （如 tutorial indepth_style.rpy:247 `style style` 给 frame 设属性），不是定义；
            # ② 级别 WARN 而非 ERROR——官方模板大量顶层合法重定义同名 style
            #    （gui/screens.rpy:194 的 style input: 重定义行16，属性合并语义），
            #    ERROR 会让所有官方工程红灯；但后定义属性静默覆盖前一次，值得提示。
            # ③ 按 块/单行 kind 分组：`style x is y`（单行）+ `style x:`（属性块）
            #    的官方惯用同名组合不算重复。
            m_style = DEF_STYLE.match(code) if indent == 0 else None
            if m_style:
                sname = m_style.group(1)
                kind = "block" if STYLE_BLOCK.match(code) else "stmt"
                key = (sname, kind)
                if key in seen_styles:
                    opath, oln = seen_styles[key]
                    where = f"行{oln}" if opath == str(path) else f"{opath}: 行{oln}"
                    problems.append(
                        (str(path), i, "WARN",
                         f"style '{sname}' 重复{kind}定义（上次: {where}）；后一次的属性会静默覆盖前一次（官方模板常用此法分块定义，确认是否有意）"))
                else:
                    seen_styles[key] = (str(path), i)
            block_stack.append(("other", indent))
            continue

        # 当前所处块类型
        cur_kind = block_stack[-1][0] if block_stack else "other"
        # 收集特殊 screen 块内出现的 id 属性（id "what" / id "input" 等，引号形式）
        if open_special:
            for m in re.finditer(r'\bid\s+(["\'])([A-Za-z0-9_]+)\1', line):
                open_special[-1][3].add(m.group(2))
        # show/scene 的冒号块：内容是合法 ATL，作为独立上下文压栈（screen 内 show 仍属违规，不压栈）
        if cur_kind != "screen" and re.match(r"^(show|scene)\s+[A-Za-z0-9_ ]+?:\s*$", code):
            block_stack.append(("atl", indent))
            continue
        first_word = code.split()[0].rstrip(":") if code.split() else ""
        two_words = " ".join(code.split()[:2])

        # screen 块内禁脚本语句
        if cur_kind == "screen":
            if two_words in SCREEN_ONLY_FORBIDDEN or first_word in SCREEN_ONLY_FORBIDDEN:
                problems.append(
                    (str(path), i, "ERROR",
                     f"screen 块内出现脚本语句 '{first_word}'（screen 是声明式，禁止 say/jump/call/show/scene/play/menu/while）"))
            # screen 块内禁 say：裸字符串旁白（排除多行表达式续行），或「已知角色名 + 字符串」台词；
            # 屏幕属性（keysym "…" / label "…" / text "…" 等）不是 say，不得误报
            elif code[:1] in ('"', "'") and not prev_unbalanced:
                problems.append(
                    (str(path), i, "ERROR",
                     "screen 块内出现 say（裸字符串旁白）；screen 是声明式，对话只能写在 label 内"))
            elif SAY_LINE.match(code) and first_word in char_defs:
                problems.append(
                    (str(path), i, "ERROR",
                     f"screen 块内出现 say（角色 '{first_word}' 的台词）；screen 是声明式，对话只能写在 label 内"))
        # label 块内禁组件语句（show image 可能带 at/with，先排除 'add'）
        if cur_kind == "label" and first_word in SCREEN_COMPONENTS and first_word not in ("add",):
            # show image 可能带 at/with，先排除 'add'
            problems.append(
                (str(path), i, "WARN",
                 f"label 块内出现界面组件语句 '{first_word}'（组件只能写在 screen 内）"))

        # 对话行内 ATL 关键字（常见：把 transform 语句写进 label 对话位置）
        if cur_kind == "label" and any(code.startswith(k) for k in ATL_KEYWORDS):
            problems.append(
                (str(path), i, "ERROR",
                 f"label 块内出现 ATL 语句 '{first_word}'（ATL 只能出现在 transform 定义、image/show/scene 的 at 或冒号块内）"))

        # Py2 残留
        for pat, msg in PY2_PATTERNS:
            if pat.search(line) and not re.match(r'^\s*#', line):
                problems.append((str(path), i, "WARN", msg))

        prev_unbalanced = (code.count("[") > code.count("]")
                           or code.count("(") > code.count(")")
                           or code.count("{") > code.count("}")
                           or code.endswith(","))

    # 文件结束仍开着的特殊 screen（无更深缩进行可触发收尾）也要校验
    while open_special:
        _check_special_ids(open_special.pop(), path, problems)

    # 空 ATL 块检查：`show xxx:` / `scene xxx:` 冒号后必须紧跟内容（允许中间有注释/空行）
    for i, line in enumerate(lines, 1):
        code = strip_line(line)
        if re.match(r"^(show|scene)\s+[A-Za-z0-9_ ]+?:\s*$", code):
            cur_indent = len(line) - len(line.lstrip())
            nxt, nxt_indent = "", -1
            for raw in lines[i:]:  # lines[i] 是下一行（0 基）
                if not raw.strip() or (strip_line(raw) == "" and raw.lstrip().startswith("#")):
                    continue
                nxt = raw
                nxt_indent = len(raw) - len(raw.lstrip())
                break
            if not nxt.strip() or nxt_indent <= cur_indent:
                problems.append(
                    (str(path), i, "ERROR",
                     f"空 ATL 块：'{code.strip()}' 的冒号后没有内容（Ren'Py 8.2+ 直接报错）"))

    # menu 块结构检查：菜单项层（menu 缩进+4）只允许 选项/caption/set/if；
    # 演出等脚本语句混入菜单项层 = 缩进/位置错误（真实事故形状）；menu 必须至少一个真选项
    for i, line in enumerate(lines, 1):
        code = strip_line(line)
        if not re.match(r"^menu\b.*:\s*$", code):
            continue
        menu_indent = len(line) - len(line.lstrip())
        item_indent = menu_indent + 4
        n_choice = 0
        last_choice_indent = None
        for j in range(i, len(lines)):
            raw = lines[j]
            if not raw.strip() or raw.lstrip().startswith("#"):
                continue
            ind = len(raw) - len(raw.lstrip())
            if ind <= menu_indent:
                break
            c = strip_line(raw)
            if not c:
                continue
            ln = j + 1
            if ind == item_indent:
                if c[:1] in ('"', "'") and c.endswith(":"):
                    n_choice += 1
                    last_choice_indent = ind
                elif c[:1] in ('"', "'"):
                    pass  # caption（裸字符串、无冒号无 block）：合法，运行时 action=None 自动灰且不可点
                elif SAY_LINE.match(c):
                    pass  # say-menuitem（menu 内先一句角色台词再列选项）：合法，每个 menu 至多一个
                elif c.split()[0].rstrip(":") in MENU_ITEM_CLAUSES:
                    pass
                else:
                    problems.append(
                        (str(path), ln, "ERROR",
                         f"menu 块菜单项层出现非法行 '{c.split()[0]}'（菜单项只能是 选项/caption/set/if；"
                         "演出语句请放进选项 block 内并比选项行更深缩进）"))
            elif last_choice_indent is not None and ind <= last_choice_indent:
                problems.append(
                    (str(path), ln, "ERROR",
                     f"menu 块内语句缩进异常（行 '{c[:24]}' 未深于选项行）"))
        if n_choice == 0:
            problems.append(
                (str(path), i, "ERROR", "menu 没有任何真选项（带 block 的选项）；Ren'Py 解析期即报错"))

    # 通用缩进一致性：非块语句（行尾无冒号）后面不得紧跟更深缩进行
    # （Ren'Py 报 Indentation mismatch 的真因；括号未闭合的多行表达式豁免）
    for i, line in enumerate(lines, 1):
        code = strip_line(line)
        if not code or code.endswith(":") or code[:1] == "#":
            continue
        if code.count("[") > code.count("]") or code.count("(") > code.count(")") \
                or code.count("{") > code.count("}"):
            continue
        cur_indent = len(line) - len(line.lstrip())
        for raw in lines[i:]:
            if not raw.strip() or raw.lstrip().startswith("#"):
                continue
            nxt_indent = len(raw) - len(raw.lstrip())
            if nxt_indent > cur_indent:
                problems.append(
                    (str(path), i, "ERROR",
                     f"缩进异常：非块语句 '{code[:28]}' 后出现更深缩进行"
                     "（Ren'Py 报 Indentation mismatch；若该行本应在 menu/选项 block 内，请补缩进）"))
            break


def main() -> int:
    if set(sys.argv[1:]) & {"-h", "--help"}:
        print(__doc__)
        return 0
    args = [a for a in sys.argv[1:] if a != "--json"]
    as_json = "--json" in sys.argv
    targets = []
    cli_problems = []
    for a in args:
        p = Path(a)
        if p.is_dir():
            targets.extend(sorted(p.rglob("*.rpy")))
        elif p.is_file():
            targets.append(p)
        else:
            # 路径不存在必须报错退出，防“目录打错却静默 0 问题”的假绿灯
            cli_problems.append((str(a), 0, "ERROR", f"路径不存在: {a}"))
    if not targets and not cli_problems:
        print("未找到任何 .rpy 文件。用法: python renpy_check.py <game目录或.rpy文件>... [--json]", file=sys.stderr)
        return 2

    problems = []
    seen_labels: dict = {}
    screen_defs: dict = {}   # screen 名 -> [(文件, 行, variant 元组)]
    seen_styles: dict = {}   # (style 名, kind) -> (文件, 行)
    # 先扫一遍收集 Character 定义，供 screen 内 say 精确判定（避免把 keysym/label 等属性误报为台词）
    char_defs: set = set()
    char_re = re.compile(r"^\s*define\s+([A-Za-z_]\w*)\s*=\s*Character\(")
    for t in targets:
        try:
            for ln in t.read_text(encoding="utf-8-sig", errors="replace").splitlines():
                m = char_re.match(ln)
                if m:
                    char_defs.add(m.group(1))
        except Exception:
            pass
    for t in targets:
        check_file(t, problems, seen_labels, screen_defs, seen_styles, char_defs)

    # screen 重复定义（variant 感知聚合判定）：同 (名, variant 集合) 的第二次定义才是重复；
    # 同名不同 variant 的双版式（官方模板手机/桌面两版）合法不报
    for name, defs in sorted(screen_defs.items()):
        by_var: dict = {}
        for fpath, ln, variants in defs:
            by_var.setdefault(variants, []).append((fpath, ln))
        for variants, locs in by_var.items():
            if len(locs) > 1:
                f0, l0 = locs[0]
                f1, l1 = locs[1]
                where = f"行{l0}" if f0 == f1 else f"{f0}: 行{l0}"
                extra = f"；两处 variant 相同（{', '.join(variants)}）" if variants else ""
                problems.append((f1, l1, "ERROR",
                                 f"screen '{name}' 重复定义（上次: {where}）{extra}"))

    # jump/call 目标存在性（跨文件）：目标缺失 = 运行即崩；
    # 下划线开头（多为 SDK/模板内部 label）降为 WARN；动态跳转 jump/call expression 不查
    jump_re = re.compile(r"^\s*(jump|call)\s+(?!screen\b|expression\b)([A-Za-z_]\w*)")
    for t in targets:
        try:
            tlines = t.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        except Exception:
            continue
        for i, ln in enumerate(tlines, 1):
            m = jump_re.match(strip_line(ln))
            if not m:
                continue
            tgt = m.group(2)
            if tgt in seen_labels:
                continue
            lv = "WARN" if tgt.startswith("_") else "ERROR"
            problems.append(
                (str(t), i, lv,
                 f"{m.group(1)} 目标 '{tgt}' 不存在任何 label 定义（运行即崩；动态跳转请用 jump/call expression）"))
    problems = cli_problems + problems

    errors = [p for p in problems if p[2] == "ERROR"]
    warns = [p for p in problems if p[2] == "WARN"]

    if as_json:
        print(json.dumps({
            "errors": [{"file": f, "line": ln, "message": m} for f, ln, lv, m in errors],
            "warnings": [{"file": f, "line": ln, "message": m} for f, ln, lv, m in warns],
            "error_count": len(errors), "warning_count": len(warns),
        }, ensure_ascii=False, indent=2))
    else:
        for f, ln, lv, m in problems:
            print(f"{f}:{ln}: {lv}: {m}")
        print(f"\n共 {len(errors)} 个 ERROR，{len(warns)} 个 WARN（检查了 {len(targets)} 个文件）")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
