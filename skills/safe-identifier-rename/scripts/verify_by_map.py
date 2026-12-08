#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_by_map.py — 独立回读对账器（不采信改名脚本自报的 OK，一律从磁盘重读）

  python verify_by_map.py --root 扫描根 --map mapping.tsv --backup 备份目录 \
      --include '*.rpy' --invariant '【[^】]*】' --rhs '^image[ \\t]+[^=]+=[ \\t](.*)$' \
      --allow-glob 'game/**' --canary-present '新名样例' --canary-absent '旧名样例'

与改名脚本刻意不共用代码：它只管"结果对不对"，不共享任何"改的时候怎么想的"。
每条检查打印自己的样本数；0 样本记 SKIP（判据可能根本没跑到），SKIP 也判失败。
不提供的判据会在小结里点名"本轮未验证"——别把没跑当通过。
退出码：0 全 PASS／1 有 FAIL 或 SKIP／2 输入不可用。
"""
import argparse
import csv
import hashlib
import re
import sys
from fnmatch import fnmatch
from pathlib import Path

GUARD_PRE = r"(?<![0-9A-Za-z_])"
GUARD_TAIL = r"(?![0-9A-Za-z_])"
QUOTED = re.compile(r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|"[^"\n]*"|\'[^\'\n]*\'')
FORBIDDEN_DIR = re.compile(r"(^|/)(backup|backups|bak|rollback|rollback_test|rollbacktest|work)(/|$)")
RESULTS = []


def ck(name, samples, ok, detail=""):
    tag = "ok" if ok else ("SKIP" if samples == 0 else "FAIL")
    if samples == 0 and ok:
        tag = "SKIP"
    RESULTS.append((tag, name, samples, detail))


def ck_na(name, detail="本轮未验证（判据未提供，交回时必须一并交代）"):
    """判据压根没给——与"给了但匹配 0 个样本（死判据 SKIP）"分开记：前者要显眼，但不能把最小用法永远判红。"""
    RESULTS.append(("n/a", name, 0, detail))


def read_text(p: Path):
    raw = p.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig" if bom else "utf-8")
    if "\x00" in text:
        raise UnicodeDecodeError("utf-8", b"\x00", 0, 1, "text contains NUL（疑似 UTF-16，不能当 UTF-8 改名）")
    return text, bom


def under_backup_marker(p: Path, root: Path) -> bool:
    q = p.parent
    while q != root and q != q.parent:
        if (q / "backup_manifest.tsv").is_file():
            return True
        q = q.parent
    return False


def nl_profile(t):
    crlf = t.count("\r\n")
    return crlf, t.count("\n") - crlf


def rel_ok(rel, pat):
    if pat.endswith("/"):
        return rel.startswith(pat)
    if "**" in pat:
        rx, i = "", 0
        while i < len(pat):
            if pat.startswith("**", i):
                rx += ".*"
                i += 2
                if pat.startswith("/", i):
                    i += 1
            elif pat[i] == "*":
                rx += "[^/]*"
                i += 1
            elif pat[i] == "?":
                rx += "[^/]"
                i += 1
            else:
                rx += re.escape(pat[i])
                i += 1
        return re.fullmatch(rx, rel) is not None
    rs, ps = rel.split("/"), pat.split("/")
    return len(rs) == len(ps) and all(fnmatch(a, b) for a, b in zip(rs, ps))


def inc_match(rel, pat):
    """扫描范围：不含 / 的模式按文件名匹配任意深度（`*.rpy` 要能抓到子目录里的文件）。"""
    if "/" not in pat:
        return fnmatch(rel.split("/")[-1], pat) or fnmatch(rel, pat)
    return rel_ok(rel, pat)


def terr_ok(rel, pats):
    """领地：`game`／`game/` 视作目录前缀，`game/*` 只一层，`game/**` 才跨层。"""
    for p in pats:
        if p.endswith("/"):
            if rel.startswith(p):
                return True
        elif "/" not in p and "*" not in p:
            if rel == p or rel.startswith(p + "/"):
                return True
        elif rel_ok(rel, p):
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--map", required=True)
    ap.add_argument("--backup", required=True)
    ap.add_argument("--include", action="append", default=[])
    ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--allow-glob", action="append", default=[])
    ap.add_argument("--invariant", action="append", default=[])
    ap.add_argument("--rhs", action="append", default=[])
    ap.add_argument("--terminal")
    ap.add_argument("--exclude-line", action="append", default=[])
    ap.add_argument("--canary-present")
    ap.add_argument("--canary-absent")
    ap.add_argument("--baseline-regex")
    ap.add_argument("--baseline-count", type=int)
    ap.add_argument("--allow-in-strings", action="store_true")
    ap.add_argument("--allow-skip", action="store_true")
    args = ap.parse_args()

    root, bk = Path(args.root).resolve(), Path(args.backup)
    if not bk.is_dir():
        print("FATAL 备份目录不存在:", bk)
        return 2
    if not Path(args.map).is_file():
        print("FATAL 映射表不存在:", args.map)
        return 2
    rows = list(csv.DictReader(open(args.map, encoding="utf-8-sig"), delimiter="\t"))
    mp = {(r.get("old") or "").strip(): (r.get("new") or "").strip() for r in rows}
    mp = {o: n for o, n in mp.items() if o and n and o != n}
    if not mp:
        print("FATAL 映射表不可用")
        return 2

    pats = [(re.compile(GUARD_PRE + re.escape(o) + GUARD_TAIL), n)
            for o, n in sorted(mp.items(), key=lambda kv: (-len(kv[0]), kv[0]))]
    invp = [(re.compile(GUARD_PRE + re.escape(n) + GUARD_TAIL), o)
            for n, o in sorted(((n, o) for o, n in mp.items()), key=lambda t: (-len(t[0]), t[0]))]
    term = args.terminal or GUARD_PRE + "(?:" + "|".join(
        re.escape(o) for o in sorted(mp, key=len, reverse=True)) + ")" + GUARD_TAIL
    skip_res = [re.compile(x) for x in args.exclude_line]

    def in_scope(line):
        return not any(r.search(line) for r in skip_res)

    try:
        bk_rel = bk.resolve().relative_to(root).as_posix().rstrip("/") + "/"
    except (ValueError, OSError):
        bk_rel = None
    mapp = Path(args.map).resolve()
    files, skipped, undecodable = [], [], []
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.resolve() == mapp:
            continue
        rel = p.relative_to(root).as_posix()
        if (bk_rel and rel.startswith(bk_rel)) or under_backup_marker(p, root):
            skipped.append(rel)
            continue
        if args.include and not any(inc_match(rel, g) for g in args.include):
            continue
        if any(x in rel for x in args.exclude):
            continue
        try:
            read_text(p)
        except UnicodeDecodeError:
            undecodable.append(rel)
            continue
        files.append(p)
    print(f"（扫描 {len(files)} 个文件；硬排除备份/临时 {len(skipped)} 个；非 UTF-8 {len(undecodable)} 个）")

    backups = [s for s in sorted(bk.rglob("*")) if s.is_file() and s.name != "backup_manifest.tsv"
               and (not args.include or any(inc_match(s.relative_to(bk).as_posix(), g) for g in args.include))
               and not any(x in s.relative_to(bk).as_posix() for x in args.exclude)]
    if len(backups) < len([s for s in bk.rglob("*") if s.is_file() and s.name != "backup_manifest.tsv"]):
        print("（--include/--exclude 同样作用于备份集，两边口径一致）")
    pairs = [(s.relative_to(bk), s, root / s.relative_to(bk)) for s in backups
             if (root / s.relative_to(bk)).exists()]
    ck("备份覆盖：每个备份文件在工程内都在", len(backups), len(pairs) == len(backups),
       f"缺 {len(backups) - len(pairs)} 个")

    fp_bad, line_bad, width_bad, nontok_bad, inv_bad, rev_bad, str_bad, excl_bad, block_str_bad = \
        ([] for _ in range(9))
    changed_lines, inv_samples, rhs_samples, excl_samples = 0, 0, 0, 0
    for rel, s, cur in pairs:
        b_txt, b_bom = read_text(s)
        c_txt, c_bom = read_text(cur)
        excl_samples += sum(1 for l in b_txt.splitlines() if skip_res and any(r.search(l) for r in skip_res))
        rhs_samples += sum(len(re.findall(rhs, b_txt, re.M)) for rhs in args.rhs)
        if not args.allow_in_strings and QUOTED.findall(b_txt) != QUOTED.findall(c_txt):
            block_str_bad.append(rel.as_posix())
        if (b_bom, nl_profile(b_txt)) != (c_bom, nl_profile(c_txt)):
            fp_bad.append(rel.as_posix())
        lb, lc = b_txt.splitlines(), c_txt.splitlines()
        if len(lb) != len(lc):
            line_bad.append(f"{rel.as_posix()}:{len(lb)}->{len(lc)}")
            continue
        for i, (x, y) in enumerate(zip(lb, lc), 1):
            if x == y:
                continue
            changed_lines += 1
            if skip_res and any(r.search(x) for r in skip_res):
                excl_bad.append(f"{rel.as_posix()}:{i}")
            if len(x) != len(y):
                width_bad.append(f"{rel.as_posix()}:{i}")
            if not any(p.search(x) for p, _ in pats):
                nontok_bad.append(f"{rel.as_posix()}:{i}")
            if not args.allow_in_strings and QUOTED.findall(x) != QUOTED.findall(y):
                str_bad.append(f"{rel.as_posix()}:{i}")
            for inv in args.invariant:
                hits_x = re.findall(inv, x)
                if hits_x:
                    inv_samples += 1
                if hits_x != re.findall(inv, y):
                    inv_bad.append(f"{rel.as_posix()}:{i}")
        restored = c_txt
        for p, o in invp:
            restored = p.sub(lambda m, oo=o: oo, restored)
        if restored != b_txt:
            rev_bad.append(rel.as_posix())

    ck("指纹（BOM/换行风格）未变", len(pairs), not fp_bad, str(fp_bad[:4]))
    ck("行数未变", len(pairs), not line_bad, str(line_bad[:4]))
    ck("改动行数 > 0（证明确实动过）", len(pairs), changed_lines > 0, f"改动行 {changed_lines}")
    ck("等长：行宽零变化", changed_lines, not width_bad, str(width_bad[:4]))
    ck("改动行原本都含旧名 token", changed_lines, not nontok_bad, str(nontok_bad[:4]))
    if not args.allow_in_strings:
        ck("引号字面量未被碰（行内路径/URL 保护）", changed_lines, not str_bad, str(str_bad[:4]))
        ck("整文件引号字面量未变（含跨行三引号块）", len(pairs), not block_str_bad, str(block_str_bad[:4]))
    else:
        ck_na("引号字面量保护（已用 --allow-in-strings 关闭）")
    if args.invariant:
        ck(f"内容不变量逐行未变（{len(args.invariant)} 条判据）", inv_samples, not inv_bad,
           str(inv_bad[:4]) + ("" if inv_samples else " 该正则一个样本都没匹配上＝死判据"))
    else:
        ck_na("内容不变量判据（--invariant 未提供）")
    ck("反向映射还原 == 备份逐字节", len(pairs), not rev_bad, str(rev_bad[:4]))

    if skip_res:
        ck("被 --exclude-line 排除的行整行未变", excl_samples, not excl_bad,
           str(excl_bad[:4]) + ("" if excl_samples else "  该正则一行都没匹配＝死判据"))
    else:
        ck_na("注释/红线行保护（--exclude-line 未提供）")
    if args.baseline_regex:
        bp = re.compile(args.baseline_regex)
        nb = sum(1 for rel, s, cur in pairs for l in read_text(s)[0].splitlines() if bp.search(l))
        nc = sum(1 for rel, s, cur in pairs for l in read_text(cur)[0].splitlines() if bp.search(l))
        want = args.baseline_count
        ck(f"红线行数前后一致（{args.baseline_regex}）", max(nb, nc),
           nb == nc and (want is None or nc == want),
           f"改前 {nb} → 改后 {nc}" + (f"，要求 {want}" if want is not None else ""))
    else:
        ck_na("红线行数判据（--baseline-regex 未提供）")

    residue = []
    for p in files:
        t, _ = read_text(p)
        for i, line in enumerate(t.splitlines(), 1):
            if in_scope(line) and re.search(term, line):
                residue.append(f"{p.relative_to(root).as_posix()}:{i}")
    ck("终局旧形态残留命中 0（含未改文件）", len(files), not residue, str(residue[:6]))

    if args.rhs:
        bv, cv = [], []
        for rel, s, cur in pairs:
            for rhs in args.rhs:
                bv.append([m.group(1) for m in re.finditer(rhs, read_text(s)[0], re.M)])
                cv.append([m.group(1) for m in re.finditer(rhs, read_text(cur)[0], re.M)])
        ck(f"捕获组逐字节相同（{len(args.rhs)} 条判据）",
           sum(len(v) for v in bv), bv == cv,
           "" if bv == cv else "捕获组变了——多半是判据把改动面本身也捕进来了")
    else:
        ck_na("等号右边/捕获组判据（--rhs 未提供）")

    if args.allow_glob:
        over = [rel.as_posix() for rel, s, cur in pairs
                if not terr_ok(rel.as_posix(), args.allow_glob)]
        ck("被改文件全在领地内", len(pairs), not over, str(over[:4]))
    else:
        ck_na("领地判据（--allow-glob 未提供）")

    ck("非 UTF-8 文件不存在（有则本轮不算完成）", len(files) + len(undecodable),
       not undecodable, str(undecodable[:4]))

    idem = 0
    for p in files:
        t, _ = read_text(p)
        if skip_res:
            idem += sum(len(pat.findall(l)) for l in t.splitlines() if in_scope(l) for pat, _ in pats)
        else:
            idem += sum(len(pat.findall(t)) for pat, _ in pats)
    ck("幂等复跑命中 0（不可二次执行）", len(files), idem == 0, f"复跑仍命中 {idem}")

    if args.canary_present:
        n = sum(len(re.findall(args.canary_present, read_text(p)[0])) for p in files)
        ck("canary：已知存在的串必须命中 >=1", 1, n >= 1, f"命中 {n}")
    if args.canary_absent:
        n = sum(len(re.findall(args.canary_absent, read_text(p)[0])) for p in files)
        ck("canary：已知不存在的串必须命中 0", 1, n == 0, f"命中 {n}")
    if not (args.canary_present and args.canary_absent):
        ck_na("canary 双串（防全绿是死代码）", "本轮未验证：至少给一对已知存在／已知不存在的串，证明匹配链路是活的")

    fails = [r for r in RESULTS if r[0] == "FAIL"]
    skips = [r for r in RESULTS if r[0] == "SKIP"]
    na = [r for r in RESULTS if r[0] == "n/a"]
    print("=== 独立回读对账 ===")
    for tag, name, n, detail in RESULTS:
        print(f"  {tag:4} 样本{n:6}  {name}" + (f"  <- {detail}" if detail else ""))
    print(f"\n小结：PASS {len(RESULTS) - len(fails) - len(skips) - len(na)}／FAIL {len(fails)}／"
          f"SKIP {len(skips)}／未提供判据 {len(na)} 项")
    if na:
        print("未提供的判据：" + "、".join(r[1] for r in na) + " —— 交回时必须一并交代这几项没跑。")
    if fails:
        return 1
    if skips:
        if args.allow_skip:
            print(f"警告：--allow-skip 生效，{len(skips)} 项其实没验到。")
            return 0
        print("SKIP 视为未验证：判据可能根本没跑到，去查匹配链路。")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
