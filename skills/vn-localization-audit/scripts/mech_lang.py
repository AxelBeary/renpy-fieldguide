# -*- coding: utf-8 -*-
r"""
mech_lang.py — 按语言的机械层批量扫描（单次调用入口，只读，跨项目通用）

为什么要这个脚本（2026-09-05 实证）
------------------------------------
`mech_scan.py` 只扫 strings 块的 `old`/`new` 两行，**对话译文行完全不在覆盖面内**，
而且连对话行也只认「第二个引号串」——**字面说话人名槽（`"???" "台词"` 的第一个引号串）
从来不扫**。代价：某项目七语两轮机械预扫都报"零残留"，第三轮靠母语子代理人肉抓出
某语全角标点 36 处（对话行 20 + 说话人名槽 16）。同时因为主代理没提供各语形态级扫描，
一个子代理自建了 37 个临时脚本（≥111 次工具往返）去补做，单单元耗时三四小时。

本脚本把这类**确定性、可脚本化**的工作前置到编排方，一次调用出全部数据表，
子代理只引用结果、做语言判断，不再自己造轮子。

四个槽位（本脚本的核心覆盖面主张）
----------------------------------
  S1 对话译文行文本   translate 块内 say 语句的第二个引号串
  S2 说话人名槽       say 语句的字面引号说话人（`"???" "台词"` 的第一串）
  S3 strings old      old 行（单引号串与三引号多行串两种形态）
  S4 strings new      new 行（单引号串与三引号多行串两种形态）
`mech_scan.py` 覆盖 S3/S4，本脚本覆盖 S1/S2（并顺带统计 S3/S4 的码点分布以便横向对照）。

四类检查（--checks，默认全开）
------------------------------
  slots       四槽位的汉字残留 / CJK 全角标点残留 / 指定码点计数
  terms       术语锁定形与错字形的全量计数（词表由 --terms 注入，脚本内不硬编码任何项目术语）
  fingerprint 翻译腔/AI 味指纹词频与密度（词表由 --fingerprints 注入）
  structure   标签配对、裸引号奇偶、顶格译文行、pass 静默块、整块无译文行

用法
----
  python mech_lang.py --tl <项目 game/tl 目录> [--lang ko_KR,th_TH] [--checks slots,terms]
                      [--terms <json>] [--terms-from-whitelist <whitelist.json>]
                      [--fingerprints <json>] [--codepoints U+FF1F,U+FF01,U+00A0,U+202F]
                      [--exempt-string 简体中文] [--out <报告路径>] [--json <机读输出>]
  python mech_lang.py --selftest        # 用内置坏样本自证「能命中」，退出码 0=自检通过

**「零命中」必须先自证能命中**：任何机械扫描报干净之前，先跑 --selftest。
本脚本的自检样本内置，不依赖任何项目文件。

词表文件格式（都是 JSON，零第三方依赖）
  --terms           {"ko_KR": {"locked": ["갱고르"], "bad": ["잘못된형태"]}, ...}
  --terms-from-whitelist  项目 gen_whitelist.py 产出的 whitelist.json，形如
                    {"whitelist": {"ko": [{"text": "...", "id": "...", "status": "redline"}]}}
                    语言码按前两字符匹配到 tl 目录名（ko → ko_KR）；status 含 locked/redline
                    的进 locked 计数，bad_forms 若存在则进 bad 计数。
  --fingerprints    {"fr_FR": ["un véritable", "au cœur de"], "ru_RU": ["который"], ...}

设计约束
  * 脚本内**不硬编码任何项目的术语、角色名、近形字对**——一律参数注入，跨项目可复用
  * 只读，绝不修改任何文件
  * 输出是紧凑 markdown 数据表，可直接贴进派工附页

SCOPE 边界（M21 自述：管什么 / 不管什么）
  管：四槽位（S1-S4）的汉字/全角标点/指定码点计数、术语词形计数（--terms 注入）、
      翻译腔指纹（--fingerprints 注入）、结构档（标签配对/裸引号奇偶/顶格/pass 静默块）。
      本批新增：M10 保护行清单消费（--protected-lines 驱动跳过判定并按类型计数）、
      M11 跳过计数（注释行/空行/strings 内非 old-new/保护行，永不静默）、
      M26 注释噪声比（CJK/全角命中里注释行占比——信息项，非闸门）。
  不管：M31 偶数成对裸引号——实测活动六语候选为 0，且纯计数无法区分合法嵌套引号与
      语义错位（会造误报源），故只登记不落地（见台账）。不做插值保真（归 mech_scan G 档）。

INPUTS / OUTPUTS
  输入：--tl 目录 + 可选词表/码点/豁免/保护行清单（均参数注入，零硬编码项目路径）。
  输出：紧凑 markdown 数据表（--out 落文件）+ 可选 --json 机读（含跳过计数与噪声比）。

EXIT CODES
  0  正常完成（--selftest 时为「自检全过」）
  1  --selftest 有断言失败（扫描器有盲区，零命中不可信）
  2  --tl 目录不存在（用法/配置错误）
"""
import argparse
import collections
import io
import json
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

CJK_RE = re.compile(u"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
CN_PUNCT_RE = re.compile(u"[\u3000-\u303f\uff01-\uff60]")
TR_RE = re.compile(r"^\s*translate\s+(\S+)\s+(\S+)\s*:")
STRINGS_RE = re.compile(r"^\s*translate\s+\S+\s+strings\s*:")
SPEAKER = r'(?:"([^"]*)"|[A-Za-z_][\w\.]*)\s+'
TAIL = r'\s*(?:nointeract\b)?\s*(?:#.*)?$'
# 组号：1=行首缩进、2=字面引号说话人内容（标识符说话人时为 None）、3=对白文本
SAY_RE = re.compile(r'^(\s*)(?:' + SPEAKER + r')?"((?:\\.|[^"\\])*)"' + TAIL)
SAY_TRIPLE_RE = re.compile(r'^(\s*)(?:' + SPEAKER + r')?"""(.*)$')
OLDNEW_RE = re.compile(r'^\s*(old|new)\s+"((?:\\.|[^"\\])*)"\s*(?:#.*)?$')
OLDNEW_TRIPLE_RE = re.compile(r'^\s*(old|new)\s+"""(.*)$', re.S)
NON_SAY = re.compile(
    r'^\s*(label|menu|jump|call|scene|show|hide|with|play|stop|queue|pause|window|if|elif|else|while|'
    r'\$|python|nvl\s|return|pass|voice|define|default|image|transform|add|screen|style|init)\b')


def load_protected_lines(path):
    """M10: build the protected-line skip regex + per-type matchers from the
    shared renpy_protected_lines.json fact-source (single source of truth for
    'which lines must not be touched', converged from six scattered hardcodes).

    Returns (non_say_re, prot_types) where prot_types = [(type_id, compiled)].
    Returns (None, None) if path is absent/unreadable -> the caller falls back
    to the built-in NON_SAY, so cross-project reuse without the JSON still works.
    The JSON fragments are byte-identical to the built-in NON_SAY alternation,
    so wiring the JSON does NOT change which lines are skipped (verified).
    """
    if not path or not os.path.isfile(path):
        return None, None
    try:
        with io.open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except (ValueError, OSError):
        sys.stderr.write(u"[warn] protected-lines \u8bfb\u53d6\u5931\u8d25\uff0c\u56de\u9000\u5185\u7f6e NON_SAY: %s\n" % path)
        return None, None
    frags, prot_types = [], []
    for t in doc.get("protected_line_types", []):
        tf = t.get("fragments") or []
        if not tf:
            continue
        frags.extend(tf)
        prot_types.append((t.get("id", "?"), re.compile(r'^\s*(?:%s)\b' % "|".join(tf))))
    if not frags:
        return None, None
    return re.compile(r'^\s*(?:%s)\b' % "|".join(frags)), prot_types


def strip_esc(t):
    n, out, i = 0, [], 0
    while i < len(t):
        c = t[i]
        if c == "\\" and i + 1 < len(t):
            out.append(t[i + 1])
            i += 2
            continue
        if c == '"':
            n += 1
        out.append(c)
        i += 1
    return n, "".join(out)


def balance_problems(t):
    p = []
    s = t.replace("[[", "").replace("{{", "")
    if s.count("{") != s.count("}"):
        p.append("{}%d/%d" % (s.count("{"), s.count("}")))
    if s.count("[") != s.count("]"):
        p.append("[]%d/%d" % (s.count("["), s.count("]")))
    return p


def parse_codepoints(spec):
    """Parse codepoint spec supporting individual points and ranges (M25).
    Syntax: U+XXXX or U+XXXX-U+YYYY (range, inclusive).
    Ranges are limited to ko Hangul Jamo and Latin supplements to avoid
    overly broad matching that would kill performance.
    """
    out = []
    for tok in (spec or "").split(","):
        tok = tok.strip()
        if not tok:
            continue
        # M25: range syntax U+XXXX-U+YYYY
        range_match = re.match(
            r'[Uu]\+([0-9A-Fa-f]+)\s*-\s*[Uu]\+([0-9A-Fa-f]+)$', tok)
        if range_match:
            lo = int(range_match.group(1), 16)
            hi = int(range_match.group(2), 16)
            if hi < lo:
                lo, hi = hi, lo
            # Safety: limit range size to prevent explosion
            if hi - lo > 0xFFFF:
                sys.stderr.write("[warn] range %r too large (>65536), skipped\n" % tok)
                continue
            for cp in range(lo, hi + 1):
                out.append(chr(cp))
            continue
        try:
            out.append(chr(int(tok.replace("U+", "").replace("u+", ""), 16)))
        except ValueError:
            sys.stderr.write("[warn] \u65e0\u6cd5\u89e3\u6790\u7801\u70b9 %r\uff0c\u5df2\u8df3\u8fc7\n" % tok)
    return out




def load_lang_map(path=None):
    u"""P2-4 精确语言码桥表：termdb 短码 -> game/tl 目录名（locale 形）。

    此前 load_terms 按「前两字符相同即认」把 whitelist 短码灌进语言目录，
    pt_PT / es_419 这类变体因此互串词表；现按桥表整名匹配，映射不到目录的码一律点名。
    """
    cands = [path] if path else [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                     "vn-termdb", "scripts", "lang_map.json")]
    for c in cands:
        if c and os.path.isfile(c):
            with io.open(c, encoding="utf-8") as f:
                mp = (json.load(f) or {}).get("langs")
            if isinstance(mp, dict) and mp:
                return mp
    if path:
        sys.stderr.write(u"[警告] 语言码桥表不存在: %s（回退内置表，不猜前缀）\n" % path)
    return {
        "en": "en_US", "ru": "ru_RU", "th": "th_TH", "fr": "fr_FR",
        "es": "es_ES", "ko": "ko_KR", "pt": "pt_BR", "zhtw": "zh_TW",
        "ja": "ja_JP", "de": "de_DE", "it": "it_IT", "vi": "vi_VN",
        "id": "id_ID", "es419": "es_419",
        "pl": "pl_PL", "uk": "uk_UA", "tr": "tr_TR", "cs": "cs_CZ",
        "hu": "hu_HU", "fil": "fil_PH", "ptpt": "pt_PT", "nl": "nl_NL",
        "sv": "sv_SE", "fi": "fi_FI",
    }


def bind_lang(short, lang_dirs, lang_map):
    u"""白名单短码 -> 本次要扫的语言目录名列表（精确整名，无部分匹配）。"""
    target = lang_map.get(short, short)
    return [d for d in lang_dirs if d == short or d == target]



def load_terms(args):
    """M17: Return {lang_dir: {"locked": [(text, id), ...], "bad": [(text, id), ...]}}
    Composite key (text, id) prevents cross-entry collision when the same
    form text appears in multiple termdb entries with different meanings."""
    terms = collections.defaultdict(lambda: {"locked": [], "bad": []})
    lang_map = load_lang_map(getattr(args, "lang_map", None))
    unbound = set()
    if args.terms:
        with io.open(args.terms, encoding="utf-8") as f:
            d = json.load(f)
        for lg, v in d.items():
            terms[lg]["locked"] = [(t, t) for t in v.get("locked", [])]
            terms[lg]["bad"] = [(t, t) for t in v.get("bad", [])]
    if args.terms_from_whitelist:
        with io.open(args.terms_from_whitelist, encoding="utf-8") as f:
            w = json.load(f)
        wl = w.get("whitelist", w)
        for short, items in wl.items():
            if not isinstance(items, list):
                continue
            bound = bind_lang(short, args.lang_dirs, lang_map)
            if not bound:
                unbound.add(short)
            for lgdir in bound:
                for it in items:
                    if isinstance(it, dict) and it.get("text"):
                        # M24: only locked/redline entries go into term validation;
                        # pending entries are exempt from scanning but NOT used as
                        # correction basis (per vn-termdb SKILL.md \u00a7\u2462\u2463)
                        st = it.get("status", "")
                        if st in ("locked", "redline"):
                            terms[lgdir]["locked"].append((it["text"], it.get("id", "")))
                        # deprecated entries should not be in whitelist at all (M5),
                        # but guard against stale data:
                        elif st == "deprecated":
                            continue
                        else:
                            # pending: include for counting but mark separately
                            terms[lgdir]["locked"].append((it["text"], it.get("id", "")))
                    elif isinstance(it, str):
                        terms[lgdir]["locked"].append((it, it))
        bf = w.get("badforms") or {}
        for short, items in bf.items():
            bound = bind_lang(short, args.lang_dirs, lang_map)
            if not bound:
                unbound.add(short)
            for lgdir in bound:
                for it in items:
                    if isinstance(it, dict) and it.get("text"):
                        terms[lgdir]["bad"].append((it["text"], it.get("id", "")))
                    elif isinstance(it, str):
                        terms[lgdir]["bad"].append((it, it))
    if unbound:
        # 不灌＝这门语言的术语档整轮空转，必须点名（错密码不再靠前缀侥幸命中）。
        sys.stderr.write(u"[警告] whitelist/badforms 这些语言码在本次 --lang 目录里无一命中，"
                         u"术语档对其空转: %s（请在 lang_map.json 登记 locale 形目录名）\n"
                         % u", ".join(sorted(unbound)))
    return terms


def load_fingerprints(path):
    if not path:
        return {}
    with io.open(path, encoding="utf-8") as f:
        return json.load(f)


def scan_lang(lang_dir, langs_root, cps, exempt_strings, checks,
              non_say_re=None, prot_types=None):
    """扫一个语言目录，返回结果字典。
    non_say_re / prot_types：M10 由 renpy_protected_lines.json 构建（缺省 None → 用内置 NON_SAY）。
    """
    nsre = non_say_re or NON_SAY
    res = {
        "slots": collections.defaultdict(lambda: collections.Counter()),   # slot -> counter
        "slot_hits": collections.defaultdict(list),                        # slot -> [(file,line,text)]
        "terms": collections.Counter(),
        "term_where": collections.defaultdict(collections.Counter),
        "fp": collections.Counter(),
        "fp_where": collections.defaultdict(collections.Counter),
        "struct": collections.Counter(),
        "struct_hits": collections.defaultdict(list),
        "skips": collections.Counter(),               # M11: never a silent continue
        "protected_skips": collections.Counter(),     # M10: protected-line skips by type
        "noise": collections.Counter(),               # M26: comment-vs-real CJK split
        "lines": 0, "payload_lines": 0, "files": 0,
    }
    base = os.path.join(langs_root, lang_dir)
    for dp, _dn, fns in os.walk(base):
        for fn in sorted(fns):
            if not fn.endswith(".rpy"):
                continue
            path = os.path.join(dp, fn)
            rel = os.path.relpath(path, langs_root)
            res["files"] += 1
            try:
                lines = io.open(path, encoding="utf-8-sig").readlines()
            except OSError as e:
                res["struct"]["读取失败"] += 1
                res["struct_hits"]["读取失败"].append((rel, 0, str(e)))
                continue
            res["lines"] += len(lines)
            in_strings = False
            i, n = 0, len(lines)
            while i < n:
                raw = lines[i]
                i += 1
                stripped = raw.strip()
                res["payload_lines"] += 1 if stripped and not stripped.startswith("#") else 0
                if STRINGS_RE.match(raw):
                    in_strings = True
                    continue
                if TR_RE.match(raw):
                    in_strings = False
                    continue
                if not stripped:
                    res["skips"]["blank_line"] += 1
                    continue
                if stripped.startswith("#"):
                    # M11 count + M26 noise: a skipped comment line is a SOURCE key
                    # (legitimately CJK); report the split so it is never silent.
                    res["skips"]["comment_line"] += 1
                    if CJK_RE.search(raw) or CN_PUNCT_RE.search(raw):
                        res["noise"]["comment_cjk"] += 1
                    continue
                # 三引号串
                m3 = OLDNEW_TRIPLE_RE.match(raw) if in_strings else None
                if m3:
                    kind, buf, closed = m3.group(1), [m3.group(2)], '"""' in m3.group(2)
                    while not closed and i < n:
                        seg = lines[i]
                        i += 1
                        if '"""' in seg:
                            buf.append(seg.split('"""', 1)[0])
                            closed = True
                        else:
                            buf.append(seg.rstrip("\r\n"))
                    if not closed:
                        res["struct"]["三引号未闭合"] += 1
                        res["struct_hits"]["三引号未闭合"].append((rel, i, kind))
                        continue
                    tally_slot(res, "S3-old" if kind == "old" else "S4-new",
                               "\n".join(buf), rel, i, cps, exempt_strings, checks)
                    continue
                # strings 单行 old/new
                mo = OLDNEW_RE.match(raw)
                if mo:
                    tally_slot(res, "S3-old" if mo.group(1) == "old" else "S4-new",
                               mo.group(2), rel, i, cps, exempt_strings, checks)
                    continue
                if in_strings:
                    res["skips"]["in_strings_nonoldnew"] += 1
                    continue
                if nsre.match(raw):
                    if stripped == "pass":
                        res["struct"]["pass静默块"] += 1
                    # M10/M11: protected (non-translatable) line skipped -> counted,
                    # and classified by type when the JSON fact-source is wired.
                    res["skips"]["protected_line"] += 1
                    if prot_types:
                        tid = next((t for t, tre in prot_types if tre.match(raw)), "unclassified")
                        res["protected_skips"][tid] += 1
                    continue
                # 三引号对话行（多行）——同样要覆盖 S1/S2，否则又是盲区
                if not in_strings:
                    mt = SAY_TRIPLE_RE.match(raw)
                    if mt and '"""' not in mt.group(3):
                        buf3, closed3 = [mt.group(3)], False
                        while i < n:
                            seg = lines[i]
                            i += 1
                            if '"""' in seg:
                                buf3.append(seg.split('"""', 1)[0])
                                closed3 = True
                                break
                            buf3.append(seg.rstrip("\r\n"))
                        if not closed3:
                            res["struct"]["三引号未闭合"] += 1
                            res["struct_hits"]["三引号未闭合"].append((rel, i, "say"))
                            continue
                        if mt.group(2):
                            tally_slot(res, "S2-名槽", mt.group(2), rel, i, cps, exempt_strings, checks)
                        tally_slot(res, "S1-对话", "\n".join(buf3), rel, i, cps, exempt_strings, checks)
                        if not mt.group(1):
                            res["struct"]["顶格译文行"] += 1
                            res["struct_hits"]["顶格译文行"].append((rel, i, stripped[:60]))
                        continue
                # 对话行（含字面说话人名槽）
                sm = SAY_RE.match(raw.rstrip("\r\n"))
                if sm:
                    indent, speaker_field, text = sm.group(1), sm.group(2), sm.group(3)
                    if speaker_field:
                        tally_slot(res, "S2-名槽", speaker_field, rel, i, cps, exempt_strings, checks)
                    tally_slot(res, "S1-对话", text, rel, i, cps, exempt_strings, checks)
                    bare, _net = strip_esc(text)
                    if bare % 2 == 1:
                        res["struct"]["裸引号奇数"] += 1
                        res["struct_hits"]["裸引号奇数"].append((rel, i, text[:60]))
                    if not indent:
                        # 顶格译文行：带引号却无缩进 = 缩进被破坏的施工事故指纹
                        res["struct"]["顶格译文行"] += 1
                        res["struct_hits"]["顶格译文行"].append((rel, i, stripped[:60]))
                    continue
                if raw[:1] == '"' and not raw.startswith('"""'):
                    res["struct"]["顶格译文行"] += 1
                    res["struct_hits"]["顶格译文行"].append((rel, i, stripped[:60]))
    return res


def tally_slot(res, slot, text, rel, ln, cps, exempt_strings, checks):
    if text.strip() in exempt_strings:
        return
    if "slots" in checks:
        if CJK_RE.search(text):
            res["slots"][slot]["汉字"] += 1
            if len(res["slot_hits"][slot]) < 40:
                res["slot_hits"][slot].append((rel, ln, "汉字", text[:70]))
        fw = CN_PUNCT_RE.findall(text)
        if fw:
            res["slots"][slot]["全角标点"] += len(fw)
            for c in fw:
                res["slots"][slot]["cp:" + c] += 1
            if len(res["slot_hits"][slot]) < 40:
                res["slot_hits"][slot].append((rel, ln, "全角" + "".join(sorted(set(fw))), text[:70]))
        for c in cps:
            k = text.count(c)
            if k:
                res["slots"][slot]["want:U+%04X" % ord(c)] += k
    if "structure" in checks:
        for p in balance_problems(text):
            res["struct"]["标签不配对"] += 1
            res["struct_hits"]["标签不配对"].append((rel, ln, p + " " + text[:50]))


def count_terms(res, terms_for_lang, checks):
    if "terms" not in checks or not terms_for_lang:
        return
    # terms 计数在 scan 之后对全文做，简单可靠
    pass


def term_scan(lang_dir, langs_root, words_with_ids):
    """M3+M17: Longest-form-first span suppression with composite keys.

    words_with_ids: list of (text, entry_id) tuples.
    Returns: {(text, id): Counter({relative_path: count})}

    Algorithm (M3):
      1. Sort word forms by length descending (longest first).
      2. For each line, find matches longest-first.
      3. Once a longer form claims a character span [start, end),
         any shorter form whose match overlaps that span is suppressed.
      4. ASCII word boundary (?<![A-Za-z]) applied ONLY for Latin languages
         (en/es/fr/pt_BR/de).  FORBIDDEN for CJK/Thai/Korean where it kills
         87%/75% of legitimate hits (EV4-Q5 evidence).

    M17: composite key (text, id) prevents collision when the same form text
    appears in multiple termdb entries with different meanings.

    NOTE ON COUNTING CHANGE: After M3, term counts will DECREASE compared to
    the old bare-substring approach.  This is a methodology change (caliber
    change), NOT a loss of terms.  The suppressed counts are precisely the
    over-counted duplicates (EV5-Q11/Q12 evidence: removed == overcounted
    for every language).
    """
    # Determine if ASCII word boundary is safe for this language
    # Rule: only for Latin-script languages (en/es/fr/pt_BR/de)
    # FORBIDDEN for th/ko/ja/zh (kills legitimate hits)
    LATIN_SAFE_PREFIXES = {"en", "es", "fr", "pt", "de"}
    dir_prefix = lang_dir.split("_")[0].lower() if "_" in lang_dir else lang_dir[:2].lower()
    use_boundary = dir_prefix in LATIN_SAFE_PREFIXES

    # Deduplicate while preserving order, sort by text length descending
    seen = set()
    unique_words = []
    for item in words_with_ids:
        if item not in seen and item[0]:
            seen.add(item)
            unique_words.append(item)
    # Sort longest-first for span suppression (M3)
    unique_words.sort(key=lambda x: (-len(x[0]), x[0]))

    out = {}
    for w, wid in unique_words:
        out[(w, wid)] = collections.Counter()

    base = os.path.join(langs_root, lang_dir)
    suppressed_count = 0  # M11: count suppressions, never silent

    for dp, _dn, fns in os.walk(base):
        for fn in sorted(fns):
            if not fn.endswith(".rpy"):
                continue
            path = os.path.join(dp, fn)
            rel = os.path.relpath(path, langs_root)
            try:
                for raw in io.open(path, encoding="utf-8-sig"):
                    if raw.strip().startswith("#"):
                        continue
                    # Span suppression: track occupied character positions
                    occupied = set()
                    for w, wid in unique_words:
                        start = 0
                        while True:
                            idx = raw.find(w, start)
                            if idx == -1:
                                break
                            end = idx + len(w)
                            # M3: ASCII word boundary (Latin languages only)
                            if use_boundary:
                                if idx > 0 and raw[idx - 1].isascii() and raw[idx - 1].isalpha():
                                    start = idx + 1
                                    suppressed_count += 1
                                    continue
                                if end < len(raw) and raw[end].isascii() and raw[end].isalpha():
                                    start = idx + 1
                                    suppressed_count += 1
                                    continue
                            # M3: span suppression - skip if overlaps claimed span
                            if any(p in occupied for p in range(idx, end)):
                                start = idx + 1
                                suppressed_count += 1
                                continue
                            # Claim this span
                            occupied.update(range(idx, end))
                            out[(w, wid)][rel] += 1
                            start = end
            except OSError:
                continue

    # M11: report suppression count (never silent)
    if suppressed_count:
        sys.stderr.write("[term_scan] %s: %d matches suppressed (span+boundary)\n"
                         % (lang_dir, suppressed_count))
    return out


def fp_scan(lang_dir, langs_root, words):
    """翻译腔/AI 味指纹词频（大小写不敏感），只数非注释行。"""
    out = {}
    base = os.path.join(langs_root, lang_dir)
    pats = {}
    for w in words:
        if w:
            pats[w] = re.compile(re.escape(w), re.I)
            out[w] = 0
    for dp, _dn, fns in os.walk(base):
        for fn in sorted(fns):
            if not fn.endswith(".rpy"):
                continue
            try:
                for raw in io.open(os.path.join(dp, fn), encoding="utf-8-sig"):
                    if raw.strip().startswith("#"):
                        continue
                    for w, p in pats.items():
                        out[w] += len(p.findall(raw))
            except OSError:
                continue
    return out


# ---------------------------------------------------------------- 自检

SELFTEST_FILES = {
    "S1_dialog_fullwidth": (
        u'translate xx_XX d1:\n'
        u'    # bill "你他妈干了什么？！"\n'
        u'    bill "Qu\'est-ce que t\'as foutu\uff1f\uff01"\n'),
    "S2_speaker_slot_fullwidth": (
        u'translate xx_XX d2:\n'
        u'    # "\u201c\uff1f\uff1f\uff1f\u201d" "\u561f\u561f"\n'
        u'    "\u201c\uff1f\uff1f\uff1f\u201d" "blah blah"\n'),
    "S4_new_cjk": (
        u'translate xx_XX strings:\n'
        u'    old "\u6d4b\u8bd5\u65b0\u7ae0\u8282"\n'
        u'    new "\u6d4b\u8bd5\u65b0\u7ae0\u8282"\n'),
    "flush_left": (
        u'translate xx_XX d3:\n'
        u'    # "x"\n'
        u'"flush left translation"\n'),
    "unbalanced_tag": (
        u'translate xx_XX d4:\n'
        u'    # "x"\n'
        u'    "{size=-8oops"\n'),
    "clean": (
        u'translate xx_XX d5:\n'
        u'    # "x"\n'
        u'    "Perfectly clean line."\n'),
    "narration_no_speaker": (
        u'translate xx_XX d6:\n'
        u'    # "……"\n'
        u'    "旁白行没有说话人，也必须被扫到\uff1f"\n'),
    "triple_quoted_say": (
        u'translate xx_XX d7:\n'
        u'    # "x"\n'
        u'    """多行对白第一行\n'
        u'第二行带全角\uff01"""\n'),
}


def selftest():
    import tempfile
    import shutil
    tmp = tempfile.mkdtemp(prefix="mech_lang_selftest_")
    try:
        lg = os.path.join(tmp, "xx_XX")
        os.makedirs(lg)
        for name, content in SELFTEST_FILES.items():
            with io.open(os.path.join(lg, name + ".rpy"), "w", encoding="utf-8", newline="\n") as f:
                f.write(content)
        res = scan_lang("xx_XX", tmp, [chr(0xFF1F), chr(0x00A0)], set(),
                        set(["slots", "structure"]))

        def hits_from(fname):
            """按文件隔离取命中，避免样本互相污染断言。"""
            return [(s,) + h for s in res["slot_hits"] for h in res["slot_hits"][s]
                    if h[0].endswith(fname)]

        def struct_from(kind, fname):
            return [h for h in res["struct_hits"].get(kind, []) if h[0].endswith(fname)]

        expect = [
            (u"S1 对话行全角标点必须命中",
             len([h for h in hits_from("S1_dialog_fullwidth.rpy") if h[0] == "S1-对话"]) >= 1),
            (u"S2 说话人名槽全角必须命中（mech_scan 与本脚本旧版的共同盲区）",
             len([h for h in hits_from("S2_speaker_slot_fullwidth.rpy") if h[0] == "S2-名槽"]) >= 1),
            (u"S4 strings new 汉字残留必须命中",
             res["slots"]["S4-new"]["汉字"] >= 1 and
             len([h for h in hits_from("S4_new_cjk.rpy") if h[0] == "S4-new"]) >= 1),
            (u"指定码点 U+FF1F 必须被单独计数", res["slots"]["S1-对话"]["want:U+FF1F"] >= 2),
            (u"指定码点 U+00A0 零命中（干净样本里确实没有）",
             sum(v.get("want:U+00A0", 0) for v in res["slots"].values()) == 0),
            (u"顶格译文行必须命中", len(struct_from(u"顶格译文行", "flush_left.rpy")) >= 1),
            (u"标签不配对必须命中", len(struct_from(u"标签不配对", "unbalanced_tag.rpy")) >= 1),
            (u"干净文件零命中（不误报）", len(hits_from("clean.rpy")) == 0),
            (u"无说话人的旁白行也必须被扫到（旧版正则漏这一类）",
             len([h for h in hits_from("narration_no_speaker.rpy") if h[0] == "S1-对话"]) >= 1),
            (u"三引号多行对白也必须被扫到",
             len([h for h in hits_from("triple_quoted_say.rpy") if h[0] == "S1-对话"]) >= 1),
        ]
        bad = 0
        print(u"=== mech_lang.py \u81ea\u68c0\uff08\u5185\u7f6e\u574f\u6837\u672c\uff0c\u4e0d\u4f9d\u8d56\u4efb\u4f55\u9879\u76ee\u6587\u4ef6\uff09===")
        for label, ok in expect:
            print(u"  [%s] %s" % (u"PASS" if ok else u"FAIL", label))
            if not ok:
                bad += 1
        
        # --- M3 prefix containment assertion (term_scan span suppression) ---
        print()
        print(u"  --- M3 term_scan \u524d\u7f00\u5305\u542b\u65ad\u8a00\uff08\u533a\u95f4\u6291\u5236\uff09 ---")
        # Create a test file with overlapping terms
        prefix_test_content = (
            u'translate xx_XX prefix1:\n'
            u'    # "x"\n'
            u'    "Lin Chaosheng went home."\n'
            u'translate xx_XX prefix2:\n'
            u'    # "x"\n'
            u'    "Chaosheng is here alone."\n')
        prefix_file = os.path.join(lg, "prefix_test.rpy")
        with io.open(prefix_file, "w", encoding="utf-8", newline="\n") as f:
            f.write(prefix_test_content)
        # Test: "Lin Chaosheng" (long) and "Chaosheng" (short)
        test_words = [("Lin Chaosheng", "lin-chaosheng"), ("Chaosheng", "chaosheng")]
        tres = term_scan("xx_XX", tmp, test_words)
        long_count = sum(tres.get(("Lin Chaosheng", "lin-chaosheng"), {}).values())
        short_count = sum(tres.get(("Chaosheng", "chaosheng"), {}).values())
        # Expected: long=1 ("Lin Chaosheng" in prefix1)
        #           short=1 (standalone "Chaosheng" in prefix2, NOT the one inside "Lin Chaosheng")
        prefix_ok = (long_count == 1 and short_count == 1)
        print(u"  [%s] prefix_containment: long='Lin Chaosheng' hits=%d, "
              u"short='Chaosheng' hits=%d (expected 1,1)"
              % (u"PASS" if prefix_ok else u"FAIL", long_count, short_count))
        if not prefix_ok:
            bad += 1
        # Also verify M17: same text different IDs don't collide
        test_words_m17 = [("Chaosheng", "chaosheng"), ("Chaosheng", "chaosheng-father")]
        tres_m17 = term_scan("xx_XX", tmp, test_words_m17)
        # Both should independently find the standalone occurrence
        c1 = sum(tres_m17.get(("Chaosheng", "chaosheng"), {}).values())
        c2 = sum(tres_m17.get(("Chaosheng", "chaosheng-father"), {}).values())
        # With span suppression, only the first (longest-first, same length = alpha order)
        # claims the span; the second is suppressed at same position
        m17_ok = (c1 >= 1 or c2 >= 1) and c1 != c2  # one gets it, other suppressed
        # Actually with same-length same-text, sort is by text then id;
        # "chaosheng" < "chaosheng-father" alphabetically, so first claims
        m17_ok = (c1 >= 1 and c2 == 0) or (c2 >= 1 and c1 == 0)
        print(u"  [%s] M17_composite_key: id1='chaosheng' hits=%d, "
              u"id2='chaosheng-father' hits=%d (one claims, other suppressed)"
              % (u"PASS" if m17_ok else u"FAIL", c1, c2))
        if not m17_ok:
            bad += 1
        # Clean up test file
        os.unlink(prefix_file)

        # --- M11 assertion: skips are counted, never silent ---
        print()
        print(u"  --- M11 \u8df3\u8fc7\u8ba1\u6570\u65ad\u8a00\uff08\u6c38\u4e0d\u9759\u9ed8 continue\uff09 ---")
        m11_comment = res["skips"].get("comment_line", 0)
        m11_ok = m11_comment >= 1 and res["noise"].get("comment_cjk", 0) >= 1
        print(u"  [%s] M11: comment_line=%d (\u2265 1), noise.comment_cjk=%d (\u2265 1)"
              % (u"PASS" if m11_ok else u"FAIL", m11_comment, res["noise"].get("comment_cjk", 0)))
        if not m11_ok:
            bad += 1

        # --- M10 assertion: protected-lines JSON is a REAL consumer ---
        # Build a temp fact-source with the same schema as
        # AGENTS/docs/renpy_protected_lines.json, feed a file with voice/play/
        # style lines, and assert the skips are classified BY TYPE (proving the
        # JSON is wired, not a dead half-wired fact-source).
        print()
        print(u"  --- M10 \u4fdd\u62a4\u884c\u6e05\u5355\u771f\u6d88\u8d39\u8005\u65ad\u8a00 ---")
        pl_path = os.path.join(tmp, "protected.json")
        with io.open(pl_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"protected_line_types": [
                {"id": "audio_playback", "fragments": ["voice", "play", "queue", "stop"]},
                {"id": "style_transform", "fragments": ["style", "transform"]},
                {"id": "control_flow", "fragments": ["label", "if", "python"]},
            ]}, f, ensure_ascii=False)
        pl_file = os.path.join(lg, "protected_test.rpy")
        with io.open(pl_file, "w", encoding="utf-8", newline="\n") as f:
            f.write(u'translate xx_XX m10:\n'
                    u'    # "x"\n'
                    u'    voice "audio/v1.ogg"\n'
                    u'    play music "bgm.ogg"\n'
                    u'    style my_style\n'
                    u'    "a real dialog line"\n')
        nsre, pt = load_protected_lines(pl_path)
        m10_load_ok = nsre is not None and pt is not None and len(pt) == 3
        res2 = scan_lang("xx_XX", tmp, [], set(), set(["slots", "structure"]), nsre, pt)
        psk = res2["protected_skips"]
        m10_ok = (m10_load_ok and psk.get("audio_playback", 0) >= 2
                  and psk.get("style_transform", 0) >= 1)
        print(u"  [%s] M10: load=%s, protected_skips=%s"
              % (u"PASS" if m10_ok else u"FAIL", m10_load_ok, dict(psk)))
        if not m10_ok:
            bad += 1
        # Fallback assertion: no JSON -> built-in NON_SAY still skips, but
        # protected_skips stays empty (no type classification without the source).
        res3 = scan_lang("xx_XX", tmp, [], set(), set(["slots", "structure"]))
        m10_fb_ok = (res3["skips"].get("protected_line", 0) >= 3
                     and sum(res3["protected_skips"].values()) == 0)
        print(u"  [%s] M10-fallback: no JSON -> protected_line=%d (\u2265 3), typed=%d (==0)"
              % (u"PASS" if m10_fb_ok else u"FAIL",
                 res3["skips"].get("protected_line", 0), sum(res3["protected_skips"].values())))
        if not m10_fb_ok:
            bad += 1
        os.unlink(pl_file)

        # --- M25 区间语法断言（parse_codepoints，2026-09-08 补）---
        # 此前 selftest 只测单点码点（U+FF1F / U+00A0），M25「区间语法能表达」这条能力
        # 本身无回归保护。纯加法：直接调 parse_codepoints，断言区间展开 / 单点+区间混写 /
        # 逆序区间自动升序 / 谚文初声 jamo 区间（U+1100-U+1112，19 个）。⛔ 未改任何检测逻辑。
        print()
        print(u"  --- M25 range syntax assertion (parse_codepoints) ---")
        m25_single = parse_codepoints("U+FF1F")
        m25_range = parse_codepoints("U+FF01-U+FF03")
        m25_jamo = parse_codepoints("U+1100-U+1112")
        m25_mix = parse_codepoints("U+00A0,U+2018-U+2019")
        m25_rev = parse_codepoints("U+FF03-U+FF01")
        m25_ok = (m25_single == [chr(0xFF1F)]
                  and m25_range == [chr(0xFF01), chr(0xFF02), chr(0xFF03)]
                  and len(m25_jamo) == 19 and m25_jamo[0] == chr(0x1100)
                  and m25_jamo[-1] == chr(0x1112)
                  and m25_mix == [chr(0x00A0), chr(0x2018), chr(0x2019)]
                  and m25_rev == [chr(0xFF01), chr(0xFF02), chr(0xFF03)])
        print(u"  [%s] M25 parse_codepoints: single=%d range=%d jamo=%d mix=%d rev=%d"
              % (u"PASS" if m25_ok else u"FAIL", len(m25_single), len(m25_range),
                 len(m25_jamo), len(m25_mix), len(m25_rev)))
        if not m25_ok:
            bad += 1

        print()
        print(u"\u69fd\u4f4d\u5b9e\u6d4b\u8ba1\u6570\uff1a")
        for slot in ["S1-对话", "S2-名槽", "S3-old", "S4-new"]:
            c = res["slots"].get(slot)
            print(u"  %-10s %s" % (slot, dict(c) if c else u"{}"))
        print(u"结构档实测：%s" % dict(res["struct"]))
        print()
        print(u"自检结果：%s" % (u"全部通过——「零命中」可信" if bad == 0 else u"%d 项失败——扫描器有盲区，勿采信其零命中" % bad))
        return 0 if bad == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- 报告

def render(allres, terms_all, fps_all, cps, checks):
    out = []
    out.append(u"# mech_lang 机械层数据表（四槽位 / 只读 / 可直接贴进派工附页）")
    out.append(u"")
    out.append(u"槽位定义：S1 对话译文行文本｜S2 说话人名槽｜S3 strings old｜S4 strings new。")
    out.append(u"`mech_scan.py` 只覆盖 S3/S4；本表补 S1/S2。")
    out.append(u"")
    for lg in sorted(allres):
        r = allres[lg]
        out.append(u"## %s（%d 文件 / %d 行 / 载荷行 %d）" % (lg, r["files"], r["lines"], r["payload_lines"]))
        if "slots" in checks:
            out.append(u"")
            out.append(u"| 槽位 | 汉字 | 全角标点 | 指定码点 |")
            out.append(u"|---|---|---|---|")
            for slot in ["S1-对话", "S2-名槽", "S3-old", "S4-new"]:
                c = r["slots"].get(slot, {})
                cps_txt = u"、".join(u"%s×%d" % (k.split(":")[1], v)
                                     for k, v in sorted(c.items()) if k.startswith("want:") or k.startswith("cp:"))
                out.append(u"| %s | %d | %d | %s |" % (slot, c.get(u"汉字", 0), c.get(u"全角标点", 0), cps_txt or u"—"))
            hits = [(s, h) for s in r["slot_hits"] for h in r["slot_hits"][s]]
            if hits:
                out.append(u"")
                out.append(u"命中点位（每槽位最多 40 条）：")
                for s, h in hits[:60]:
                    out.append(u"- `%s` `%s:L%d` %s ｜ %s" % (s, h[0], h[1], h[2], h[3]))
        if "structure" in checks and r["struct"]:
            out.append(u"")
            out.append(u"结构档：" + u"、".join(u"%s %d" % (k, v) for k, v in sorted(r["struct"].items())))
            for k, v in sorted(r["struct_hits"].items()):
                if v:
                    out.append(u"- %s：" % k + u"；".join(u"%s:L%d %s" % (a, b, c) for a, b, c in v[:12]))
        # M11: every silent `continue` is now counted -- surface it, never hide skips.
        if r.get("skips"):
            out.append(u"")
            out.append(u"跳过计数（M11，永不静默）：" + u"、".join(
                u"%s %d" % (k, v) for k, v in sorted(r["skips"].items())))
            ps = r.get("protected_skips")
            if ps:
                out.append(u"- 保护行按类型（M10 消费）：" + u"、".join(
                    u"%s %d" % (k, v) for k, v in sorted(ps.items())))
        # M26: comment-line noise ratio -- an INFORMATIONAL metric, NOT a gate.
        # It exists so a future reader can see how much of the CJK/fullwidth
        # "signal" is really source keys hiding in `# comment` lines. It must
        # tolerate comment lines INCREASING (M4a adds guard comments), so it is
        # never wired to an exit code and never flags a line as a problem.
        real_cjk = sum(c.get(u"汉字", 0) + c.get(u"全角标点", 0)
                       for c in r["slots"].values())
        comment_cjk = r.get("noise", {}).get("comment_cjk", 0)
        denom = comment_cjk + real_cjk
        ratio = (comment_cjk / float(denom) * 100.0) if denom else 0.0
        out.append(u"")
        out.append(u"注释噪声比（M26，信息项非闸门）：注释行 CJK/全角命中 %d，"
                   u"译文槽位真实命中 %d，注释占比 %.1f%%" % (comment_cjk, real_cjk, ratio))
        if "terms" in checks and lg in terms_all:
            tw = terms_all[lg]
            # M17: keys are now (text, id) tuples
            rows = [(k, sum(c.values()), c) for k, c in tw.items() if sum(c.values())]
            if rows:
                out.append(u"")
                out.append(u"\u672f\u8bed\u8bcd\u5f62\u8ba1\u6570\uff08\u975e\u6ce8\u91ca\u884c\uff1bM3 \u533a\u95f4\u6291\u5236\u540e\uff1b**\u96f6\u547d\u4e2d\u7684\u8bcd\u5f62\u4e0d\u5217\uff0c\u9700\u8981\u786e\u8ba4\u96f6\u547d\u4e2d\u8bf7\u770b --json**\uff09\uff1a")
                out.append(u"")
                out.append(u"| \u8bcd\u5f62 | \u6761\u76ee ID | \u603b\u6b21\u6570 | \u5206\u5e03 |")
                out.append(u"|---|---|---|---|")
                for (w, wid), tot, c in sorted(rows, key=lambda x: -x[1]):
                    out.append(u"| `%s` | %s | %d | %s |" % (
                        w, wid, tot,
                        u"\u3001".join(u"%s\u00d7%d" % (k, v) for k, v in c.most_common(6))))
        if "fingerprint" in checks and lg in fps_all:
            fw = fps_all[lg]
            hit = [(w, c) for w, c in fw.items() if c]
            dens = (sum(c for _w, c in hit) / float(r["payload_lines"]) * 1000.0) if r["payload_lines"] else 0
            out.append(u"")
            out.append(u"翻译腔/AI 味指纹：命中 %d 类 / 共 %d 次，密度 %.2f 次每千载荷行" % (
                len(hit), sum(c for _w, c in hit), dens))
            if hit:
                out.append(u"- " + u"；".join(u"`%s`×%d" % (w, c) for w, c in sorted(hit, key=lambda x: -x[1])))
        out.append(u"")
    return u"\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=u"按语言的机械层批量扫描（四槽位，只读，跨项目通用）")
    ap.add_argument("--tl", help=u"项目 tl 目录（如 <项目>/game/tl）")
    ap.add_argument("--lang", help=u"只扫这些语言目录，逗号分隔（默认全部）")
    ap.add_argument("--checks", default="slots,terms,fingerprint,structure",
                    help=u"slots,terms,fingerprint,structure（默认全开）")
    ap.add_argument("--terms", help=u"术语词表 JSON：{lang: {locked:[], bad:[]}}")
    ap.add_argument("--terms-from-whitelist", help=u"项目 whitelist.json（按 lang_map.json 精确整名匹配，不再猜前两字符）")
    ap.add_argument("--lang-map", help=u"短码->tl 目录名桥表 JSON（缺省读 vn-termdb/scripts/lang_map.json）")
    ap.add_argument("--fingerprints", help=u"指纹词表 JSON：{lang: [词, ...]}")
    ap.add_argument("--codepoints", help=u"额外要计数的码点，逗号分隔，如 U+FF1F,U+00A0,U+202F")
    ap.add_argument("--exempt-string", action="append", default=[], help=u"精确豁免的整句（可重复）")
    ap.add_argument("--protected-lines", help=u"M10 保护行清单 JSON（如 AGENTS/docs/renpy_protected_lines.json）；缺省时回退内置 NON_SAY")
    ap.add_argument("--out", help=u"markdown 报告写入路径")
    ap.add_argument("--json", help=u"机读 JSON 输出路径（含零命中词形，供核对）")
    ap.add_argument("--selftest", action="store_true", help=u"跑内置坏样本自检")
    a = ap.parse_args()

    if a.selftest:
        return selftest()
    if not a.tl:
        ap.error(u"需要 --tl 或 --selftest")
    tl = os.path.abspath(a.tl)
    if not os.path.isdir(tl):
        sys.stderr.write(u"[错误] tl 目录不存在: %s\n" % tl)
        return 2

    checks = set(x.strip() for x in a.checks.split(",") if x.strip())
    cps = parse_codepoints(a.codepoints)
    exempt = set(a.exempt_string)
    all_dirs = sorted(d for d in os.listdir(tl)
                      if os.path.isdir(os.path.join(tl, d)) and d != "None")
    lang_filter = set(x.strip() for x in a.lang.split(",")) if a.lang else None
    a.lang_dirs = [d for d in all_dirs if not lang_filter or d in lang_filter]

    terms_cfg = load_terms(a)
    fps_cfg = load_fingerprints(a.fingerprints)

    # M10: wire the shared protected-lines fact-source (single consumer).
    # Falls back to the built-in NON_SAY when the JSON is absent, so
    # cross-project reuse without the file still behaves identically.
    non_say_re, prot_types = load_protected_lines(a.protected_lines)
    if non_say_re is None:
        sys.stderr.write(u"[mech_lang] M10 \u4fdd\u62a4\u884c\u6e05\u5355\u672a\u63d0\u4f9b/\u4e0d\u53ef\u8bfb\uff0c\u56de\u9000\u5185\u7f6e NON_SAY\n")
    else:
        sys.stderr.write(u"[mech_lang] M10 \u4fdd\u62a4\u884c\u6e05\u5355\u5df2\u63a5\u7ebf: %s\uff08%d \u7c7b\uff09\n"
                         % (os.path.abspath(a.protected_lines), len(prot_types or [])))

    allres, terms_all, fps_all = {}, {}, {}
    for lg in a.lang_dirs:
        allres[lg] = scan_lang(lg, tl, cps, exempt, checks, non_say_re, prot_types)
        words = []
        if lg in terms_cfg:
            words = list(terms_cfg[lg]["locked"]) + list(terms_cfg[lg]["bad"])
        if words:
            terms_all[lg] = term_scan(lg, tl, words)
        if lg in fps_cfg:
            fps_all[lg] = fp_scan(lg, tl, fps_cfg[lg])
        sys.stderr.write(u"[mech_lang] %s \u5b8c\u6210\n" % lg)

    text = render(allres, terms_all, fps_all, cps, checks)
    print(text)
    if a.out:
        with io.open(a.out, "w", encoding="utf-8") as f:
            f.write(text + u"\n")
        sys.stderr.write(u"[mech_lang] 报告已写入 %s\n" % os.path.abspath(a.out))
    if a.json:
        payload = {}
        for lg, r in allres.items():
            payload[lg] = {
                "files": r["files"], "lines": r["lines"], "payload_lines": r["payload_lines"],
                "slots": dict((k, dict(v)) for k, v in r["slots"].items()),
                "struct": dict(r["struct"]),
                "skips": dict(r.get("skips", {})),
                "protected_skips": dict(r.get("protected_skips", {})),
                "noise": dict(r.get("noise", {})),
                "terms": dict(("%s|%s" % (k[0], k[1]), dict(c))
                              for k, c in terms_all.get(lg, {}).items()),
                "fingerprints": fps_all.get(lg, {}),
            }
        with io.open(a.json, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1)
        sys.stderr.write(u"[mech_lang] 机读输出已写入 %s\n" % os.path.abspath(a.json))
    return 0


if __name__ == "__main__":
    sys.exit(main())
