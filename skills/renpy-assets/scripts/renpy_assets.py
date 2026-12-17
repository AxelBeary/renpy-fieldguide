#!/usr/bin/env python3
"""Ren'Py 资源整理三合一工具（renpy-assets 技能）。

子命令：
  scan <game目录>            检查资源文件的命名/格式/重复/位置问题（只报告，不改文件）
  map  <game目录> [-o FILE]  从实际文件生成 assets_map.md 草稿（renpy-script 契约格式）
  decl <game目录> [-o FILE] [--merge] [--dry-run]  生成/更新资产声明文件 assets.rpy（多词图像名、不合法音频名）；--merge 保留旧文件人工注释；--dry-run 只打印不写文件

命名规则（考证自 Ren'Py 8.6.2 官方文档）：
- 图像自动名 = 文件名去扩展名强制小写（子目录名不并入，文件名可含空格）；
  多词引用名（bg dock night / eileen happy）必须显式 `image ... = "..."` 声明。
- 音频自动名 = game/audio/ 下文件名去扩展名小写，且必须能作 Python 变量名；
  不合法的名字需 `define audio.名 = "路径"`。
- 同名冲突（大小写归一或同 stem）只有按路径字母序第一个生效——静默丢失，scan 会报。

退出码：scan 有 ERROR 为 1，否则 0。map/decl 成功为 0。
"""

import json
import re
import sys
from pathlib import Path

IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".avif", ".svg"}
AUD_EXT = {".wav", ".mp2", ".mp3", ".ogg", ".opus", ".flac"}
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

# 约定目录：game/ 下。gui/ 不参与自动名/assets_map 体系（GUI 图按路径在 style/screen 里引用），
# 单列 guis 类别提示，避免被当立绘塞进 sprites 表或生成无效 image 声明
IMG_DIRS = ("images",)
GUI_DIR = "gui"
AUD_DIR = "audio"


def categorize(game_dir: Path) -> dict:
    imgs, auds, others, badfmt, guis = [], [], [], [], []
    skip = {"cache", "saves", "tl"}
    # 引擎按"game/ 下相对路径的区分大小写字符串序"决定同名归属（loaderexports.py 排序），
    # 这里必须用同样的键排序，Windows 的 Path 排序大小写不敏感会判错生效者
    all_files = sorted(game_dir.rglob("*"),
                       key=lambda p: p.relative_to(game_dir).as_posix())
    for p in all_files:
        if not p.is_file():
            continue
        rel = p.relative_to(game_dir)
        if rel.parts[0] in skip or p.suffix in (".rpy", ".rpyc", ".rpym", ".rpymc", ".txt", ".json"):
            continue
        ext = p.suffix.lower()
        in_img = rel.parts[0] in IMG_DIRS
        in_gui = rel.parts[0] == GUI_DIR
        in_aud = rel.parts[0] == AUD_DIR
        if ext in IMG_EXT:
            if in_img:
                imgs.append(p)
            elif in_gui:
                guis.append(p)
            else:
                others.append(p)
        elif ext in AUD_EXT:
            (auds if in_aud else others).append(p)
        elif in_img or in_aud:
            badfmt.append(p)  # 约定目录里的不认识格式
    return {"imgs": imgs, "auds": auds, "others": others, "badfmt": badfmt, "guis": guis}


def image_ref(p: Path, images_dir: Path) -> str:
    """从路径推导推荐引用名：bg/dock_night.png → bg dock night；char/eileen/happy.png → eileen happy；
    目录前缀与 stem 语义重复时不叠加（bg dock night.png、char/eileen/eileen.png 各自防重复）"""
    try:
        rel = p.relative_to(images_dir)
    except ValueError:
        return p.stem.lower()
    parts = list(rel.parts[:-1])
    stem = p.stem.lower()
    # stem 本身可能已含 bg 前缀（bg dock night.png），目录又带 bg/ 时不得重复
    if parts and parts[0] == "bg" and not stem.startswith("bg"):
        words = ["bg"] + stem.split("_")
        return " ".join(w for w in words if w)
    if len(parts) >= 2 and parts[0] == "char":
        # 同类防护：stem 与角色目录同名（char/eileen/eileen.png）或已含角色名前缀
        # （char/eileen/eileen_happy.png）时不重复叠加，否则产出 "eileen eileen" 这类坏引用名
        role = parts[1].lower()
        name = stem.replace("_", " ")
        if name == role or name.startswith(role + " "):
            return name
        return f"{role} {name}".strip()
    return stem.replace("_", " ")


def audio_ref(p: Path) -> str:
    stem = p.stem.lower()
    if IDENTIFIER.fullmatch(stem):
        return stem
    return re.sub(r"\W+", "_", stem).strip("_")


def cmd_scan(game_dir: Path) -> int:
    if not game_dir.is_dir():
        print(f"ERROR: game 目录不存在: {game_dir}（防假绿灯：路径错必须非零退出）", file=sys.stderr)
        return 1
    cats = categorize(game_dir)
    findings = []

    # 图像：重复 stem（首字母序生效，其余静默丢失）+ 约定外位置
    img_idx = {p.stem.lower(): [] for p in cats["imgs"]}
    for p in cats["imgs"]:
        img_idx[p.stem.lower()].append(p)
    for stem, ps in sorted(img_idx.items()):
        if len(ps) > 1:
            findings.append(("WARN", f"图像同名冲突 '{stem}'：只有 {ps[0].relative_to(game_dir)} 生效"
                                     f"（其余 {len(ps)-1} 个静默丢失）："
                                     + ", ".join(str(x.relative_to(game_dir)) for x in ps[1:])))
    for p in cats["imgs"]:
        if p.stat().st_size == 0:
            findings.append(("ERROR", f"空文件: {p.relative_to(game_dir)}"))
        if p.stem != p.stem.lower():
            findings.append(("WARN", f"文件名含大写（自动转小写，易撞名）: {p.relative_to(game_dir)}"))
        if any(ord(ch) > 127 for ch in p.stem):
            findings.append(("WARN", f"图像文件名含非 ASCII 字符（ZIP 打包/跨平台风险，官方 lint 亦提示）: "
                                     f"{p.relative_to(game_dir)}"))
    if cats["guis"]:
        findings.append(("WARN", f"gui/ 下 {len(cats['guis'])} 个图像不参与自动名/assets_map 体系"
                                 "（GUI 图按路径在 style/screen 中引用，勿塞进 sprites 表）"))

    # 音频：同名冲突 + 非 Python 标识符名 + 空文件 + 非约定目录
    aud_idx = {}
    for p in cats["auds"]:
        aud_idx.setdefault(p.stem.lower(), []).append(p)
    for stem, ps in sorted(aud_idx.items()):
        if len(ps) > 1:
            findings.append(("ERROR", f"音频同名冲突 '{stem}'：只有 {ps[0].relative_to(game_dir)} 自动定义"
                                      f"（其余静默丢失）"))
    for p in cats["auds"]:
        if p.stat().st_size == 0:
            findings.append(("ERROR", f"空文件: {p.relative_to(game_dir)}"))
        if not IDENTIFIER.fullmatch(p.stem.lower()):
            findings.append(("WARN", f"音频名 '{p.stem}' 不能作 Python 变量名，需 define audio 声明"
                                     f"（建议改名）: {p.relative_to(game_dir)}"))

    # 约定外文件 / 不支持格式
    for p in cats["others"]:
        findings.append(("WARN", f"资源不在约定目录（images/ gui/ audio/）: {p.relative_to(game_dir)}"))
    for p in cats["badfmt"]:
        findings.append(("WARN", f"约定目录内不支持的格式（引擎不识别）: {p.relative_to(game_dir)}"))

    errors = [f for f in findings if f[0] == "ERROR"]
    for lv, m in findings:
        print(f"{lv}: {m}")
    print(f"\n图像 {len(cats['imgs'])}，音频 {len(cats['auds'])}，gui {len(cats['guis'])}，"
          f"约定外 {len(cats['others'])}；ERROR {len(errors)}，WARN {len(findings)-len(errors)}")
    return 1 if errors else 0


def cmd_map(game_dir: Path, out: Path | None) -> int:
    if not game_dir.is_dir():
        print(f"ERROR: game 目录不存在: {game_dir}", file=sys.stderr)
        return 1
    cats = categorize(game_dir)
    images_dir = game_dir / "images"
    rows_bg, rows_sp, rows_aud = [], [], []
    # 同 stem 冲突时：引擎只认排序第一个，其余标 DUP（与 scan 的冲突判定同序）
    seen_img_stem, seen_aud_stem = set(), set()
    for p in cats["imgs"]:
        ref = image_ref(p, images_dir)
        rel = p.relative_to(game_dir).as_posix()
        status = "ok" if p.stat().st_size else "EMPTY"
        if p.stem.lower() in seen_img_stem:
            status = "DUP"
        seen_img_stem.add(p.stem.lower())
        if ref.startswith("bg "):
            rows_bg.append((ref, rel, status))
        else:
            tag = ref.split()[0]
            rows_sp.append((ref, tag, rel, status))
    for p in cats["auds"]:
        rel = p.relative_to(game_dir).as_posix()
        head = rel.lower()
        # 通道判定：目录约定优先（audio/ 根 = BGM；sfx|sound|se/ = 音效；music|bgm/ = BGM），
        # 其余子目录才回退文件名子串启发（修 G6：与 SKILL 目录约定不一致）
        parts = Path(rel).parts
        if len(parts) <= 2:
            channel = "music"
        elif parts[1] in ("sfx", "sound", "se"):
            channel = "sound"
        elif parts[1] in ("music", "bgm"):
            channel = "music"
        else:
            channel = "music" if any(k in head for k in ("music", "bgm", "theme")) else "sound"
        status = "ok" if p.stat().st_size else "EMPTY"
        if p.stem.lower() in seen_aud_stem:
            status = "DUP"
        seen_aud_stem.add(p.stem.lower())
        rows_aud.append((audio_ref(p), channel, rel, status))

    lines = ["# assets_map（由 renpy-assets 生成，可人工补充状态）",
             "", "## backgrounds", "| 引用名 | 文件(game/下) | 状态 |", "|---|---|---|"]
    lines += [f"| {' | '.join(x)} |" for x in rows_bg]
    lines += ["", "## sprites", "| 引用名 | tag | 文件(game/下) | 状态 |", "|---|---|---|---|"]
    lines += [f"| {' | '.join(x)} |" for x in rows_sp]
    lines += ["", "## audio", "| 引用名 | 通道 | 文件(game/下) | 状态 |", "|---|---|---|---|"]
    lines += [f"| {' | '.join(x)} |" for x in rows_aud]
    lines.append("")
    text = "\n".join(lines)
    if out:
        out.write_text(text, encoding="utf-8")
        print(f"已生成 {out}（背景 {len(rows_bg)}、立绘 {len(rows_sp)}、音频 {len(rows_aud)}）")
    else:
        print(text)
    return 0


def cmd_decl(game_dir: Path, out: Path, merge: bool = False, dry_run: bool = False) -> int:
    if not game_dir.is_dir():
        print(f"ERROR: game 目录不存在: {game_dir}", file=sys.stderr)
        return 1
    cats = categorize(game_dir)
    images_dir = game_dir / "images"
    lines = ["# 资产声明（renpy-assets 生成；image 语句优先于 images/ 目录自动定义）", ""]
    n_img = n_aud = 0
    for p in cats["imgs"]:
        ref = image_ref(p, images_dir)
        if " " in ref or ref.replace(" ", "_") != p.stem.lower():
            rel = p.relative_to(game_dir).as_posix()
            lines.append(f'image {ref} = "{rel}"')
            n_img += 1
    lines.append("")
    for p in cats["auds"]:
        name = audio_ref(p)
        if not IDENTIFIER.fullmatch(p.stem.lower()):
            rel = p.relative_to(game_dir).as_posix()
            lines.append(f'define audio.{name} = "{rel}"')
            n_aud += 1
    # --merge：保留旧文件中的人工注释行（# 开头且非生成横幅），追加在尾部
    if merge and out.exists():
        old_comments = [l.strip() for l in out.read_text(encoding="utf-8", errors="replace").splitlines()
                        if l.strip().startswith("#")
                        and "renpy-assets 生成" not in l
                        and not l.strip().startswith("# 资产声明")]
        if old_comments:
            lines.append("")
            lines.append("# ---- 人工注释（--merge 保留）----")
            seen = set()
            for c in old_comments:
                if c not in seen:
                    seen.add(c)
                    lines.append(c)
    if dry_run:
        print("\n".join(lines))
        print(f"\n[dry-run] 以上将写入 {out}（image 声明 {n_img} 条，define audio {n_aud} 条）；"
              f"现有文件不会被改动", file=sys.stderr)
        return 0
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"已生成 {out}（image 声明 {n_img} 条，define audio {n_aud} 条"
          + ("，已保留人工注释" if merge and out.exists() else "")
          + "；其余依赖 images//audio/ 自动定义）")
    return 0


def main() -> int:
    args = sys.argv[1:]
    if args and args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if not args:
        print(__doc__)
        return 2
    cmd = args[0]
    if cmd == "scan" and len(args) >= 2:
        return cmd_scan(Path(args[1]))
    if cmd == "map" and len(args) >= 2:
        out = Path(args[args.index("-o") + 1]) if "-o" in args else None
        return cmd_map(Path(args[1]), out)
    if cmd == "decl" and len(args) >= 2:
        out = Path(args[args.index("-o") + 1]) if "-o" in args else Path(args[1]) / "assets.rpy"
        return cmd_decl(Path(args[1]), out, merge="--merge" in args, dry_run="--dry-run" in args)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
