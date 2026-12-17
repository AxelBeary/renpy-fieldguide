# -*- coding: utf-8 -*-
"""按 cases.py 生成回归测试坏样本（fixtures/）。

用法：python make_fixtures.py [--clean] [--fonts-only]
可重复执行：每次全量重建 fixtures/，产物完全由 cases.py 决定，不手工编辑 fixtures 内文件。

样本自带合成字体（fontTools 现造，数 KB/个），因此不依赖任何项目的真实字体，
整套 tests/ 目录可原样拷到别的机器/项目复用。
.ttf 是二进制，不入 git；克隆后缺字体时由 run_regression.py 自动补齐
（也可单跑 make_fixtures.py --fonts-only）。fontTools 缺失时退出码 2（未跑成）。
"""
import argparse
import io
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from cases import CASES, LANG                                    # noqa: E402

FIXTURES = os.path.join(HERE, "fixtures")


class FontToolsMissing(RuntimeError):
    """未安装 fontTools，无法现造合成字体。"""


def _require_fonttools(n):
    try:
        import fontTools  # noqa: F401
    except ImportError as exc:
        raise FontToolsMissing(
            "缺少 fontTools，无法生成 %d 个合成字体。"
            "请先安装：pip install fonttools（本批未执行，退出码 2）" % n) from exc


def build_font(cps, path):
    """造一个只含指定码点的最小 TTF（空轮廓即可，cmap 才是我们要的）。"""
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    cps = sorted(set(cps))
    order = [".notdef"] + ["u%04X" % c for c in cps]
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({c: "u%04X" % c for c in cps})
    empty = TTGlyphPen(None).glyph()
    fb.setupGlyf({n: empty for n in order})
    fb.setupHorizontalMetrics({n: (500, 0) for n in order})
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({"familyName": "Regression Mini", "styleName": "Regular"})
    fb.setupOS2(sTypoAscender=800, sTypoDescender=-200, sTypoLineGap=0,
                usWinAscent=800, usWinDescent=200)
    fb.setupPost()
    fb.save(path)
    return len(cps)


def missing_fonts(cases=None):
    """只列已生成样本目录中缺失的字体，返回 [(case, 文件名, 目标路径, 码点列表)]。"""
    cases = CASES if cases is None else cases
    out = []
    for case in cases:
        if not case.fonts:
            continue
        game = os.path.join(FIXTURES, case.cid, "game")
        if not os.path.isdir(game):
            continue
        for fname, cps in case.fonts.items():
            path = os.path.join(game, "fonts", fname)
            if not os.path.isfile(path):
                out.append((case, fname, path, cps))
    return out


def ensure_fonts(cases=None, verbose=True):
    """补齐缺失的合成字体（.ttf 不入库，干净克隆后现造），返回新建的 [(样本ID, 文件名)]。"""
    todo = missing_fonts(cases)
    if not todo:
        return []
    _require_fonttools(len(todo))
    created = []
    for case, fname, path, cps in todo:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        build_font(cps, path)
        created.append((case.cid, fname))
    if verbose:
        print("自动补齐合成字体 %d 个：%s" % (
            len(created), "、".join("%s/%s" % (cid, fn) for cid, fn in created)))
    return created


def make_case(case):
    game = os.path.join(FIXTURES, case.cid, "game")
    if os.path.isdir(os.path.dirname(game)):
        shutil.rmtree(os.path.dirname(game))
    os.makedirs(game)

    # 字体先落盘（gui.rpy 里引用的是文件名，路径兜底逻辑本身也是被测行为之一）
    if case.fonts:
        fdir = os.path.join(game, "fonts")
        os.makedirs(fdir)
        for fname, cps in case.fonts.items():
            build_font(cps, os.path.join(fdir, fname))

    for rel, content in case.files.items():
        p = os.path.join(game, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)

    # T4：extra 文件写到样本目录下（非 game/），如 exempt.json。
    # run_regression.py 的 call_contentmatch 会按样本目录找 exempt.json 并传 --exempt。
    for rel, content in case.extra.items():
        p = os.path.join(FIXTURES, case.cid, rel.replace("/", os.sep))
        d = os.path.dirname(p)
        if d:
            os.makedirs(d, exist_ok=True)
        with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
    return game


def main():
    ap = argparse.ArgumentParser(description="生成回归测试坏样本")
    ap.add_argument("--clean", action="store_true", help="先整体删除 fixtures/ 再生成")
    ap.add_argument("--fonts-only", action="store_true",
                    help="只补齐缺失的合成字体，不重建其他样本文件")
    args = ap.parse_args()

    if args.fonts_only:
        try:
            created = ensure_fonts()
        except FontToolsMissing as exc:
            sys.stderr.write("未跑成：%s\n" % exc)
            sys.exit(2)
        if not created:
            print("无需生成：样本目录不存在，或合成字体已齐全。")
        print("下一步：python run_regression.py")
        return

    if any(case.fonts for case in CASES):
        try:
            _require_fonttools(sum(len(c.fonts) for c in CASES if c.fonts))
        except FontToolsMissing as exc:
            sys.stderr.write("未跑成：%s\n" % exc)
            sys.exit(2)

    if args.clean and os.path.isdir(FIXTURES):
        shutil.rmtree(FIXTURES)
    os.makedirs(FIXTURES, exist_ok=True)

    print("生成回归样本 → %s" % FIXTURES)
    print("语言代码 %s ｜ 样本 %d 个\n" % (LANG, len(CASES)))
    total_files = 0
    for case in CASES:
        game = make_case(case)
        n = sum(len(files) for _, _, files in os.walk(game))
        total_files += n
        print("  %-30s gate=%-20s 文件 %d 个%s"
              % (case.cid, case.gate, n, "  字体 %d" % len(case.fonts) if case.fonts else ""))
    print("\n合计 %d 个样本 / %d 个文件。" % (len(CASES), total_files))
    print("下一步：python run_regression.py")


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    main()
