# -*- coding: utf-8 -*-
"""vi 组合序检查器（组合序硬伤 / 存疑 分型；只报告、不改文件）。

判据（2026-10-16 定案，probe2 实测 + 交叉核验员 14 案矩阵修正；判等"多重集"法
对同类换序盲，已弃用为纯码序判据）：
  1. 全文 NFD，按基字母切出各组合段（基字母 + 其后的组合符串）；
  2. 每段判一次：NFC(段原序) 无残留组合符 = 规范序或异类等价序（规范重排已摆
     正），不报；有残留进第 3 步；
  3. 残留时查：该段 mark 多重集是否存在"可全合成的预组合形"（试各排列的 NFC）
     ——存在 = 组合序硬伤（同类换序，如 vi 声调符 U+0301 与短音符 U+0306 同为
     230 类，写反后 NFC 落成 á+U+0306）；不存在 = 存疑，不判硬伤（如 đà =
     U+0111+U+0300 无预组合形、重复声调符等合法或罕见形）。

stdout JSON 契约：结果走 stdout、过程日志走 stderr；顶层 "ok": true/false；
参数错误输出 {"ok": false, "error": ...} 并退出码 1。默认只报告。

用法：
  python vi_combining_order.py <文本文件> [--max-perm 8]
  python vi_combining_order.py --text "a\u0301\u0306"
  python vi_combining_order.py --selftest

退出码：0 = 扫描完成（含发现项，报告级）/ selftest 全过；1 = 参数错误或
selftest 失败。
"""
import io
import itertools
import json
import os
import sys
import unicodedata

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

MAX_PERM_DEFAULT = 8          # 组合符数超过该值不再试排列（防阶乘爆炸），落存疑
SUSPECT_PERM_NOTE = "mark permutations exhausted without full composition"


def is_mark(ch):
    return unicodedata.category(ch).startswith("M")


def split_segments(text):
    """全文 NFD 后按基字母切组合段：[(starter, [marks...]), ...]"""
    out = []
    starter, marks = None, []
    for ch in unicodedata.normalize("NFD", text):
        if is_mark(ch):
            if starter is None:
                # 游离组合符（无基字母）自成一段，starter 记空串占位
                starter, marks = "", [ch]
            else:
                marks.append(ch)
        else:
            if starter is not None:
                out.append((starter, marks))
            starter, marks = ch, []
    if starter is not None:
        out.append((starter, marks))
    return out


def has_residual(s):
    return any(is_mark(c) for c in unicodedata.normalize("NFC", s))


def judge_segment(starter, marks, max_perm=MAX_PERM_DEFAULT):
    """返回 None（合法）或 ('HARD'|'SUSPECT', 说明)。"""
    if not marks:
        return None
    seg = starter + "".join(marks)
    if not has_residual(seg):
        # 规范序或异类等价序（NFC 规范重排已摆正），不报。
        # 防假序检查：o+U+0300+U+031B（声调在前钩符在后）实测 NFC 全合成
        # U+1EDD，属合法两可序，必须在此放行。
        return None
    # 有残留：查该 mark 多重集是否存在可全合成的预组合形
    if len(marks) <= max_perm:
        for perm in itertools.permutations(marks):
            if not has_residual(starter + "".join(perm)):
                return ("HARD",
                        "same-class reordering: a precomposed full form exists "
                        "for this mark multiset (NFC of a permuted order leaves "
                        "no residual mark)")
    return ("SUSPECT", SUSPECT_PERM_NOTE)


def scan_text(text, max_perm=MAX_PERM_DEFAULT):
    """返回 findings 列表与计数。findings 项：
    {line, col, kind, segment_cps, detail, excerpt}"""
    findings = []
    n_seg = 0
    for lineno, line in enumerate(text.splitlines(), 1):
        col = 0
        for starter, marks in split_segments(line):
            n_seg += 1
            col += len(starter) + len(marks)
            verdict = judge_segment(starter, marks, max_perm)
            if verdict is None:
                continue
            kind, detail = verdict
            seg = starter + "".join(marks)
            findings.append({
                "line": lineno,
                "col": col - len(seg) + 1,
                "kind": kind,
                "segment_cps": " ".join("U+%04X" % ord(c) for c in seg),
                "detail": detail,
                "excerpt": seg,
            })
    return findings, n_seg


def _cps(s):
    return " ".join("U+%04X" % ord(c) for c in s)


def selftest():
    """六件夹具矩阵（阳性/阴性/存疑）＋判据分支覆盖自证。全过返回 (True, 报告行)。"""
    positives = ["a\u0301\u0306", "e\u0301\u0302"]          # 争议序，必须报 HARD
    negatives = [                                             # 必须全不报
        "\u1eaf",            # 预组合 U+1EAF
        "a\u0306\u0301",     # 规范序
        "o\u031b\u0323",     # 两可序 A
        "o\u0323\u031b",     # 两可序 B
        "o\u0300\u031b",     # 声调在前钩符在后（NFC 全合成 U+1EDD，防假序检查）
        "\u01b0\u0301",      # U+01B0+U+0301
    ]
    suspects = ["\u0111\u0300"]                              # 必须落存疑不判硬伤
    no_hard = ["\u0111"]                                     # đ 单独：无组合段，
    lines = []                                                # 只要零硬伤即过

    for s in positives:
        f, _ = scan_text(s)
        got = [x["kind"] for x in f]
        ok = got == ["HARD"]
        lines.append("POSITIVE %-14s -> %s  %s" % (_cps(s), got, "OK" if ok else "FAIL"))
        if not ok:
            return False, lines
    for s in negatives:
        f, _ = scan_text(s)
        ok = not f
        lines.append("NEGATIVE %-14s -> %d finding(s)  %s"
                     % (_cps(s), len(f), "OK" if ok else "FAIL"))
        if not ok:
            return False, lines
    for s in suspects:
        f, _ = scan_text(s)
        got = [x["kind"] for x in f]
        ok = got == ["SUSPECT"]
        lines.append("SUSPECT  %-14s -> %s  %s" % (_cps(s), got, "OK" if ok else "FAIL"))
        if not ok:
            return False, lines
    for s in no_hard:
        f, _ = scan_text(s)
        got = [x["kind"] for x in f]
        ok = "HARD" not in got
        lines.append("NO-HARD   %-14s -> %s  %s"
                     % (_cps(s), got or "[]", "OK" if ok else "FAIL"))
        if not ok:
            return False, lines

    # 反向对照（判成因，不判状态）：夹具必须真走到"HARD"与"SUSPECT"两个分支，
    # 且阴性样本必须真走到"无残留即放行"分支（而非因没被扫描而侥幸）。
    segs = split_segments(positives[0])
    v = judge_segment(*segs[0])
    if not (v and v[0] == "HARD"):
        lines.append("BRANCH HARD: judge_segment did not reach HARD branch -> FAIL")
        return False, lines
    v2 = judge_segment(*split_segments(suspects[0])[0])
    if not (v2 and v2[0] == "SUSPECT"):
        lines.append("BRANCH SUSPECT: judge_segment did not reach SUSPECT branch -> FAIL")
        return False, lines
    if has_residual(negatives[4]):        # o+U+0300+U+031B 必须真被 NFC 合成掉
        lines.append("BRANCH PASS: o+U+0300+U+031B still has residual mark -> FAIL")
        return False, lines
    lines.append("BRANCH coverage: HARD / SUSPECT / PASS(residual-free) all reached OK")
    lines.append("SELFTEST PASS (%d positive + %d negative + %d suspect + %d no-hard)"
                 % (len(positives), len(negatives), len(suspects), len(no_hard)))
    return True, lines


def main(argv):
    args = argv[1:]
    if "--selftest" in args:
        ok, lines = selftest()
        for ln in lines:
            sys.stderr.write(ln + "\n")
        print(json.dumps({"ok": ok, "selftest": "PASS" if ok else "FAILED",
                          "fixtures": len(lines) - 1}, ensure_ascii=False))
        return 0 if ok else 1

    max_perm = MAX_PERM_DEFAULT
    if "--max-perm" in args:
        i = args.index("--max-perm")
        try:
            max_perm = int(args[i + 1])
            del args[i:i + 2]
        except (IndexError, ValueError):
            print(json.dumps({"ok": False,
                              "error": "--max-perm needs an integer"}, ensure_ascii=False))
            return 1

    text = None
    source = None
    if "--text" in args:
        i = args.index("--text")
        try:
            text = args[i + 1]
            del args[i:i + 2]
            source = "<text>"
        except IndexError:
            print(json.dumps({"ok": False, "error": "--text needs a value"},
                             ensure_ascii=False))
            return 1
    if not args:
        print(json.dumps({"ok": False,
                          "error": "need a file path, --text <s> or --selftest"},
                         ensure_ascii=False))
        return 1
    path = args[0]
    if text is None:
        if not os.path.isfile(path):
            # 防假绿灯：路径不存在必须报错退出，不许静默返回 0 问题
            print(json.dumps({"ok": False, "error": "file not found: %s" % path},
                             ensure_ascii=False))
            return 1
        with io.open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
        source = os.path.abspath(path)

    findings, n_seg = scan_text(text, max_perm)
    counts = {
        "source": source,
        "lines_scanned": len(text.splitlines()),
        "segments": n_seg,
        "hard": sum(1 for x in findings if x["kind"] == "HARD"),
        "suspect": sum(1 for x in findings if x["kind"] == "SUSPECT"),
        "max_perm": max_perm,
    }
    print(json.dumps({"ok": True, "mode": "report-only",
                      "counts": counts, "findings": findings},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
