#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dialogue_tab_tool.py — dialogue.tab 解析体检 + 对白回填对账工具(A 队 A2,L5 层)

依据(全为查证结论,见 （未公开的内部台账）):
  [A2-1] dialogue.tab 是 6 列 TSV:Identifier / Character / Dialogue / Filename /
         Line Number / Ren'Py Script
  [A2-2] 带语言参数导出时 Dialogue 列=译文(无翻译回退原文),Filename/Line 指向
         tl 文件;语言传 None/空串强制原文
  [A2-5] 对白回填无官方通道;第 1 列 identifier 即 tl 文件里 translate 块标签
         (与 A3-1 一致:ctx.translate_identifier = Translate.identifier = 块名)

用法:
  python dialogue_tab_tool.py parse --tab <dialogue.tab>
  python dialogue_tab_tool.py backfill-plan --tab <dialogue.tab> --tl <tl文件或目录...>
                                            [--lang <语言>] [--apply] [--allow-original]

模式:
  parse          解析 dialogue.tab:行数、语言版本推断、逐列健康度
                 (列数异常行 / 空 Dialogue 行 / 重复 identifier 行)
  backfill-plan  把 tab 的译文列与目标 tl 文件对账(identifier -> translate 块定位),
                 输出差异报告。默认 dry-run 不写任何文件;--apply 才实际改 tl,
                 改前把每个 tl 备份为 <原名>.bak(已存在则带时间戳),备份经
                 SHA256 回读校验后才动手写。

脚本输出契约(docs/CONVENTIONS.md 第五节,硬性):
  1. 结果 JSON 走 stdout,过程日志走 stderr
  2. 参数错误也向 stdout 输出 {"ok": false, "error": "..."} 并退出码 1
  3. 所有结果 JSON 顶层有 "ok": true/false
  4. 默认只报告不改文件;改文件必须有显式 --apply
  5. 退出码可 CI:0=工具执行成功(数据健康度问题只体现在 JSON,不算工具失败),
     1=参数错误 / 路径不存在 / 读写失败 / apply 被拒绝或写回校验失败
  6. 防假绿灯:传入路径不存在必须报错退出,绝不静默返回 0 问题

退出码口径:parse / backfill-plan(dry-run)发现数据问题仍然退出 0——问题记录在
JSON 里供 CI 侧自行判定;非 0 只代表工具自身失败。

自测夹具(与本工具同目录,内容全部为自拟测试样本,不模拟任何真实游戏译文):
  fixture_dialogue_selfmade.tab       自拟 dialogue.tab 样本
  fixture_tl_zh_hans_selfmade.rpy     自拟假 tl 文件
  fixture_empty_selfmade.tab          0 字节空文件
  fixture_header_only_selfmade.tab    仅一行表头
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import time

TOOL = "dialogue_tab_tool"

EXPECTED_HEADER = ["Identifier", "Character", "Dialogue", "Filename",
                   "Line Number", "Ren'Py Script"]

# translate 块头:translate <lang> <identifier>:  (identifier 不含空白)
RE_TL_HEADER = re.compile(r"^translate\s+(\S+)\s+(\S+)\s*:")
# 字符串块与 python 块不是对白 identifier 块
TL_RESERVED_IDENTS = {"strings", "python"}
# Ren'Py 字符串字面量(取第一个)
RE_STR_LIT = re.compile(r'"((?:[^"\\]|\\.)*)"')
RE_TLDIR_LANG = re.compile(r"(?:^|[\\/])tl[\\/]([^\\/]+)[\\/]")
RE_SAY_SRC = re.compile(r'^\s*[A-Za-z_][\w.]*\s+"')

_UNESC_MAP = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\", "'": "'"}


def log(msg):
    sys.stderr.write("[%s] %s\n" % (TOOL, msg))


def emit(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def fail(msg):
    emit({"ok": False, "error": msg})
    log("FATAL: " + msg)
    sys.exit(1)


def escape_rpy(s):
    """纯文本 -> Ren'Py 双引号字符串字面量主体(不含两端引号)。"""
    return (s.replace("\\", "\\\\")
             .replace("\r", "\\r")
             .replace("\n", "\\n")
             .replace("\t", "\\t")
             .replace('"', '\\"'))


def unescape_rpy(lit):
    """Ren'Py 字面量主体 -> 纯文本。未知转义按字面保留(保守方向)。"""
    out = []
    i = 0
    n = len(lit)
    while i < n:
        c = lit[i]
        if c == "\\" and i + 1 < n:
            nxt = lit[i + 1]
            if nxt in _UNESC_MAP:
                out.append(_UNESC_MAP[nxt])
                i += 2
                continue
            if nxt == "u" and i + 5 < n:
                try:
                    out.append(chr(int(lit[i + 2:i + 6], 16)))
                    i += 6
                    continue
                except ValueError:
                    pass
            out.append(c)
            i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def read_text(path):
    """读 UTF-8 文本,返回 (text, had_bom)。"""
    with open(path, "rb") as f:
        raw = f.read()
    had_bom = raw.startswith(b"\xef\xbb\xbf")
    if had_bom:
        raw = raw[3:]
    return raw.decode("utf-8"), had_bom


# ---------------------------------------------------------------- dialogue.tab

def parse_tab(path):
    """解析 tab。返回 dict;不抛异常,结构性异常体现为 ok=False 由调用方处理。"""
    text, had_bom = read_text(path)
    if text.strip() == "":
        return {"empty_file": True, "header_ok": None, "rows": [],
                "had_bom": had_bom, "line_count": 0}
    lines = text.splitlines()
    header_ok = False
    data_start = 0
    first = lines[0].split("\t")
    if first and first[0].strip().lower() == "identifier":
        header_ok = [c.strip() for c in first] == EXPECTED_HEADER
        data_start = 1
    else:
        header_ok = False
        data_start = 0
    rows = []
    for idx in range(data_start, len(lines)):
        raw_line = lines[idx]
        if raw_line.strip() == "":
            rows.append({"line_no": idx + 1, "cols": None, "raw": raw_line,
                         "blank": True})
            continue
        cols = raw_line.split("\t")
        rows.append({"line_no": idx + 1, "cols": cols, "raw": raw_line,
                     "blank": False})
    return {"empty_file": False, "header_ok": header_ok, "rows": rows,
            "had_bom": had_bom, "line_count": len(lines)}


def infer_language(tab):
    """按 Filename 列是否含 tl/<lang>/ 推断语言版本 [A2-2]。"""
    langs = set()
    with_tl = 0
    without_tl = 0
    for r in tab["rows"]:
        if r["blank"] or r["cols"] is None or len(r["cols"]) != 6:
            continue
        fn = r["cols"][3]
        m = RE_TLDIR_LANG.search(fn)
        if m:
            with_tl += 1
            langs.add(m.group(1))
        else:
            without_tl += 1
    if with_tl and without_tl == 0 and len(langs) == 1:
        lang = next(iter(langs))
        return {"translated": True, "language": lang,
                "evidence": "all rows' Filename contains tl/%s/" % lang}
    if with_tl and without_tl == 0 and len(langs) > 1:
        return {"translated": True, "language": None,
                "evidence": "mixed languages in Filename: %s" % sorted(langs),
                "languages_seen": sorted(langs)}
    if with_tl and without_tl:
        return {"translated": None, "language": None,
                "evidence": "mixed rows: %d with tl/ path, %d without"
                            % (with_tl, without_tl),
                "languages_seen": sorted(langs)}
    return {"translated": False, "language": None,
            "evidence": "no Filename contains tl/ -> original (no language arg)"}


def first_source_text(script_col):
    """从第 6 列 Ren'Py Script 提取第一个字符串字面量并反转义,失败返回 None。"""
    if script_col is None:
        return None
    m = RE_STR_LIT.search(script_col)
    if not m:
        return None
    return unescape_rpy(m.group(1))


def cmd_parse(args):
    tab_path = args.tab
    if not os.path.exists(tab_path):
        fail("tab path does not exist: %s" % tab_path)
    if not os.path.isfile(tab_path):
        fail("tab path is not a file: %s" % tab_path)
    log("parsing tab: %s" % tab_path)
    tab = parse_tab(tab_path)
    if tab["empty_file"]:
        log("tab is empty (0 bytes or only whitespace)")
        emit({"ok": True, "mode": "parse", "tab_path": tab_path,
              "empty_file": True,
              "data_rows": 0,
              "language_inference": {"translated": None, "language": None,
                                     "evidence": "empty file, nothing to infer"},
              "health": {"bad_column_count_rows": [], "empty_dialogue_rows": [],
                         "duplicate_identifier_rows": []},
              "counts": {"data_rows": 0, "health_issues": 0}})
        return

    bad_cols = []
    empty_dialogue = []
    ident_lines = {}
    empty_ident = []
    data_rows = 0
    dialogue_eq_source = 0
    comparable = 0
    for r in tab["rows"]:
        if r["blank"]:
            continue
        cols = r["cols"]
        ln = r["line_no"]
        if len(cols) != 6:
            bad_cols.append({"line": ln, "columns": len(cols)})
            continue
        data_rows += 1
        ident = cols[0].strip()
        dialogue = cols[2]
        if ident == "":
            empty_ident.append({"line": ln})
        if ident != "":
            ident_lines.setdefault(ident, []).append(ln)
        src = first_source_text(cols[5])
        if src is not None:
            comparable += 1
            if src == dialogue:
                dialogue_eq_source += 1
        if dialogue.strip() == "":
            empty_dialogue.append({"line": ln, "identifier": ident})
            continue
    duplicates = [{"identifier": k, "lines": v} for k, v in sorted(ident_lines.items())
                  if len(v) > 1]
    health = {"bad_column_count_rows": bad_cols,
              "empty_dialogue_rows": empty_dialogue,
              "duplicate_identifier_rows": duplicates}
    if empty_ident:
        health["empty_identifier_rows"] = empty_ident
    issue_count = len(bad_cols) + len(empty_dialogue) + len(duplicates) + len(empty_ident)
    lang = infer_language(tab)
    log("data_rows=%d health_issues=%d" % (data_rows, issue_count))
    emit({"ok": True, "mode": "parse", "tab_path": tab_path,
          "empty_file": False,
          "header_ok": tab["header_ok"],
          "expected_header": EXPECTED_HEADER if not tab["header_ok"] else None,
          "had_bom": tab["had_bom"],
          "data_rows": data_rows,
          "language_inference": lang,
          "dialogue_vs_source_script": {
              "comparable_rows": comparable,
              "dialogue_equals_source_rows": dialogue_eq_source,
              "note": "high equality ratio supports 'original / untranslated' reading"},
          "health": health,
          "counts": {"data_rows": data_rows, "health_issues": issue_count}})


# ------------------------------------------------------------------------- tl

def parse_tl(path):
    """解析一个 tl 文件,返回块列表(不索引 strings/python 等保留块)。"""
    text, had_bom = read_text(path)
    lines = text.splitlines(keepends=True)
    blocks = []
    cur = None
    for i, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped:
            if cur is not None:
                cur["body_lines"].append(i)
            continue
        if line[:1] not in (" ", "\t"):
            m = RE_TL_HEADER.match(stripped)
            if m:
                cur = {"lang": m.group(1), "identifier": m.group(2),
                       "file": path, "header_line": i,
                       "statement_lines": [], "statement_texts": [],
                       "body_lines": []}
                if cur["identifier"] in TL_RESERVED_IDENTS:
                    cur = None  # strings/python 块不进索引
                    continue
                blocks.append(cur)
            else:
                cur = None  # 顶层其他行 -> 块结束
            continue
        if cur is not None and not stripped.startswith("#"):
            cur["statement_lines"].append(i)
            cur["statement_texts"].append(stripped)
    for b in blocks:
        b["statement_count"] = len(b["statement_lines"])
    return {"path": path, "had_bom": had_bom, "lines": lines, "blocks": blocks}


def collect_tl_paths(tl_args):
    paths = []
    for p in tl_args:
        if not os.path.exists(p):
            fail("tl path does not exist: %s" % p)
        if os.path.isdir(p):
            for root, _dirs, files in os.walk(p):
                for fn in sorted(files):
                    if fn.endswith(".rpy") and not fn.endswith(".bak.rpy"):
                        paths.append(os.path.join(root, fn))
        elif p.endswith(".bak"):
            log("skip backup file: %s" % p)
        else:
            paths.append(p)
    if not paths:
        fail("no tl files found in given paths")
    return paths


def index_tl(paths, lang_filter):
    """identifier -> [block,...] 索引(可选语言过滤)。"""
    index = {}
    files_scanned = []
    for p in paths:
        tl = parse_tl(p)
        n_used = 0
        for b in tl["blocks"]:
            if lang_filter and b["lang"] != lang_filter:
                continue
            index.setdefault(b["identifier"], []).append(b)
            n_used += 1
        files_scanned.append({"path": p, "blocks_total": len(tl["blocks"]),
                              "blocks_indexed": n_used})
        log("tl parsed: %s (blocks=%d, indexed=%d)" % (p, len(tl["blocks"]), n_used))
    return index, files_scanned


def replace_first_literal(line, new_literal):
    m = RE_STR_LIT.search(line)
    if not m:
        return None
    return line[:m.start()] + '"' + new_literal + '"' + line[m.end():]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


# ------------------------------------------------------------------ backfill

def build_plan(tab, tab_path, index, args, lang_inf):
    plan = {"backfillable": [], "unchanged": [], "missing_in_tl": [],
            "multi_statement_blocks": [], "empty_dialogue_rows": [],
            "ambiguous_identifier": [], "conflicting_tab_rows": [],
            "skipped_bad_rows": 0}
    # 先按 identifier 分组:同一 identifier 多行且译文不一致 -> 冲突,
    # 只报告不回填(apply 会出现后者覆盖前者的静默丢失,禁止)
    groups = {}
    order = []
    for r in tab["rows"]:
        if r["blank"]:
            continue
        cols = r["cols"]
        if cols is None or len(cols) != 6:
            plan["skipped_bad_rows"] += 1
            continue
        ident = cols[0].strip()
        dialogue = cols[2]
        ln = r["line_no"]
        if dialogue.strip() == "":
            plan["empty_dialogue_rows"].append({"line": ln, "identifier": ident})
            continue
        if ident not in groups:
            groups[ident] = []
            order.append(ident)
        groups[ident].append({"line": ln, "dialogue": dialogue, "cols": cols})
    for ident in order:
        rows_g = groups[ident]
        texts = sorted(set(x["dialogue"] for x in rows_g))
        if len(rows_g) > 1 and len(texts) > 1:
            plan["conflicting_tab_rows"].append({
                "identifier": ident,
                "rows": rows_g,
                "note": "same identifier has different Dialogue values in tab; "
                        "refusing to backfill, resolve manually"})
            continue
        dialogue = texts[0] if texts else ""
        ln = rows_g[0]["line"]
        blocks = index.get(ident)
        if not blocks:
            row_cols = rows_g[0]["cols"]
            plan["missing_in_tl"].append({"line": ln, "identifier": ident,
                                          "filename_col": row_cols[3] if len(row_cols) > 3 else None,
                                          "line_number_col": row_cols[4] if len(row_cols) > 4 else None})
            continue
        if len(blocks) > 1:
            plan["ambiguous_identifier"].append({
                "line": ln, "identifier": ident, "tab_rows": [x["line"] for x in rows_g],
                "candidates": [{"file": b["file"], "line": b["header_line"],
                                "lang": b["lang"]} for b in blocks],
                "hint": "use --lang to narrow"})
            continue
        b = blocks[0]
        if b["statement_count"] != 1:
            plan["multi_statement_blocks"].append({
                "line": ln, "identifier": ident, "tl_file": b["file"],
                "tl_block_line": b["header_line"],
                "statement_count": b["statement_count"],
                "note": "block has multiple statements; not auto-backfilled"})
            continue
        stmt_line_no = b["statement_lines"][0]
        stmt_text = b["statement_texts"][0]
        cur_m = RE_STR_LIT.search(stmt_text)
        if cur_m is None:
            plan["multi_statement_blocks"].append({
                "line": ln, "identifier": ident, "tl_file": b["file"],
                "tl_block_line": b["header_line"],
                "statement_count": b["statement_count"],
                "note": "no string literal found in statement; not backfilled"})
            continue
        cur_lit = cur_m.group(1)
        new_lit = escape_rpy(dialogue)
        if cur_lit == new_lit:
            plan["unchanged"].append({"line": ln, "identifier": ident,
                                      "tab_rows": [x["line"] for x in rows_g],
                                      "tl_file": b["file"]})
        else:
            plan["backfillable"].append({
                "line": ln, "identifier": ident, "tab_rows": [x["line"] for x in rows_g], "tl_file": b["file"],
                "tl_statement_line": stmt_line_no,
                "current_translation": unescape_rpy(cur_lit),
                "proposed_translation": dialogue})
    return plan


def apply_plan(tab_path, plan, args):
    """--apply 实际改 tl:先备份(.bak)+ 哈希校验,再原位替换,回读验证。"""
    by_file = {}
    for item in plan["backfillable"]:
        by_file.setdefault(item["tl_file"], []).append(item)
    if not by_file:
        log("nothing to apply")
        return {"files_written": [], "backups": [], "items_applied": 0,
                "note": "no backfillable items, no file touched"}
    written = []
    backups = []
    applied = 0
    for tl_file, items in sorted(by_file.items()):
        bak = tl_file + ".bak"
        if os.path.exists(bak):
            bak = "%s.bak-%s" % (tl_file, time.strftime("%Y%m%d-%H%M%S"))
            log("backup exists, using timestamped backup: %s" % bak)
        src_hash = sha256_file(tl_file)
        shutil.copy2(tl_file, bak)
        if sha256_file(bak) != src_hash:
            fail("backup verification failed for %s; aborting before any write"
                 % tl_file)
        backups.append({"file": tl_file, "backup": bak, "sha256": src_hash})
        log("backed up: %s -> %s (sha256 verified)" % (tl_file, bak))

        text, had_bom = read_text(tl_file)
        lines = text.splitlines(keepends=True)
        nl = "\r\n" if lines and lines[0].endswith("\r\n") else "\n"
        changed = 0
        for item in items:
            idx = item["tl_statement_line"] - 1
            if idx < 0 or idx >= len(lines):
                log("ERROR: line out of range in %s: %d" % (tl_file, idx + 1))
                continue
            new_line = replace_first_literal(lines[idx], escape_rpy(item["proposed_translation"]))
            if new_line is None:
                log("ERROR: no string literal on line %d of %s" % (idx + 1, tl_file))
                continue
            if not new_line.endswith("\n"):
                new_line += nl
            lines[idx] = new_line
            changed += 1
        tmp = tl_file + ".tmp-backfill"
        with open(tmp, "wb") as f:
            data = "".join(lines).encode("utf-8")
            if had_bom:
                data = b"\xef\xbb\xbf" + data
            f.write(data)
        os.replace(tmp, tl_file)
        # 回读验证:逐条确认新译文已就位
        verify, _ = read_text(tl_file)
        vlines = verify.splitlines()
        ok_all = True
        for item in items:
            idx = item["tl_statement_line"] - 1
            if idx >= len(vlines):
                ok_all = False
                break
            want = escape_rpy(item["proposed_translation"])
            m = RE_STR_LIT.search(vlines[idx])
            if not m or m.group(1) != want:
                ok_all = False
                log("VERIFY FAIL: %s line %d" % (tl_file, idx + 1))
                break
        if not ok_all:
            fail("post-write verification failed for %s; restore from %s"
                 % (tl_file, bak))
        written.append({"file": tl_file, "items_applied": changed})
        applied += changed
        log("written: %s (%d item(s))" % (tl_file, changed))
    return {"files_written": written, "backups": backups, "items_applied": applied}


def cmd_backfill(args):
    tab_path = args.tab
    if not os.path.exists(tab_path):
        fail("tab path does not exist: %s" % tab_path)
    if not os.path.isfile(tab_path):
        fail("tab path is not a file: %s" % tab_path)
    for p in args.tl:
        if not os.path.exists(p):
            fail("tl path does not exist: %s" % p)
    log("parsing tab: %s" % tab_path)
    tab = parse_tab(tab_path)
    lang_inf = ({"translated": None, "language": None, "evidence": "empty file"}
                if tab["empty_file"] else infer_language(tab))
    if tab["empty_file"]:
        emit({"ok": True, "mode": "backfill-plan", "tab_path": tab_path,
              "dry_run": not args.apply, "empty_file": True,
              "plan": {"backfillable": [], "unchanged": [], "missing_in_tl": [],
                       "multi_statement_blocks": [], "empty_dialogue_rows": [],
                       "ambiguous_identifier": [], "conflicting_tab_rows": [],
                       "skipped_bad_rows": 0},
              "counts": {"backfillable": 0}, "applied": None,
              "note": "empty tab, nothing to do"})
        return
    lang_filter = args.lang
    if lang_filter and lang_inf.get("translated") and lang_inf.get("language") \
            and lang_inf["language"] != lang_filter:
        log("WARNING: --lang=%s but tab looks like language %s"
            % (lang_filter, lang_inf["language"]))
    paths = collect_tl_paths(args.tl)
    index, files_scanned = index_tl(paths, lang_filter)
    log("indexing done: %d identifier(s)" % len(index))
    plan = build_plan(tab, tab_path, index, args, lang_inf)
    counts = {k: len(v) if isinstance(v, list) else v for k, v in plan.items()}
    counts["tl_files"] = len(paths)
    result = {"ok": True, "mode": "backfill-plan", "tab_path": tab_path,
              "dry_run": not args.apply,
              "language_inference": lang_inf,
              "lang_filter": lang_filter,
              "targets": {"tl_files_scanned": files_scanned,
                          "identifiers_indexed": len(index)},
              "plan": plan, "counts": counts, "applied": None}
    if args.apply:
        if lang_inf.get("translated") is False and not args.allow_original:
            result["ok"] = False
            result["error"] = ("tab appears to be original-language (Dialogue column "
                               "matches source script); refusing to apply. Override "
                               "with --allow-original if you really mean it.")
            log("apply refused: original-language tab")
            emit(result)
            sys.exit(1)
        result["applied"] = apply_plan(tab_path, plan, args)
        log("apply complete: %d item(s)" % result["applied"]["items_applied"])
    emit(result)


class JsonArgumentParser(argparse.ArgumentParser):
    """参数错误也输出 JSON 且退出码 1(契约第 2 条)。"""
    def error(self, message):
        emit({"ok": False, "error": "argument error: %s" % message})
        sys.exit(1)


def main(argv):
    parser = JsonArgumentParser(prog="dialogue_tab_tool.py",
                                description="dialogue.tab parse + backfill plan tool")
    sub = parser.add_subparsers(dest="mode")
    p_parse = sub.add_parser("parse", help="health report of a dialogue.tab")
    p_parse.add_argument("--tab", required=True, help="path to dialogue.tab")
    p_parse.set_defaults(func=cmd_parse)

    p_bf = sub.add_parser("backfill-plan",
                          help="diff tab translations against tl files (dry-run by default)")
    p_bf.add_argument("--tab", required=True, help="path to dialogue.tab")
    p_bf.add_argument("--tl", required=True, nargs="+",
                      help="tl file(s) or directory(ies) to reconcile against")
    p_bf.add_argument("--lang", default=None,
                      help="narrow to translate blocks of this language")
    p_bf.add_argument("--apply", action="store_true",
                      help="actually write tl files (default: dry-run)")
    p_bf.add_argument("--allow-original", action="store_true",
                      help="permit --apply even when tab looks original-language")
    p_bf.set_defaults(func=cmd_backfill)

    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        emit({"ok": False, "error": "no mode given; use 'parse' or 'backfill-plan'"})
        sys.exit(1)
    args.func(args)


if __name__ == "__main__":
    main(sys.argv[1:])
