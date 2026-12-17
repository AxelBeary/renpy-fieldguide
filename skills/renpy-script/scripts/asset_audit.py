#!/usr/bin/env python3
"""资产审计：核对 Ren'Py 脚本引用的图像/音频与 assets_map.md、实际文件是否一致。

解析规则（考证自 Ren'Py 8.6.2 官方文档）：
- 图像：显式 `image 名 = "路径"` 声明优先；路径相对 game/ 查找，找不到再查 game/images/。
  game/images/ 自动定义名 = 文件名去扩展名强制小写（子目录名不并入，文件名中的空格保留）。
  ⚠️ 多词引用名（`bg dock night`）不会从下划线文件名（`dock_night.png`）自动解析——必须显式声明，
  否则运行期 image not found；本脚本对这种“引用名与自动名不匹配”报 FILE_NOT_FOUND 并提示补声明。
- 音频：game/audio/ 及子目录中 .wav/.mp2/.mp3/.ogg/.opus/.flac 自动进入 audio 命名空间，
  名 = 文件名去扩展名小写（必须能作 Python 变量名）；否则需 `define audio.名 = "路径"`。
  支持列表形式 `play sound ["a.ogg", "<silence 3.0>", "b.ogg"]` 与 `<volume .5>` 等角括号前缀。

用法：
  python asset_audit.py <game目录> <assets_map.md> [--json]

退出码：有问题为 1，干净为 0。
"""

import json
import re
import sys
from pathlib import Path

IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".avif", ".svg"}
AUD_EXT = {".wav", ".mp2", ".mp3", ".ogg", ".opus", ".flac"}

RE_IMAGE_STMT = re.compile(r'^\s*image\s+([a-zA-Z0-9_ ]+?)\s*=\s*"([^"]+)"', re.M)
RE_IMAGE_EXPR_STMT = re.compile(r'^\s*image\s+([a-zA-Z0-9_ ]+?)\s*=\s*[A-Za-z_][A-Za-z0-9_.]*\s*\(', re.M)
RE_LAYERED = re.compile(r"^\s*layeredimage\s+([A-Za-z_]\w*)", re.M)
# (?!screen\b|expression\b|layer\b) 排除 show/hide screen 语句、show expression 动态引用、
# show layer 语句（真实语句：临时改变主层变换，非图像引用）
RE_SCENE_SHOW = re.compile(
    r'^\s*(scene|show|hide)\s+(?!screen\b|expression\b|layer\b)([a-zA-Z0-9_ ]+?)\s*(?=$|\s+(?:as\b|behind\b|at\b|with\b|onlayer\b|zorder\b)|:)', re.M)
# 通道不限内置四种：自定义通道（register_channel）必须纳入审计，未注册通道本身是 bug
RE_PLAY = re.compile(r'^\s*(?:play|queue)\s+([a-z_][a-z0-9_]*)\s+("([^"]+)"|([a-z_][a-z0-9_]*))', re.M)
RE_REGISTER_CHANNEL = re.compile(r'register_channel\(\s*["\']([a-z_][a-z0-9_]*)["\']')
RE_DEFINE_AUDIO = re.compile(r'^\s*define\s+audio\.([A-Za-z_]\w*)\s*=\s*"([^"]+)"', re.M)

# 引擎内置图像/displayable，无需文件（displaying_images.html）
BUILTIN_IMAGES = {"black", "white", "text", "solid", "expression"}
# 内置音频通道：music/sound/voice/audio 四通道文档化（audio.html）；movie 由 common 代码
# 00mixers.rpy 注册。数字通道 0-7 同在 common 注册，但 play 语句写作标识符时不涉及。
BUILTIN_CHANNELS = {"music", "sound", "audio", "voice", "movie"}


def resolve_file(game_dir: Path, path: str) -> Path | None:
    """按 Ren'Py 规则解析资源文件路径：game/ 优先，game/images/ 回退（音频另有 audio/ 回退）。"""
    p = Path(path)
    for base in (game_dir, game_dir / "images", game_dir / "audio"):
        cand = base / p
        if cand.is_file():
            return cand
    return None


def auto_image_index(images_dir: Path) -> dict:
    idx = {}
    if not images_dir.is_dir():
        return idx
    for p in sorted(images_dir.rglob("*")):
        if p.is_file() and p.suffix.lower() in IMG_EXT:
            idx.setdefault(p.stem.lower(), p)
    return idx


def auto_audio_index(audio_dir: Path) -> dict:
    idx = {}
    if not audio_dir.is_dir():
        return idx
    for p in sorted(audio_dir.rglob("*")):
        if p.is_file() and p.suffix.lower() in AUD_EXT:
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", p.stem.lower()):
                idx.setdefault(p.stem.lower(), p)
    return idx


def parse_assets_map(path: Path) -> list:
    """表头感知解析：按表头文字定位 引用名/文件/状态 列，兼容各表列序不同。"""
    rows = []
    kind, col_ref, col_file, col_status = None, 0, 1, -1
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("## "):
            h = s[3:].lower()
            kind = ("backgrounds" if "background" in h or "背景" in h
                    else "sprites" if "sprite" in h or "立绘" in h
                    else "audio" if "audio" in h or "音频" in h else None)
            col_ref, col_file, col_status = 0, 1, -1
            continue
        if kind and s.startswith("|"):
            cells = [c.strip().strip("`") for c in s.strip("|").split("|")]
            if set(cells) <= {"---"} or not cells or cells[0] in ("", "引用名"):
                # 表头行：按文字定列
                if cells and cells[0] == "引用名":
                    for i, c in enumerate(cells):
                        if "文件" in c or "file" in c.lower():
                            col_file = i
                        if "状态" in c or "status" in c.lower():
                            col_status = i
                continue
            if len(cells) >= 3:
                status = cells[col_status] if col_status >= 0 else cells[-1]
                rows.append({"kind": kind, "ref": cells[col_ref], "file": cells[col_file],
                             "status": status.upper()})
    return rows


def main() -> int:
    args = sys.argv[1:]
    if set(args) & {"-h", "--help"}:
        print(__doc__)
        return 0
    as_json = "--json" in args
    args = [a for a in args if a != "--json"]
    if len(args) < 2:
        print(__doc__)
        return 2
    game_dir, map_path = Path(args[0]), Path(args[1])
    if not game_dir.is_dir() or not map_path.is_file():
        print(f"game 目录或 assets_map 不存在: {game_dir} / {map_path}", file=sys.stderr)
        return 2

    rpy_files = sorted(game_dir.rglob("*.rpy"))
    all_text = "\n".join(f.read_text(encoding="utf-8", errors="replace") for f in rpy_files)

    img_idx = auto_image_index(game_dir / "images")
    aud_idx = auto_audio_index(game_dir / "audio")

    # 显式声明（字符串路径形式 + Frame(...)/Solid(...) 等表达式形式——后者名可解析、无文件可查）
    image_defs = {m.group(1).strip().lower(): m.group(2) for m in RE_IMAGE_STMT.finditer(all_text)}
    layered_tags = {m.group(1).lower() for m in RE_LAYERED.finditer(all_text)}
    audio_defs = {m.group(1): m.group(2) for m in RE_DEFINE_AUDIO.finditer(all_text)}
    # image 语句只定义名字的（image foo: 形式）与表达式定义形式（image foo = Frame(...)）
    image_stmt_names = set(image_defs) | {m.group(1).strip().lower() for m in re.finditer(
        r"^\s*image\s+([a-zA-Z0-9_ ]+?)\s*:\s*$", all_text, re.M)} | {
        m.group(1).strip().lower() for m in RE_IMAGE_EXPR_STMT.finditer(all_text)}
    # 自定义音频通道：renpy.music.register_channel("name", ...) 的字面量形式
    custom_channels = {m.group(1) for m in RE_REGISTER_CHANNEL.finditer(all_text)}

    def img_ok(ref: str) -> bool:
        ref = ref.strip().lower()
        if ref in BUILTIN_IMAGES:
            return True
        if ref in image_defs:
            return resolve_file(game_dir, image_defs[ref]) is not None
        if ref in image_stmt_names or ref.split()[0] in layered_tags:
            return True
        # 自动名 = 文件基名小写（空格保留）；不做“空格→下划线”回退（引擎不这样解析）
        if ref in img_idx:
            return True
        # 多词引用名必须精确命中（声明或自动名）；前缀启发式只服务于单词裸 tag 重显示
        if " " in ref:
            return False
        # 裸 tag 重显示（show eileen at center）合法，tag 可解析即可
        return tag_known(ref)

    def aud_ok(name: str) -> bool:
        if name in aud_idx:
            return True
        if name in audio_defs:
            return resolve_file(game_dir, audio_defs[name]) is not None
        return False

    def tag_known(tag: str) -> bool:
        """tag 级解析：hide / 同 tag 重显示只需要 tag 可解析即可（仅限单词 tag）。"""
        tag = tag.strip().lower()
        if tag in BUILTIN_IMAGES or tag in image_stmt_names or tag in layered_tags:
            return True
        if tag in img_idx:
            return True
        if " " in tag:
            return False
        return any(k.startswith(tag) or tag.startswith(k)
                   for k in list(image_defs) + list(img_idx) + list(layered_tags))

    script_show_refs, script_hide_refs = set(), set()
    for m in RE_SCENE_SHOW.finditer(all_text):
        (script_hide_refs if m.group(1) == "hide" else script_show_refs).add(m.group(2).strip().lower())
    script_aud_refs = set()
    findings = []

    def _norm_audio_token(v: str) -> str | None:
        """剥掉 <silence …> / <volume …> 等角括号前缀；纯 silence 指令返回 None。"""
        if re.fullmatch(r"<silence[^>]*>", v.strip()):
            return None
        v = re.sub(r"^(<[^>]*>)+", "", v.strip())
        return v or None

    def _channel_ok(ch: str) -> bool:
        return ch in BUILTIN_CHANNELS or ch in custom_channels

    for m in RE_PLAY.finditer(all_text):
        ch = m.group(1)
        if not _channel_ok(ch):
            findings.append(("UNKNOWN_CHANNEL",
                             f"play/queue 使用未注册通道 '{ch}'（内置五通道与 register_channel 调用之外；"
                             "若通道经变量注册，请改用字面量或手工核对）"))
            continue
        v = m.group(3) if m.group(3) else m.group(4)
        if m.group(3):  # 引号写法：可能是 '<volume .5>track.ogg' 或 '<silence 3.0>'
            v = _norm_audio_token(v)
        if v:
            script_aud_refs.add(v)
    # 列表形式：play sound ["a.ogg", "<silence 3.0>", "b.ogg"]（通道分类同上）
    for m in re.finditer(r"^\s*(?:play|queue)\s+([a-z_][a-z0-9_]*)\s*\[(.*?)\]",
                         all_text, re.M | re.S):
        if not _channel_ok(m.group(1)):
            findings.append(("UNKNOWN_CHANNEL",
                             f"play/queue 使用未注册通道 '{m.group(1)}'（内置五通道与 register_channel 调用之外）"))
            continue
        for qa, qb in re.findall(r'"([^"]*)"|\'([^\']*)\'', m.group(2)):
            v = _norm_audio_token(qa or qb)
            if v:
                script_aud_refs.add(v)

    rows = parse_assets_map(map_path)
    map_refs = {r["ref"].strip().lower() for r in rows}

    for ref in sorted(script_show_refs):
        if img_ok(ref):
            continue
        if ref not in map_refs and ref.split()[0] not in map_refs:
            findings.append(("UNMAPPED", f"图像引用 '{ref}' 未登记到 assets_map"))
        else:
            hint = ""
            if " " in ref and ref.replace(" ", "_") in img_idx:
                hint = f"（多词引用名需 image 声明；文件自动名是 '{ref.replace(' ', '_')}'）"
            findings.append(("FILE_NOT_FOUND", f"图像引用 '{ref}' 无法解析到实际文件{hint}"))

    # hide 按 tag 处理：tag 可解析即通过（hide 后的属性不影响解析目标）
    for tag in sorted(script_hide_refs):
        if tag_known(tag):
            continue
        if tag not in map_refs and tag.split()[0] not in map_refs:
            findings.append(("UNMAPPED", f"hide 引用 '{tag}' 未登记到 assets_map"))
        else:
            findings.append(("FILE_NOT_FOUND", f"hide 引用 '{tag}' 无法解析到实际文件"))

    for name in sorted(script_aud_refs):
        if aud_ok(name):
            continue
        if "." in name or "/" in name:  # 引号文件名写法：按文件路径核对
            if resolve_file(game_dir, name) is None:
                findings.append(("FILE_NOT_FOUND", f"音频文件 '{name}' 不存在"))
            continue
        if name not in map_refs:
            findings.append(("UNMAPPED", f"音频引用 '{name}' 未登记到 assets_map"))
        else:
            findings.append(("FILE_NOT_FOUND", f"音频引用 '{name}' 无法解析到实际文件"))

    for r in rows:
        if r["status"] == "MISSING":
            findings.append(("MISSING", f"assets_map 标记缺失: [{r['kind']}] {r['ref']} ({r['file']})"))
        elif r["status"] == "EMPTY":
            findings.append(("WARN_EMPTY", f"0 字节坏文件: {r['file']}"))
        elif r["status"] == "DUP":
            # DUP = 同名冲突的落选文件（引擎不加载）：文件本体仍应存在，否则登记失真
            if resolve_file(game_dir, r["file"]) is None:
                findings.append(("FILE_NOT_FOUND", f"assets_map 标记 DUP 的文件不存在: {r['file']}"))
        elif r["status"] in ("OK", "DONE", "YES"):
            if resolve_file(game_dir, r["file"]) is None:
                findings.append(("FILE_NOT_FOUND", f"assets_map 登记为 ok 但文件不存在: {r['file']}"))

    if as_json:
        print(json.dumps({
            "findings": [{"level": lv, "message": m} for lv, m in findings],
            "counts": {"show_refs": len(script_show_refs), "hide_refs": len(script_hide_refs),
                       "audio_refs": len(script_aud_refs),
                       "mapped_rows": len(rows), "findings": len(findings)},
        }, ensure_ascii=False, indent=2))
    else:
        for lv, m in findings:
            print(f"{lv}: {m}")
        print(f"\nshow 引用 {len(script_show_refs)}，hide 引用 {len(script_hide_refs)}，"
              f"音频引用 {len(script_aud_refs)}，资产表 {len(rows)} 行，问题 {len(findings)} 项")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
