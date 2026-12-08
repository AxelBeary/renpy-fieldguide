#!/usr/bin/env python3
"""Ren'Py 项目资源引用核对脚本（启发式，官方 lint 才是最终权威）。

用法: python check_resources.py <game目录>
扫描范围: game/ 下全部 *.rpy，自动排除 tl/ 翻译目录。
检查内容:
  1. define music.X / sound.X 指向的音频文件是否存在
  2. play/queue 引用的 music.X / sound.X 是否有 define
  3. scene/show 引用的图片能否在 images/ 找到文件或 image/layeredimage 声明
  4. show <layeredimage> attr 的属性是否在 layeredimage 中声明过
  5. hide 的 tag 是否从未声明/显示过（抓拼写错误，如 hide inchaosheng）
  6. 演出残留六查：幕/遮罩、camera 整层变换、音乐通道、粒子等动态对象、循环视频、浮动文字 —— 起而未止
自检: python check_resources.py --selftest
     （六个"起而未止"夹具 + 一个干净夹具；证明六维规则都能命中，不是永远绿也不是永远红）
退出码: 0 已出报告 / 1 路径或参数错误 / 2 残留规则自检失效（此时"零命中"不可信）
"""
import re
import sys
import pathlib

EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif"}
STOP = {"with", "at", "as", "behind", "onlayer", "zorder"}
BUILTIN_IMAGES = {"black", "white"}


# ---------- 6. 演出残留六查（起而未止）----------
# 判据、分级与"什么算红"见本技能 references/residue-lint.md；这里只做启发式的起／止配对。
RES_DIMS = ("幕/遮罩", "相机/图层变换", "音乐/环境音", "粒子/动态对象", "循环视频", "浮动文字")
MASK_TAGS = {"black", "white", "mask", "curtain", "cover", "wipe", "blank", "sheet"}
RES_LABEL_RE = re.compile(r"^label\s+([A-Za-z_][\w.]*)\s*:")
RES_IMAGE_DECL_RE = re.compile(r"^image\s+([A-Za-z_][\w ]*?)\s*[:=]", re.M)


def res_dyn_dims(text_map):
    """声明层动态对象表：image 名 -> 维度（Particles/SnowBlossom 算粒子，带 loop 的 Movie 算循环视频）。"""
    dims = {}
    for t in text_map.values():
        for m in RES_IMAGE_DECL_RE.finditer(t):
            name = " ".join(m.group(1).split())
            head = "\n".join(t[m.end():m.end() + 300].splitlines()[:3])
            if "Particles(" in head or "SnowBlossom(" in head:
                dims[name] = "粒子/动态对象"
            elif "Movie(" in head and "loop" in head:
                dims[name] = "循环视频"
    return dims


def res_split_scopes(text):
    """按顶层 label 切作用域；label 之前的文件顶层区不计——init 期没有推进序，残留无从判"起"。"""
    scopes, cur = [], None
    for lineno, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        m = RES_LABEL_RE.match(line)
        if m:
            cur = (m.group(1), [])
            scopes.append(cur)
            continue
        if line[:1] not in (" ", "\t"):        # 回到顶层 ⇒ 离开当前 label
            cur = None
            continue
        if cur is not None:
            cur[1].append((lineno, s))
    return scopes


def res_layer(words):
    if "onlayer" in words:
        i = words.index("onlayer")
        if i + 1 < len(words):
            return words[i + 1]
    return "master"


def res_close(opens, dim, key, layer=None):
    for i in [i for i, o in enumerate(opens)
              if o["dim"] == dim and o["key"] == key and (layer is None or o["layer"] == layer)][:1]:
        opens.pop(i)


def scan_residue(text_map):
    """六查配对：某 label 作用域内 show/play 起、到作用域末仍未止 ⇒ 记一条提示级。"""
    dyn = res_dyn_dims(text_map)
    out = []
    for p, t in text_map.items():
        for label, stmts in res_split_scopes(t):
            opens = []
            for lineno, s in stmts:
                words = [w.rstrip(":") for w in re.split(r"\s+", s) if w]
                if not words:
                    continue
                head, rest = words[0], words[1:]
                if head == "scene":
                    layer = "master" if not rest or rest[0] == "expression" else res_layer(rest)
                    for i in [i for i, o in enumerate(opens)
                              if o["dim"] != "音乐/环境音" and o["layer"] == layer][::-1]:
                        opens.pop(i)
                    continue
                if head == "camera":
                    if re.match(r"^camera\s*$", s):
                        res_close(opens, "相机/图层变换", "camera")
                    else:
                        opens.append({"dim": "相机/图层变换", "key": "camera", "layer": "master",
                                      "file": p.name, "lineno": lineno,
                                      "detail": "camera 设了整层变换，收尾要一条裸 camera"})
                    continue
                if head == "show" and rest and rest[0] == "layer":
                    res_close(opens, "相机/图层变换", "camera")   # show layer 会复位变换态
                    continue
                if head == "show" and rest and rest[0] == "text":
                    opens.append({"dim": "浮动文字", "key": "text", "layer": res_layer(rest),
                                  "file": p.name, "lineno": lineno,
                                  "detail": "show text 起，未见 hide text"})
                    continue
                if head == "hide":
                    if rest and rest[0] == "text":
                        res_close(opens, "浮动文字", "text")
                    else:
                        tag = rest[0] if rest else ""
                        for dim in ("幕/遮罩", "粒子/动态对象", "循环视频"):
                            res_close(opens, dim, tag)
                    continue
                if head in ("play", "queue"):
                    chan = rest[0] if rest else ""
                    if chan and re.match(r"^[a-z][\w]*$", chan):
                        opens.append({"dim": "音乐/环境音", "key": chan, "layer": "master",
                                      "file": p.name, "lineno": lineno,
                                      "detail": f"{head} {chan} 起播，同一 label 内未见同通道 stop"})
                    continue
                if head == "stop":
                    res_close(opens, "音乐/环境音", rest[0] if rest else "")
                    continue
                if head == "show":
                    tag = rest[0] if rest else ""
                    if tag == "expression":
                        tag = rest[rest.index("as") + 1] if "as" in rest else "expression"
                    dim = None
                    if tag in MASK_TAGS or "Solid(" in s:
                        dim = "幕/遮罩"
                    elif "Particles(" in s or "SnowBlossom(" in s:
                        dim = "粒子/动态对象"
                    elif "Movie(" in s and "loop" in s:
                        dim = "循环视频"
                    elif tag in dyn:
                        dim = dyn[tag]
                    if dim:
                        opens.append({"dim": dim, "key": tag, "layer": res_layer(rest),
                                      "file": p.name, "lineno": lineno,
                                      "detail": f"show {tag} 起而未止（{dim}）"})
            for o in opens:
                out.append({**o, "label": label,
                            "msg": (f"{o['file']}:{o['lineno']} [{o['dim']}] label {label} 内 {o['detail']}"
                                    "；跨 label 才能确认，需人工复核")})
    return out


RES_FIXTURE_DIRTY = """
label dirty:
    show black
    camera at flip
    play music "track.ogg"
    show expression Particles("snow.png") as fx
    show expression Movie("loop.webm", loop=True) as bgmovie
    show text "浮动提示"
    return
"""

RES_FIXTURE_CLEAN = """
label clean:
    show black
    hide black
    camera at flip
    camera
    play music "track.ogg"
    stop music
    show expression Particles("snow.png") as fx
    hide fx
    show expression Movie("loop.webm", loop=True) as bgmovie
    hide bgmovie
    show text "浮动提示"
    hide text
    return
"""


def run_selftest():
    """残留规则自检：脏夹具每一维都必须命中（证明不是死代码），干净夹具必须零命中（证明不是永远红）。"""
    hits = scan_residue({pathlib.Path("dirty.rpy"): RES_FIXTURE_DIRTY})
    false_pos = scan_residue({pathlib.Path("clean.rpy"): RES_FIXTURE_CLEAN})
    print("演出残留六查 规则自检:")
    dead = []
    for d in RES_DIMS:
        n = sum(1 for h in hits if h["dim"] == d)
        if n == 0:
            dead.append(d)
        print(f"  {'[能命中]' if n else '[死代码]'} {d}: 脏夹具 {n} 条")
    print(f"  脏夹具合计 {len(hits)} 条；干净夹具 {len(false_pos)} 条（须为 0）")
    for x in false_pos:
        print("   [误报]", x["msg"])
    if dead:
        print("自检不通过: " + "、".join(dead) + " 在脏夹具上零命中 ⇒ 规则是死代码，扫描报的\"零命中\"不可信")
        return 2
    if false_pos:
        print("自检不通过: 干净夹具被报出残留 ⇒ 配对判据有误报，先修规则再信报告")
        return 2
    print("自检通过: 六维均可命中且干净夹具零命中。")
    return 0


def main():
    if "--selftest" in sys.argv[1:]:
        sys.exit(run_selftest())
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        print("用法: python check_resources.py <game目录> [--selftest]")
        sys.exit(1)
    game = pathlib.Path(sys.argv[1])
    if not game.is_dir():
        print(f"目录不存在: {game}")
        sys.exit(1)

    rpy_files = [p for p in sorted(game.rglob("*.rpy")) if "tl" not in p.parts]
    text_map = {}
    for p in rpy_files:
        text_map[p] = p.read_text(encoding="utf-8", errors="replace")

    problems = []

    # ---------- 1. 音频定义与文件存在性 ----------
    audio_def = {}
    for p, t in text_map.items():
        for m in re.finditer(r'define\s+(music|sound)\.(\w+)\s*=\s*["\']([^"\']+)["\']', t):
            ns, name, fn = m.groups()
            audio_def[f"{ns}.{name}"] = fn
            if not (game / fn).is_file():
                problems.append(f"[音频文件缺失] {p.name}: define {ns}.{name} -> {fn} 文件不存在")

    # ---------- 2. 音频引用 ----------
    for p, t in text_map.items():
        for m in re.finditer(r'\b(?:play|queue)\s+(?:music|sound)\s+(music|sound)\.(\w+)', t):
            key = f"{m.group(1)}.{m.group(2)}"
            if key not in audio_def:
                lineno = t[:m.start()].count("\n") + 1
                problems.append(f"[音频未定义] {p.name}:{lineno} 引用 {key} 但没有 define")

    # ---------- 3. 图片名库（images/ 下文件名即图片名） ----------
    images_dir = game / "images"
    image_stems = set()
    if images_dir.is_dir():
        for f in images_dir.rglob("*"):
            if f.is_file() and f.suffix.lower() in EXTS:
                image_stems.add(f.stem)

    # ---------- 4. 声明的 image / layeredimage 及其属性 ----------
    declared = set()
    layered = {}  # layeredimage 名 -> 属性集合
    for p, t in text_map.items():
        for m in re.finditer(r'^(?:image|layeredimage)\s+([A-Za-z_][\w ]*?)\s*:', t, re.M):
            declared.add(m.group(1).strip())
        cur = None
        for line in t.splitlines():
            stripped = line.strip()
            if line and line[0] not in (" ", "\t"):
                m2 = re.match(r'layeredimage\s+([A-Za-z_]\w*)\s*:', stripped)
                cur = m2.group(1) if m2 else None
                if cur:
                    layered.setdefault(cur, set())
                continue
            if cur:
                m3 = re.match(r'attribute\s+([A-Za-z_]\w*)', stripped)
                if m3:
                    layered[cur].add(m3.group(1))

    # ---------- 5. scene/show/hide 引用 ----------
    for p, t in text_map.items():
        for lineno, line in enumerate(t.splitlines(), 1):
            s = line.strip()
            m = re.match(r'(scene|show|hide)\s+(.+)$', s)
            if not m:
                continue
            verb, rest = m.groups()
            if rest.startswith("screen"):
                continue
            words = []
            for w in re.split(r'\s+', rest):
                w = w.rstrip(":")
                if not w or w in STOP or w.startswith("("):
                    break
                words.append(w)
            if not words:
                continue

            if words[0] == "text":
                continue        # show/hide text 是文本图像（ParameterizedText），不归"图片未找到"管

            if verb == "hide":
                tag = words[0]
                known_tags = {n.split()[0] for n in declared} | \
                             {n.split()[0] for n in image_stems} | BUILTIN_IMAGES
                if tag not in known_tags:
                    problems.append(
                        f"[hide tag 可疑] {p.name}:{lineno} hide {tag} —— 找不到该 tag 的图片，疑似拼写错误")
                continue

            matched = False
            for n in range(len(words), 0, -1):
                name = " ".join(words[:n])
                if name in declared or name in image_stems or name in BUILTIN_IMAGES:
                    tag = words[0]
                    # 只有当"仅 tag 匹配、后续词都是属性"时才做属性校验，
                    # 避免把多词图片名（如 cg day01 drink）的后缀误判为属性
                    if tag in layered and n == 1 and len(words) > 1:
                        for a in words[1:]:
                            if a not in layered[tag]:
                                problems.append(
                                    f"[未知立绘属性] {p.name}:{lineno} {verb} {name} {' '.join(words[1:])} —— "
                                    f"属性 {a} 未在 layeredimage {tag} 中声明（开发模式下会显示警告文字，发布版静默回退默认表情）")
                    matched = True
                    break
            if not matched:
                if words[0] in ("bg", "cg"):
                    continue  # show bg / show cg 特例（指当前背景/CG），跳过
                ref = " ".join(words)
                problems.append(f"[图片未找到] {p.name}:{lineno} {verb} {ref} —— images/ 无同名文件且无声明")

    print(f"扫描完成: {len(rpy_files)} 个 rpy 文件, {len(image_stems)} 个图片文件, {len(audio_def)} 个音频定义。")
    if problems:
        print(f"\n发现 {len(problems)} 处疑似问题:")
        for x in problems:
            print(" -", x)
    else:
        print("资源引用干净，未发现疑似问题。")
    residue = scan_residue(text_map)
    print(f"\n演出残留六查（提示级）: {len(residue)} 条起而未止")
    for d in RES_DIMS:
        items = [x for x in residue if x["dim"] == d]
        if items:
            print(f" - {d}: {len(items)} 条")
            for x in items[:10]:
                print("     ", x["msg"])
            if len(items) > 10:
                print(f"      … 另有 {len(items) - 10} 条")
    selftest_rc = 0
    if not residue:
        selftest_rc = run_selftest()
        if selftest_rc == 0:
            print("残留六查零命中，且自检证明六维均可命中 ⇒ 判为确实没有（跨 label 情形仍需人工复核）。")
        else:
            print("残留六查零命中，但规则自检未通过 ⇒ 这个零不可信，别写\"干净\"。")

    print("\n注: 本脚本为启发式检查（不解析字符串插值、条件分支、动态图片名），")
    print("可能误报或漏报，最终以 Ren'Py 官方 lint 为准。")
    print("退出码: 0 已出报告 / 1 路径或参数错误 / 2 残留规则自检失效（零命中不可信）。")
    if selftest_rc:
        sys.exit(selftest_rc)


if __name__ == "__main__":
    main()
