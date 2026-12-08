#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rename_by_map.py — 映射表驱动的跨文件批量改名（清点 / dry-run / 实写 / 回滚）

用法（模式互斥；不带 --apply 一律零写入）：
  python rename_by_map.py --root 扫描根 --map mapping.tsv --include '*.rpy' --inventory
  python rename_by_map.py --root 扫描根 --map mapping.tsv --include '*.rpy' \
      --invariant '【[^】]*】' --rhs '^image[ \\t]+[^=]+=[ \\t](.*)$' \
      --baseline-regex '【切换场景' --baseline-count 32 --allow-glob 'game/**' --report out.md
  之后追加 --apply --backup 备份目录；或 --rollback --backup 备份目录（改名之后又被改过的文件会拒绝整份覆盖，确认才加 --force）；
  或 --rollback-test 临时目录 --backup 备份目录（还原结果落在 临时目录/work，不碰工程）。

--backup 建议放在 --root 之外。放在根内也能用：脚本按"祖先目录里有 backup_manifest.tsv"认备份副本并排除，
不按目录名猜——早先按 `work`/`backup` 名字排除，实测把真业务目录 game/work/ 一起排掉，改名与对账双盲。

映射表＝TSV，表头必须含 old 与 new（可选 hits 列＝该旧名预期命中次数，0 命中也照样核对）。

判据开关（不提供的会在报告里点名"未验证"，别把没跑当通过）：
  --include / --exclude        扫描范围：不含 / 的模式按文件名匹配任意深度（`*.rpy` 能抓到 game/sub/c.rpy）
  --allow-glob GLOB            领地：`game/*` 只放行一层、`game/**` 才跨层、`game` 或 `game/` 视作目录前缀；越界即中止（--inventory 也返回 1）
  --invariant REGEX            逐行抽取的内容不变量（如括号标记），必须改前改后一致；一个样本都没匹配上＝死判据
  --rhs REGEX                  必须逐字节相同的捕获组（如声明行等号右边）；一个样本都没匹配上＝死判据
  引号字面量保护                默认开启（没有开关名）：改动行里的引号字面量（含三引号块）内容不许变；确实要改才加 --allow-in-strings，且会被记进"未验证"清单
  --exclude-line REGEX         这些行完全不碰（如 '^\\s*#' 跳过注释行）；一行都没跳过＝死判据，会中止
  --terminal REGEX             终局正则（改后必须 0 命中），默认由全部旧名构造
  --baseline-regex X --baseline-count N   红线行数，改前改后都必须等于 N
  --expect-hits / --expect-lines / --expect-files   改前死数锚点
  --allow-unequal              放开等长硬性质（此时行宽变化改为出清单，需人工过目）
  --allow-nonascii             放开"新名必须 ASCII"
退出码：0 通过／1 断言或范围失败（零写入）／2 映射表或备份本身不可用。
"""
import argparse
import csv
import hashlib
import re
import shutil
import sys
from pathlib import Path

GUARD_PRE = r"(?<![0-9A-Za-z_])"
GUARD_TAIL = r"(?![0-9A-Za-z_])"
QUOTED = re.compile(r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|"[^"\n]*"|\'[^\'\n]*\'')
FORBIDDEN_DIR = re.compile(r"(^|/)(backup|backups|bak|rollback|rollback_test|rollbacktest|work)(/|$)")


def rel_parts_ok(rel: str, pat: str) -> bool:
    """分段通配：`*` 只在一段内匹配，`**` 才跨目录；结尾 `/` 视为目录前缀。"""
    if pat.endswith("/"):
        return rel.startswith(pat)
    if "**" in pat:
        rx = ""
        i = 0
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
    return len(rs) == len(ps) and all(fnmatch_segment(a, b) for a, b in zip(rs, ps))


def fnmatch_segment(a, b):
    from fnmatch import fnmatch
    return fnmatch(a, b)


def inc_match(rel, pat):
    """扫描范围：不含 / 的模式按文件名匹配任意深度（`*.rpy` 就该抓到 game/sub/c.rpy）；
    含 / 的模式按相对路径分段匹配（`game/**` 跨目录、`game/*` 只一层）。"""
    from fnmatch import fnmatch
    if "/" not in pat:
        return fnmatch(rel.split("/")[-1], pat) or fnmatch(rel, pat)
    return rel_parts_ok(rel, pat)


def terr_ok(rel, pats):
    """领地：只允许全相对路径语义——`game` 或 `game/` 视为目录前缀，`game/*` 只一层，`game/**` 才跨层。"""
    for p in pats:
        if p.endswith("/"):
            if rel.startswith(p):
                return True
        elif "/" not in p and "*" not in p:
            if rel == p or rel.startswith(p + "/"):
                return True
        elif rel_parts_ok(rel, p):
            return True
    return False


def matches_any(rel, pats):
    return any(inc_match(rel, p) for p in pats)


def under_backup_marker(p: Path, root: Path) -> bool:
    """认标记文件，不猜目录名：祖先目录里有 backup_manifest.tsv 才算备份副本。
    （早先按名字 `work`/`backup` 猜，实测把真业务目录 `game/work/` 一起排除，改名与对账双盲。）"""
    q = p.parent
    while q != root and q != q.parent:
        if (q / "backup_manifest.tsv").is_file():
            return True
        q = q.parent
    return False


def read_text(p: Path):
    raw = p.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    return raw.decode("utf-8-sig" if bom else "utf-8"), bom


def write_text(p: Path, text: str, bom: bool):
    p.write_bytes(("\ufeff" + text if bom else text).encode("utf-8"))


def build_map(args):
    if not Path(args.map).is_file():
        print("FATAL 映射表不存在:", args.map)
        return None, None
    rows = list(csv.DictReader(open(args.map, encoding="utf-8-sig"), delimiter="\t"))
    if not rows:
        print("FATAL 映射表为空:", args.map)
        return None, None
    if not {"old", "new"}.issubset(rows[0].keys()):
        print("FATAL 映射表表头必须含 old 与 new，实为:", list(rows[0].keys()))
        return None, None
    mp, exp_hits, bad, seen_old = {}, {}, [], {}
    for r in rows:
        old, new = (r.get("old") or "").strip(), (r.get("new") or "").strip()
        if not old or not new:
            continue
        if old in seen_old and seen_old[old] != new:
            bad.append(f"同一旧名映射到两个新名（审批表与执行表会不是同一张）: {old!r} -> "
                       f"{seen_old[old]!r} / {new!r}")
        seen_old[old] = new
        if old == new:
            bad.append(f"自映射: {old!r}")
            continue
        if len(old) != len(new) and not args.allow_unequal:
            bad.append(f"不等长: {old!r}({len(old)}) -> {new!r}({len(new)})")
        if not args.allow_nonascii and not new.isascii():
            bad.append(f"新名含非 ASCII: {new!r}")
        mp[old] = new
        h = (r.get("hits") or "").strip()
        if h:
            exp_hits[old] = int(h)
    dupnew = {}
    for o, n in mp.items():
        dupnew.setdefault(n, []).append(o)
    for n, os_ in dupnew.items():
        if len(os_) > 1:
            bad.append(f"多个旧名映射到同一新名 {n!r}: {os_}")
    if bad:
        print("FATAL 映射表不可用：")
        for b in bad:
            print("  -", b)
        return None, None
    return mp, exp_hits


def patterns(mp):
    return [(re.compile(GUARD_PRE + re.escape(o) + GUARD_TAIL), n, o)
            for o, n in sorted(mp.items(), key=lambda kv: (-len(kv[0]), kv[0]))]


def inv_patterns(mp):
    """反向映射：在新名上建模式、换回旧名（新名长的先走，防反向互啃）。"""
    items = sorted(((n, o) for o, n in mp.items()), key=lambda t: (-len(t[0]), t[0]))
    return [(re.compile(GUARD_PRE + re.escape(n) + GUARD_TAIL), o) for n, o in items]


def transform(text, pats, skip_line_res):
    """返回 (新文本, 命中次数, 每个旧名的命中数, 被 --exclude-line 跳过的行数)。"""
    per = {}
    if not skip_line_res:
        out = text
        for pat, new, old in pats:
            out, n = pat.subn(new, out)
            if n:
                per[old] = per.get(old, 0) + n
        return out, sum(per.values()), per, 0
    lines = text.splitlines(keepends=True)
    res = []
    total = 0
    skipped = 0
    for line in lines:
        if any(r.search(line.rstrip("\r\n")) for r in skip_line_res):
            skipped += 1
            res.append(line)
            continue
        for pat, new, old in pats:
            line, n = pat.subn(new, line)
            if n:
                per[old] = per.get(old, 0) + n
                total += n
        res.append(line)
    return "".join(res), total, per, skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--map", required=True)
    ap.add_argument("--include", action="append", default=[])
    ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--allow-glob", action="append", default=[])
    ap.add_argument("--invariant", action="append", default=[])
    ap.add_argument("--rhs", action="append", default=[])
    ap.add_argument("--exclude-line", action="append", default=[])
    ap.add_argument("--terminal")
    ap.add_argument("--baseline-regex")
    ap.add_argument("--baseline-count", type=int)
    ap.add_argument("--expect-hits", type=int)
    ap.add_argument("--expect-lines", type=int)
    ap.add_argument("--expect-files", type=int)
    ap.add_argument("--allow-unequal", action="store_true")
    ap.add_argument("--allow-nonascii", action="store_true")
    ap.add_argument("--allow-in-strings", action="store_true")
    ap.add_argument("--force", action="store_true", help="仅 --rollback 用：确认吃掉改名之后的新改动")
    ap.add_argument("--report")
    ap.add_argument("--backup")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--inventory", action="store_true")
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--rollback", action="store_true")
    mode.add_argument("--rollback-test")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    mp, exp_hits = build_map(args)
    if mp is None:
        return 2
    pats = patterns(mp)
    skip_prefixes = []
    for d in (args.backup, args.rollback_test):
        if d:
            try:
                skip_prefixes.append(Path(d).resolve().relative_to(root).as_posix().rstrip("/") + "/")
            except (ValueError, OSError):
                pass
    skip_line_res = [re.compile(x) for x in args.exclude_line]

    if args.rollback:
        bk = Path(args.backup or "")
        if not bk.is_dir():
            print("FATAL --rollback 需要 --backup 指向备份目录")
            return 2
        inv = inv_patterns(mp)
        conflict = []
        for s in sorted(bk.rglob("*")):
            if not s.is_file() or s.name == "backup_manifest.tsv":
                continue
            live = root / s.relative_to(bk)
            if not live.exists():
                continue
            try:
                cur, _ = read_text(live)
            except UnicodeDecodeError:
                conflict.append(live.relative_to(root).as_posix() + "（非 UTF-8，无法比对）")
                continue
            back = cur
            for pat, old in inv:
                back = pat.sub(lambda m, o=old: o, back)
            if back != read_text(s)[0]:
                conflict.append(live.relative_to(root).as_posix())
        if conflict and not args.force:
            print(f"FATAL 拒绝回滚：{len(conflict)} 个文件在改名之后又被改过，整份覆盖会连别人的改动一起抹掉。")
            print("        冲突清单:", conflict[:6])
            print("        确认要吃掉这些改动才加 --force（先自己把它们备份走）。")
            return 1
        n, bad = 0, []
        for s in sorted(bk.rglob("*")):
            if not s.is_file() or s.name == "backup_manifest.tsv":
                continue
            dst = root / s.relative_to(bk)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(s, dst)
            n += 1
            if hashlib.sha256(dst.read_bytes()).hexdigest() != hashlib.sha256(s.read_bytes()).hexdigest():
                bad.append(dst.relative_to(root).as_posix())
        print(f"已还原 {n} 个文件（来自 {bk}）；还原后与备份不一致:", bad or "无")
        if conflict:
            print("注意：已按 --force 覆盖掉改名后的新改动:", conflict[:6])
        return 0 if not bad else 1

    if args.rollback_test:
        bk = Path(args.backup or "")
        if not bk.is_dir():
            print("FATAL --rollback-test 需要 --backup 指向备份目录")
            return 2
        work = Path(args.rollback_test) / "work"
        inv = inv_patterns(mp)
        bad, identical, missing, n = [], [], [], 0
        for s in sorted(bk.rglob("*")):
            if not s.is_file() or s.name == "backup_manifest.tsv":
                continue
            rel, live = s.relative_to(bk), None
            n += 1
            live = root / rel
            if not live.exists():
                missing.append(rel.as_posix())
                continue
            cur_text, bom = read_text(live)
            restored = cur_text
            for pat, old in inv:
                restored = pat.sub(lambda m, o=old: o, restored)
            d = work / rel
            d.parent.mkdir(parents=True, exist_ok=True)
            write_text(d, restored, bom)
            if hashlib.sha256(d.read_bytes()).hexdigest() != hashlib.sha256(s.read_bytes()).hexdigest():
                bad.append(rel.as_posix())
            if hashlib.sha256(live.read_bytes()).hexdigest() == hashlib.sha256(s.read_bytes()).hexdigest():
                identical.append(rel.as_posix())
        print(f"反向映射还原 {n} 个文件 -> 与备份逐字节不一致: {bad or '无'}")
        print(f"当前工程与备份相同（必须为空，否则根本没改过）: {identical or '无'}")
        print(f"备份有而工程缺的文件: {missing or '无'}")
        return 0 if (not bad and not identical and not missing) else 1

    mapp = Path(args.map).resolve()
    files, undecodable, skipped_backup = [], [], []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if p.resolve() == mapp:
            continue
        if any(rel.startswith(s) for s in skip_prefixes) or under_backup_marker(p, root):
            skipped_backup.append(rel)
            continue
        if args.include and not any(inc_match(rel, g) for g in args.include):
            continue
        if any(x in rel for x in args.exclude):
            continue
        try:
            t0, _ = read_text(p)
            if "\x00" in t0:
                raise UnicodeDecodeError("utf-8", b"\x00", 0, 1, "text contains NUL")
        except UnicodeDecodeError:
            undecodable.append(rel)
            continue
        files.append(p)
    if skipped_backup:
        print(f"（已硬排除备份/临时目录内 {len(skipped_backup)} 个文件，防旧名副本混进三口径）")
    if undecodable:
        print(f"警告：{len(undecodable)} 个文件不是 UTF-8，本轮完全不处理，需单独处置: {undecodable[:5]}")

    orig, plan, per_name_all = {}, {}, {}
    skipped_total = 0
    for p in files:
        text, bom = read_text(p)
        orig[p] = (text, bom)
        new_text, hits, per, skipped_lines = transform(text, pats, skip_line_res)
        skipped_total += skipped_lines
        for k, v in per.items():
            per_name_all[k] = per_name_all.get(k, 0) + v
        if hits:
            plan[p] = (text, new_text, bom, hits)

    total_hits = sum(v[3] for v in plan.values())
    changed_lines = sum(1 for p, (a, b, _b, _h) in plan.items()
                        for x, y in zip(a.splitlines(), b.splitlines()) if x != y)
    names_hit = set(per_name_all)
    zero_in_map = sorted(set(mp) - names_hit)

    term = args.terminal or (GUARD_PRE + "(?:" + "|".join(
        re.escape(o) for o in sorted(mp, key=len, reverse=True)) + ")" + GUARD_TAIL)

    def in_scope(line):
        return not any(r.search(line) for r in skip_line_res)

    def residue_of(d):
        return [(p.relative_to(root).as_posix(), i) for p in files
                for i, line in enumerate(d[p].splitlines(), 1)
                if in_scope(line) and re.search(term, line)]

    outside = sorted(p.relative_to(root).as_posix() for p in plan
                     if args.allow_glob and not terr_ok(p.relative_to(root).as_posix(), args.allow_glob))
    hits_mismatch = {k: (per_name_all.get(k, 0), v) for k, v in exp_hits.items() if per_name_all.get(k, 0) != v}
    base_before = base_after = None
    if args.baseline_regex:
        after_src = {p: (plan[p][1] if p in plan else orig[p][0]) for p in files}
        base_before = sum(1 for p in files for l in orig[p][0].splitlines() if re.search(args.baseline_regex, l))
        base_after = sum(1 for p in files for l in after_src[p].splitlines() if re.search(args.baseline_regex, l))

    if args.inventory:
        print(f"扫描文件 {len(files)}（排除备份 {len(skipped_backup)}、非 UTF-8 {len(undecodable)}）；命中文件 {len(plan)}")
        print(f"改前命中：行 {changed_lines} ／ 次 {total_hits} ／ 名 {len(names_hit)}")
        print(f"映射表 {len(mp)} 条，其中表内零命中 {len(zero_in_map)}: {zero_in_map[:12]}")
        print("与映射表 hits 列不符:", hits_mismatch or "无")
        print("命中文件越界清单（应为空）:", outside or "无")
        if args.baseline_regex:
            print(f"红线行数改前 {base_before}" + (f"（要求 {args.baseline_count}）" if args.baseline_count else ""))
        bad = bool(hits_mismatch or outside) or (
            args.baseline_count is not None and base_before != args.baseline_count)
        print("清点结论:", "可进映射表审批" if not bad else "先别动，上面有对不上的数")
        return 1 if bad else 0

    errs = []
    if undecodable:
        errs.append(f"{len(undecodable)} 个非 UTF-8 文件未处理，本轮不许宣布全仓完成: {undecodable[:5]}")
    if hits_mismatch:
        errs.append(f"逐条命中数与映射表 hits 列不符: {hits_mismatch}")
    if outside:
        errs.append(f"越界文件: {outside}")
    if args.exclude_line and skipped_total == 0:
        errs.append(f"--exclude-line {args.exclude_line} 一行都没跳过＝死判据，红线保护形同不存在")
    for inv in args.invariant:
        n = sum(len(re.findall(inv, x)) for p, (a, _b, _bo, _h) in plan.items() for x in a.splitlines())
        if n == 0:
            errs.append(f"--invariant {inv!r} 一个样本都没匹配上＝死判据")
    for rhs in args.rhs:
        n = sum(len(re.findall(rhs, a, re.M)) for p, (a, _b, _bo, _h) in plan.items())
        if n == 0:
            errs.append(f"--rhs {rhs!r} 一个样本都没匹配上＝死判据")
    width_report = []
    for p, (a, b, _bom, _h) in plan.items():
        la, lb = a.splitlines(), b.splitlines()
        if len(la) != len(lb):
            errs.append(f"{p.name}: 行数变了 {len(la)}->{len(lb)}")
            continue
        for i, (x, y) in enumerate(zip(la, lb), 1):
            if x == y:
                continue
            if len(x) != len(y):
                (errs if not args.allow_unequal else width_report).append(
                    f"{p.relative_to(root).as_posix()}:{i}: 行宽变化 {len(x)}->{len(y)}")
            if not any(pat.search(x) for pat, _n, _o in pats):
                errs.append(f"{p.name}:{i}: 改动行原本不含旧名 token（超出改名范围）")
            if not args.allow_in_strings and QUOTED.findall(x) != QUOTED.findall(y):
                errs.append(f"{p.name}:{i}: 引号字面量内容被碰（路径/URL 不许跟着改名）")
            for inv in args.invariant:
                if re.findall(inv, x) != re.findall(inv, y):
                    errs.append(f"{p.name}:{i}: 内容不变量被碰")
        inv_map = inv_patterns(mp)
        rev = b
        for pat, old in inv_map:
            rev = pat.sub(lambda m, o=old: o, rev)
        if rev != a:
            errs.append(f"{p.name}: 反向还原不等于原文（有替换落到 token 以外）")
        if not args.allow_in_strings and QUOTED.findall(a) != QUOTED.findall(b):
            errs.append(f"{p.name}: 引号字面量（含跨行三引号块）内容被碰")
    for rhs in args.rhs:
        before = [m.group(1) for p in files for m in re.finditer(rhs, orig[p][0], re.M)]
        after = [m.group(1) for p in files
                 for m in re.finditer(rhs, plan[p][1] if p in plan else orig[p][0], re.M)]
        if before != after:
            errs.append(f"捕获组发生变化（样本 {len(before)}）——多半是替换打进了等号右边")
    after_src = {p: (plan[p][1] if p in plan else orig[p][0]) for p in files}
    residue = residue_of(after_src)
    if residue:
        errs.append(f"终局正则仍命中 {len(residue)} 行，样例 {residue[:3]}")
    if args.baseline_count is not None and not (base_before == base_after == args.baseline_count):
        errs.append(f"红线行数 {base_before}->{base_after}（两侧都要求 {args.baseline_count}）")
    if total_hits == 0:
        errs.append("复跑零命中：要么已经改过（幂等保护生效），要么清点/映射表/扫描范围写错")
    for flag, val, name in ((args.expect_hits, total_hits, "替换次数"),
                            (args.expect_lines, changed_lines, "改动行数"),
                            (args.expect_files, len(plan), "命中文件数")):
        if flag is not None and flag != val:
            errs.append(f"{name} {val}（锚点要求 {flag}）")

    given = {"invariant": bool(args.invariant), "rhs": bool(args.rhs),
             "baseline": args.baseline_regex is not None, "territory": bool(args.allow_glob),
             "hits": bool(exp_hits), "exclude-line": bool(args.exclude_line)}
    missing_judges = [k for k, v in given.items() if not v]
    if args.allow_in_strings:
        missing_judges.append("引号字面量保护（已用 --allow-in-strings 关闭）")
    lines = [f"# 批量改名 {'【--apply 实写】' if args.apply else '【dry-run】'}", "",
             f"- 命中文件 {len(plan)}；替换次数 {total_hits}；改动行 {changed_lines}；不同名字 {len(names_hit)}",
             f"- 终局残留行 {len(residue)}；映射表内零命中名 {len(zero_in_map)}",
             f"- 未提供的判据（这些方面本轮未验证）: {missing_judges or '无'}",
             f"- 断言失败 {len(errs)} 项", ""]
    lines += ["- FAIL " + e for e in errs]
    lines += ["- 行宽变化清单（--allow-unequal 生效，需人工过目）: " + str(width_report[:10])] if width_report else []
    rep = Path(args.report) if args.report else Path(args.map).parent / "rename_report.md"
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:7]))
    for e in errs:
        print("  FAIL " + e)

    if errs:
        print(f"\n断言 {len(errs)} 项失败 -> 零写入，中止。")
        return 1
    if not args.apply:
        print("\ndry-run 全绿。加 --apply 才写。")
        return 0

    bk = Path(args.backup or (str(Path(args.map).parent / "backup")))
    if bk.is_relative_to(root) if hasattr(Path, "is_relative_to") else str(bk).startswith(str(root)):
        print("提示：备份目录在扫描根内，本轮已硬排除；建议挪到根外以免旧副本将来骗过对账。")
    if bk.is_dir() and any(bk.rglob("*")):
        print("FATAL 备份目录非空，拒绝覆盖上一轮备份:", bk)
        return 2
    bk.mkdir(parents=True, exist_ok=True)
    manifest = []
    for p, (a, b, bom, hits) in plan.items():
        rel = p.relative_to(root)
        dst = bk / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists():
            print("FATAL 备份已存在，拒绝覆盖:", dst)
            return 2
        shutil.copy2(p, dst)
        manifest.append(f"{rel.as_posix()}\t{hits}\t{hashlib.sha256(dst.read_bytes()).hexdigest()}\t{dst}")
    (bk / "backup_manifest.tsv").write_text(
        "文件\t替换次数\tsha256\t备份路径\n" + "\n".join(manifest) + "\n", encoding="utf-8")
    for p, (a, b, bom, hits) in plan.items():
        write_text(p, b, bom)

    recheck, mismatch = [], []
    for p in files:
        t, _ = read_text(p)
        for i, line in enumerate(t.splitlines(), 1):
            if in_scope(line) and re.search(term, line):
                recheck.append(f"{p.relative_to(root).as_posix()}:{i}")
        if p in plan and t != plan[p][1]:
            mismatch.append(p.relative_to(root).as_posix())
    print(f"\n已写入 {len(plan)} 个文件；备份 {len(manifest)} 份在 {bk}")
    print("落盘后独立回读：残留行", len(recheck), recheck[:3], "；与内存结果不一致:", mismatch or "无")
    return 0 if not recheck and not mismatch else 1


if __name__ == "__main__":
    sys.exit(main())
