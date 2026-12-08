# -*- coding: utf-8 -*-
"""视觉小说「对外人工审阅补充材料包」生成器（跨项目复用，只读项目文件）。

用法（在任何 Ren'Py 项目上）：
    python make_review_kit.py --project <项目根> --langs es_ES fr_FR --out <输出目录>
                             [--docs <模板目录>] [--termdb <termdb.yaml>]
                             [--scenes <scenes.json>] [--corpus-glob "scripts/*.rpy"]

产出：
    01_side_by_side_<langs>.csv   逐块对照表（场景/说话人/原文/各语译文/Block ID/意见空列）
    02_terminology_<langs>.csv    对外版术语表（排除 deprecated，不带内部 log 与争论）
    04_punctuation_measured.md    实测排印码点表（纯机械，直接可贴给审阅者）
    _selfcheck.txt                交付前自检数字（异常时退出码 1）
    以及 --docs 给的模板：把实测值代入 {PLACEHOLDER} 后写出，残留占位符会报警

设计要点（都是实测踩过的坑，改动前请先读）：
 1. 说话人从 tl 自带的注释 `# <变量> "原文"` 解析，不靠猜；narration 为无前缀块。
 2. 切块正则必须容忍行号注释带缩进，并**给 re.split 带上 re.M**（$ 在非多行模式下
    只会碰文件尾，实测踩过：忘带 re.M 后整文件被当成一块）。
    否则 strings 层的 old/new 会被并进上一个台词块。
 3. `strings` 会被当成块 id 匹配上，且台词块尾部常多带一条 `translate X strings:` 抬头，
    必须显式排除，否则台词块被误判为界面串。
 4. 同一 .rpy 可含多轮生成批（中途再现 `# TODO: Translation updated`）：同 id 后写覆盖、
    同一源行可能出现两个不同 id，须自检并报出。
 5. tl 里的 `Source file:line` 注释本身会错位几行，故 Block ID 才是唯一报告锚点。
 6. 读文件一律 utf-8-sig（部分带 BOM）；CSV 输出带 BOM 以便 Excel 直开。
 7. 块 id 是 Ren'Py 标识符，**含大写字母**（label 常写成 chapter0A_1_xxxxxx）。只写
    [0-9a-z_] 会把整篇台词块误判成界面串、Block ID 整列丢失（实证：某项目 367/367 行
    的 Block ID 全成了 "(strings layer)"，说话人整列标成 on-screen text）。
 8. 手工维护的译本可能整文件不带 `# <路径>:<行号>` 注释（实证：某项目英文本 5 个章节
    文件 0 条注释却有 150~992 个块头）。此时退回按 `translate` 块头切块，否则该语言整层
    丢块、并排表被当成没翻译。源路径由 tl 文件名反查同名源脚本，行号交给 anchor_blocks
    按原文文本对号还原。
 9. 第一参（说话人）与台词都可能是单引号（实证 `'???' "I'm so hungry..."`）；只认双引号
    会把整行丢进 junk、译文列留空，还逃过空译文自检。
10. Character 定义未必在 `game/*.rpy` 根级，剧本常放 `game/scripts/`；只 glob 根级会静默
    抽不到说话人，整列退化成变量名。
本脚本对 --project 下的任何文件只读，不写回。
"""
import argparse
import csv
import hashlib
import datetime
import pathlib
import re
import subprocess
import sys
import unicodedata
from collections import Counter, OrderedDict

CJK = re.compile(r"[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]")

# 中文 Windows 控制台默认 cp936，译文里的重音字符与中文提示会直接 UnicodeEncodeError
# 把整个进程带崩（实证过本项目的 lint 同类坑），开场就把输出换成 UTF-8。
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# 常见非 ASCII 码点的英文说明，供实测排印表使用
CP_LABEL = {
    0x00A0: "NO-BREAK SPACE",
    0x2013: "EN DASH",
    0x2014: "EM DASH",
    0x2018: "LEFT SINGLE QUOTE",
    0x2019: "RIGHT SINGLE QUOTE (apostrophe)",
    0x201C: "LEFT DOUBLE QUOTE",
    0x201D: "RIGHT DOUBLE QUOTE",
    0x2026: "HORIZONTAL ELLIPSIS",
    0x00AB: "LEFT GUILLEMET",
    0x00BB: "RIGHT GUILLEMET",
    0x00BF: "INVERTED QUESTION MARK",
    0x00A1: "INVERTED EXCLAMATION",
    0x201E: "DOUBLE LOW-9 QUOTE (German opening)",
    0xFF1F: "FULLWIDTH QUESTION MARK",
    0xFF01: "FULLWIDTH EXCLAMATION",
    0x300C: "LEFT CORNER BRACKET (CJK)",
    0x300D: "RIGHT CORNER BRACKET (CJK)",
    0x300E: "LEFT WHITE CORNER BRACKET",
    0x300F: "RIGHT WHITE CORNER BRACKET",
    0x0027: "APOSTROPHE (straight)",
}

TYPE_LABEL = {
    "character": "person / name",
    "world": "in-world item",
    "ui": "interface",
    "org": "organisation / place",
    "method": "technique",
    "mech": "plot device",
    "speaker": "name slot",
    "whitelist": "spelling whitelist",
    "place": "place",
    "food": "food / dish",
}


def short_codes(lang_dir):
    """es_ES -> ['es_ES','es']；用于匹配 termdb 的 forms 键名。"""
    return [lang_dir, lang_dir.split("_")[0]]


# 见模块注释 9：第一参与台词都允许单/双引号；用 chr() 拼出来，避免多处转义出错
TOKEN_RE = r"""(?:\w+|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')"""
STR_RE = r"""(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)')"""


def g_str(m, a, b):
    """单/双引号两组捕获里取命中的那组。"""
    v = m.group(a)
    return v if v is not None else m.group(b)


def unquote_name(tok):
    """剥掉 RenPy 外层引号与各语弯引号/书名号，露出真正给玩家看的名字。"""
    pair = {chr(34): chr(34), chr(39): chr(39), "\u201c": "\u201d", "\u2018": "\u2019",
            "\u00ab": "\u00bb", "\u300c": "\u300d", "\u300e": "\u300f"}
    tok = tok.strip()
    while len(tok) >= 2 and tok[0] in pair and pair[tok[0]] == tok[-1]:
        tok = tok[1:-1].strip()
    # tl 里的第一参可能把引号转义成 \" 或 \'，还原后再给读者看
    tok = tok.replace(chr(92) + chr(34), chr(34)).replace(chr(92) + chr(39), chr(39))
    return tok


def source_for_tl(tl_path, project):
    """tl 文件名反查同名源脚本（见模块注释 8）；查不到返回 ""，行序退回文件序。"""
    for p in sorted((project / "game").rglob("*.rpy")):
        if {"tl", "cache", "saves"} & set(p.parts):
            continue
        if p.stem == tl_path.stem:
            return p.relative_to(project).as_posix()
    return ""


def read_tl(path, lang_dir, src_hint=""):
    """解析一个 tl .rpy，返回块列表。见模块注释 2/3/7/8/9。"""
    text = path.read_text(encoding="utf-8-sig")
    m = re.search(r"^translate (\S+)", text, re.M)
    lang_code = m.group(1) if m else lang_dir
    out = []
    str_seen = {}  # strings layer: pair by source text + occurrence
    # 注释 8：不带行号注释的手工译本，退回按 `translate` 块头切，否则整文件并成一块
    n_mark = len(re.findall(r"^[ \t]*# \S+?:\d+[ \t]*$", text, re.M))
    n_head = len(re.findall(r"^[ \t]*translate \S+ [0-9A-Za-z_]+:", text, re.M))
    by_header = bool(n_head) and n_mark * 2 < n_head
    splitter = (r'\n(?=[ \t]*(?:translate \S+ [0-9A-Za-z_]+:|old\s+"))' if by_header
                else r"\n(?=[ \t]*# \S+?:\d+[ \t]*$)")
    for n, ch in enumerate(re.split(splitter, text, flags=re.M)):
        m_line = re.search(r"^\s*# (\S+?):(\d+)[ \t]*$", ch, re.M)
        if by_header:
            src_path, src_no = src_hint, 0
        elif not m_line:
            continue
            continue
        else:
            src_path, src_no = m_line.group(1), int(m_line.group(2))
        src_file = re.sub(r"\.rpyc?$", "", (src_path or path.stem).rsplit("/", 1)[-1])
        m_id = re.search(r"^translate \S+ ([0-9A-Za-z_]+):", ch, re.M)
        has_id = bool(m_id) and m_id.group(1).lower() != "strings"
        block_id = m_id.group(1) if has_id else ""
        is_strings = not has_id
        src_txt, spk, tr = [], None, []
        junk = []  # 块内不是字符串的正文行（引擎语句、缺引号的畸形行）
        tr_spk = None  # 译文行自带的第一参：临时名字槽的目标语写法在此
        # keep the first line when a chunk starts with real content (old/new pairs)
        body = ch[ch.find("\n") + 1:] if re.match(r"^[ \t]*(#|translate\b)", ch) else ch
        for ln in body.splitlines():
            s = ln.strip()
            if not s or s.startswith("translate") or s.startswith("# TODO"):
                continue
            if s.startswith("#"):
                c = s[1:].strip()
                if c.startswith('old "') or c.startswith('new "'):
                    continue
                m_spk = re.match(r'^(' + TOKEN_RE + r')\s*' + STR_RE, c)
                if m_spk:
                    spk = m_spk.group(1)
                    src_txt.append(g_str(m_spk, 2, 3))
                else:
                    m_p = re.match(r"^" + STR_RE, c)
                    src_txt.append(g_str(m_p, 1, 2) if m_p else c)
                continue
            if s.startswith("old "):
                m_old = re.match(r'^old\s+"((?:[^"\\]|\\.)*)"', s)
                if m_old:
                    src_txt = [m_old.group(1)]
                else:
                    junk.append(s[:80])
                continue
            if s.startswith("new "):
                m_new = re.match(r'^new\s+"((?:[^"\\]|\\.)*)"', s)
                if m_new:
                    tr.append(m_new.group(1))
                else:
                    junk.append(s[:80])
                continue
            m_tr = re.match(r'^(' + TOKEN_RE + r')\s*' + STR_RE + r'$', s)
            if not m_tr:
                # tolerate a trailing statement word, e.g.  you "line" nointeract
                m_tr = re.match(r'^(' + TOKEN_RE + r')\s*' + STR_RE + r'\s+\w+\s*$', s)
            m_only = re.match(r"^" + STR_RE + r"$", s)
            if m_tr:
                spk = spk or m_tr.group(1)
                tr_spk = tr_spk or m_tr.group(1)
                tr.append(g_str(m_tr, 2, 3))
            elif m_only:
                tr.append(g_str(m_only, 1, 2))
            else:
                # 正文里剩的东西一律不并入译文：否则会把 `$ x = 1`、`call screen foo`
                # 这类引擎语句原样发给外部审阅者，而且因为“非空”而逃过空译文自检
                junk.append(s[:80])
        if not block_id and not [x for x in src_txt if x.strip()] and not tr:
            continue  # header-only chunk: do not emit an empty row
        if is_strings:
            # line comments drift and differ per language; pair UI strings by content
            h = hashlib.sha1(norm_text(" ".join(src_txt)).encode("utf-8")).hexdigest()[:10]
            str_seen[(src_file, h)] = str_seen.get((src_file, h), 0) + 1
            skey = f"strings:{src_file}:{h}#{str_seen[(src_file, h)]}"
        else:
            skey = ""
        out.append({
            "kind": "ui/menu string" if is_strings else "line",
            # src_no==0 说明是块头回退切的、行号未知：用块序号保底，避免 strings 键互相覆盖
            "key": block_id or skey or f"strings:{src_file}:{src_no or ('n%d' % n)}",
            "block_id": block_id,
            "src_file": src_file,
            "src_path": src_path,
            "src_line": src_no,
            "src_ref": (f"{src_path}:{src_no}" if src_no
                        else src_path or "(no line comments in this tl file)"),
            "speaker": spk or "",
            "tr_speaker": tr_spk or "",
            "source": " ".join(x for x in src_txt if x).replace('\\"', '"'),
            "translation": " ⏎ ".join(x for x in tr if x).replace('\\"', '"'),
            "junk": junk,
            "multi": max(0, len([x for x in tr if x]) - 1),
            "lang_code": lang_code,
        })
    return out


def load_speakers(project):
    """从 game/*.rpy 的 define 行抽 Character 变量 -> 原文显示名。

    写法必须兼容三种：Character("沈") / Character(__("陆")) / Character('K', color=...)。
    只适配双括号会把整列说话人静默误标（实测踩过）。
    """
    who = {}
    pat = r"^\s*define\s+(\w+)\s*=\s*Character\(\s*(?:__\s*\(\s*)?[\"']([^\"']*)[\"']"
    # 见模块注释 10：剧本常在 game/scripts/ 子目录，只扫根级会静默抽不到说话人
    src_files = [p for p in sorted((project / "game").rglob("*.rpy"))
                 if not {"tl", "cache", "saves"} & set(p.parts)]
    for p in src_files:
        for m in re.finditer(pat, p.read_text(encoding="utf-8-sig"), re.M):
            who[m.group(1)] = m.group(2)
    return who


def load_display_forms(project, langs):
    """从 tl 的 strings 层抽「原文显示名 -> 各语译名」，用于把说话人直接印成目标语。"""
    forms = {lg: {} for lg in langs}
    for lg in langs:
        for p in sorted((project / "game" / "tl" / lg).rglob("*.rpy")):
            txt = p.read_text(encoding="utf-8-sig")
            for m in re.finditer(r'old\s+"((?:[^"\\]|\\.)*)"\s*\n\s*new\s+"((?:[^"\\]|\\.)*)"', txt):
                # keep the on-screen spelling but undo Ren'Py escaping
                forms[lg].setdefault(m.group(1).replace(chr(92) + chr(34), chr(34)),
                                     m.group(2).replace(chr(92) + chr(34), chr(34)))
    return forms


def parse_form(raw):
    """一个词形字段可以是 ["a", "b"]、[a, b]、"a"、a 四种写法，全部吐成给人看的字符串。"""
    raw = raw.strip()
    if raw.startswith("["):
        inner = raw.strip("[]")
        quoted = re.findall(r'"((?:[^"\\]|\\.)*)"', inner)
        if quoted:
            return ", ".join(q.replace('\\"', '"') for q in quoted)
        return ", ".join(x.strip().strip('"').strip("'") for x in inner.split(",") if x.strip())
    return raw.strip('"').strip("'")


def forms_lines(entry):
    """只取 `forms:` 子块里的行，否则会把 note:/status:/log: 当成词形键。"""
    out, seen = [], False
    for ln in entry.splitlines():
        if re.match(r"^\s*forms:\s*$", ln):
            seen = True
            continue
        if seen:
            if ln.strip() and not ln.startswith("    "):
                break
            out.append(ln)
    return out


def term_rows(termdb_path, langs, src_label="Chinese"):
    """从 termdb.yaml 导对外版术语表，返回 (rows, stats)。

    stats 做条数对账：解析多少条、多少条无目标语词形、多少条废止、多少条键名歧义。
    静默漏条目比报错危险（实测：127 条非废止只导出 96 条，没对账行根本看不出来）。
    """
    stats = {"parsed": 0, "deprecated": 0, "no_form": 0, "exported": 0,
             "no_source_field": 0, "ambiguous": 0}
    if not termdb_path or not termdb_path.exists():
        return [], stats
    tb = termdb_path.read_text(encoding="utf-8-sig")
    rows = []
    for e in re.split(r"\n(?=- id: )", tb):
        if not re.match(r"- id: \S+", e):
            continue
        stats["parsed"] += 1
        if re.search(r"status: deprecated", e):
            stats["deprecated"] += 1
            continue
        m_src = re.search(r"^\s*(?:zh|source|src|original|src_text)\s*:\s*(.+?)\s*$", e, re.M)
        if not m_src:
            stats["no_source_field"] += 1
        lines = forms_lines(e)
        cells = {}
        for lg in langs:
            exact = [ln for ln in lines if re.match(rf"^\s*{re.escape(lg)}\s*:", ln)]
            loose = [ln for ln in lines
                     if re.match(rf"^\s*{re.escape(lg.split('_')[0])}([_A-Za-z]*)\s*:", ln)
                     and ln not in exact]
            pick = exact or loose
            if len(pick) > 1:
                stats["ambiguous"] += 1
            cells[lg] = parse_form(pick[0].split(":", 1)[1]) if pick else ""
        if not any(cells.values()):
            stats["no_form"] += 1
            continue
        typ = re.search(r"type: (\w+)", e)
        rows.append({
            f"{src_label} source": unquote_name(m_src.group(1)) if m_src else "",
            **{lg: cells[lg] for lg in langs},
            "Category": TYPE_LABEL.get(typ.group(1) if typ else "", typ.group(1) if typ else ""),
            "Status": "fixed - please do not propose an alternative spelling",
        })
        stats["exported"] += 1
    rows.sort(key=lambda r: (r["Category"], list(r.values())[0]))
    return rows, stats


def norm_text(t):
    return re.sub(r"\s+", "", (t or "").replace('\\"', '"')).strip()


# 源脚本里这些开头不是台词，抽位置时要排除
NOT_SAY = re.compile(
    r"^(label|image|define|default|python|call|jump|screen|use|show|hide|scene|play|stop|queue"
    r"|window|menu|if|elif|else|while|for|return|init|transform|style|translate|add|at|with|pause|voice|nvl)\b")


def source_positions(src_path):
    """按真实出现顺序抽出源脚本里的台词字符串 -> [(归一化文本, 行号)]。

    tl 里的 `# path:NN` 注释是当年生成模板时写下的，源脚本一改就漂（实测 day02 有
    467/534 块不符），所以行序必须回到源脚本用原文文本对号，不能信那个行号。
    """
    out = []
    try:
        raw = src_path.read_text(encoding="utf-8-sig")
    except OSError:
        return out
    for i, ln in enumerate(raw.splitlines(), 1):
        s = ln.strip()
        if not s or s.startswith("#") or NOT_SAY.match(s):
            continue
        lits = re.findall(r'"((?:[^"\\]|\\.)*)"', s)
        if not lits:
            continue
        # 形如 `？` 名字槽的行：第一个字串是名字，台词是最后一个
        txt = norm_text(lits[-1])
        if txt:
            out.append((txt, i))
    # NVL 诗块等多行三引号串：tl 里是把多行拼成一块的，同样按整块对号
    for m in re.finditer(r'"""([\s\S]*?)"""', raw):
        t = norm_text(m.group(1))
        if len(t) >= 8:
            out.append((t, raw.count("\n", 0, m.start()) + 1))
    out.sort(key=lambda x: x[1])
    return out


def anchor_blocks(blocks_in_file_order, src_file_cache, project):
    """给每个 tl 块定真实位置；对不上的用上一个已定位置插位，返回 (位置表, 已定数, 未定名单)。"""
    pos = {}
    used = {}
    anchored = 0
    missed = []
    last = 0.0
    for n, b in enumerate(blocks_in_file_order):
        key = b["src_path"]
        if key not in src_file_cache:
            src_file_cache[key] = source_positions(project / key)
        table = src_file_cache[key]
        want = norm_text(b["source"])
        hit = None
        if want:
            k = used.get((key, want), 0)
            cands = [i for i, (t, _) in enumerate(table) if t == want]
            if cands:
                hit = table[cands[min(k, len(cands) - 1)]][1]
                used[(key, want)] = k + 1
            else:
                pre = [i for i, (t, _) in enumerate(table) if t and t.startswith(want[:18])]
                if pre:
                    hit = table[pre[0]][1]
        if hit is not None:
            pos[b["key"]] = float(hit)
            last = float(hit)
            anchored += 1
        else:
            last = last + 0.01 * (n + 1)  # 对不上的贴在上一块后面，不丢行
            pos[b["key"]] = last
            missed.append(b["key"])
    return pos, anchored, missed


def measured_punctuation(texts):
    cp = Counter()
    for t in texts:
        for t2 in t.splitlines():
            s = t2.strip()
            if not s or s.startswith("#"):
                continue
            for ch in s:
                if ord(ch) > 127:
                    cp[ch] += 1
    rows = []
    for code in sorted(CP_LABEL):
        rows.append((CP_LABEL[code], f"U+{code:04X}", cp.get(chr(code), 0)))
    cjk = sum(n for ch, n in cp.items() if CJK.match(ch))
    return rows, cjk


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--langs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--termdb")
    ap.add_argument("--docs")
    ap.add_argument("--scenes", help="可选 JSON：块前缀/label -> 英文场景说明")
    ap.add_argument("--corpus-glob", default="scripts/*.rpy")
    ap.add_argument("--lang-labels", nargs="*", default=[],
                    help="给人看的列名，形如 es_ES=Spanish fr_FR=French；缺省用目录名")
    ap.add_argument("--source-label", default="Chinese",
                    help="原文列的语言名（非中文源项目传 English 等）")
    ap.add_argument("--max-empty", type=int, default=-1,
                    help="每语「有原文却未译」允许的最大行数，超出记为警告；-1 = 不允许任何一行")
    ap.add_argument("--rev", default="", help="写进文档的版本号；留空则自动取 git HEAD")
    ap.add_argument("--display-lang", default="",
                    help="说话人列按哪个语言的写法取（含屏显名）；默认用 --langs 第一语")
    a = ap.parse_args()

    # 参数错属于致命错，必须与“有警告但产物可用”（退出 1）区分开
    bad = [x for x in a.lang_labels if "=" not in x]
    if bad:
        print(f"错误：--lang-labels 写法不对，需 语言目录=显示名，以下条目缺等号：{bad}", file=sys.stderr)
        return 2
    unknown = [x.split("=", 1)[0] for x in a.lang_labels if x.split("=", 1)[0] not in a.langs]
    if unknown:
        print(f"错误：--lang-labels 里的 {unknown} 不在 --langs {a.langs} 里", file=sys.stderr)
        return 2

    if a.display_lang and a.display_lang not in a.langs:
        print(f"错误：--display-lang {a.display_lang} 不在 --langs {a.langs} 里", file=sys.stderr)
        return 2
    project = pathlib.Path(a.project).resolve()
    out = pathlib.Path(a.out)
    try:
        out.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        print(f"错误：输出目录建不了：{e}", file=sys.stderr)
        return 2
    check = []
    warnings = []

    if not (project / "game" / "tl").exists():
        print(f"错误：{project} 下找不到 game/tl", file=sys.stderr)
        return 2

    # 各语正文语料：按目录名排序，保证多语言列序稳定
    langs = []
    for lg in a.langs:
        d = project / "game" / "tl" / lg
        if not d.exists():
            print(f"错误：没有翻译目录 {d}", file=sys.stderr)
            return 2
        files = sorted(d.glob(a.corpus_glob))
        if not files:
            # 平铺布局（tl/xx/foo.rpy）或多层子目录：自动回退再试一次，不让人手填 glob
            files = sorted(d.rglob("*.rpy"))
            if files:
                warnings.append(f"{lg} 在 {a.corpus_glob} 下没找到文件，已回退递归查找取到 {len(files)} 个；"
                                "请确认这些文件都是要送审的剧情文本")
        if not files:
            print(f"错误：{lg} 下找不到任何 .rpy", file=sys.stderr)
            return 2
        blocks = OrderedDict()
        for f in files:
            for b in read_tl(f, lg, source_for_tl(f, project)):
                blocks[b["key"]] = b  # 同 id 后写覆盖（多轮生成批）
        langs.append((lg, blocks, files))
        check.append(f"{lg}：文件 {len(files)} 个，块 {len(blocks)}")
    check.append("各语块序完全一致：" +
                 str(all([b["key"] for b in l[1].values()] == [b["key"] for b in langs[0][1].values()]
                         for l in langs)))

    # 垃圾行与多句合并块（块内多行字符串被并成一行）必须报出来，不能静默
    junk = [(lg, b["key"], j) for lg, blocks, _ in langs for b in blocks.values() for j in b["junk"]]
    if junk:
        warnings.append(f"有 {len(junk)} 行正文不是字符串、没被当译文收："
                        + str(junk[:5]))
    multi = sum(1 for _, blocks, _ in langs for b in blocks.values() if b["multi"])
    if multi:
        check.append(f"一个块内含多行字符串（已用 ⏎ 合并，审阅者无法逐条批注）的语言×块计数 = {multi}")

    who = load_speakers(project)
    if not who:
        warnings.append("没从 game/*.rpy 抽到任何 Character 定义，说话人列会不可靠（查 define 写法）")
    disp = load_display_forms(project, [l[0] for l in langs])
    scene_map = {}
    if a.scenes and pathlib.Path(a.scenes).exists():
        try:
            scene_map = __import__("json").loads(
                pathlib.Path(a.scenes).read_text(encoding="utf-8-sig"))
        except Exception as e:
            warnings.append(f"--scenes 解析失败（场景列会退回原始 label 名）：{e}")

    # 说话人：优先用译文行自带的第一参（临时名字槽的目标语写法就在那里），
    # 其次用 define 表反查原文名再查该语显示名；查不出的记入未映射名单报警
    unmapped = set()

    def speaker_label(b, first_lang, alt=None):
        # alt = 同一 Block ID 在「显示语言」里的块。屏显名要按该语言自己的写法取：
        # 正式名/便名这类机关拼写跟着各语译文走，绝不做跨语映射（拿显示表反查会串线）
        raw = (alt or {}).get("speaker") or b["speaker"]
        tr_raw = (alt or {}).get("tr_speaker") or b.get("tr_speaker", "")
        if not raw and not tr_raw:
            return ("(on-screen text: menu choice / popup)" if b["kind"] != "line"
                    else "(narration / unspoken text)")
        for token, translated in ((tr_raw, True), (raw, False)):
            if not token:
                continue
            if token[0] in (chr(39), chr(34)):  # 单/双引号包的是屏显名，不是变量
                name = unquote_name(token)
                if not name or all(c in "?\uff1f\u2026.*" for c in name):
                    return "(name hidden on purpose: a voice, not yet named)"
                return f"{name} (on-screen name, not a defined character)"
            zh = who.get(token, None)
            if zh and re.match(r"^\[.+\]$", zh):
                # 显示名本身是插值变量：玩家开局给主角起的名字
                return "(protagonist, named by the player)"
            if zh and all(c in "?\uff1f\u2026." for c in zh):
                # display name is literally a row of question marks: identity hidden on purpose
                return "(name hidden on purpose: a voice, not yet named)"
            if token in ("nvl", "nvlpov") or zh == "":
                return "(written lines, no name shown)"
            if zh:
                got = disp[first_lang].get(zh, "")
                if got:
                    return got
            if zh is None and translated:
                return f"{token} (temporary name-slot)"
            unmapped.add(token)
            return f"{token} (unmapped speaker variable)"
        return "(narration / unspoken text)"

    by_lang = {lg: blocks for lg, blocks, _ in langs}
    disp_lang = a.display_lang or langs[0][0]
    ref = langs[0][1]
    # 跳语言用同一个 Block ID 并排，但从不保证“同 id = 同原文”；
    # 不校就可能出现甲语的甲行配乙语的乙行，而且各列非空、自检全绿
    drift = []
    for key in ref:
        srcs = {lg: blocks.get(key, {}).get("source", "").strip() for lg, blocks, _ in langs[1:]}
        if any(v and v != ref[key]["source"].strip() for v in srcs.values()):
            drift.append(key)
    check.append(f"同一 Block ID 各语原文不一致 {len(drift)} 例：{drift[:5]}")
    if drift:
        warnings.append(f"{len(drift)} 个块的不同语言译文对应不同原文，这些行不能并排交付，"
                        f"需人工核对或改按原文分组：{drift[:10]}")
    only = {lg: [k for k in blocks if k not in ref] for lg, blocks, _ in langs[1:]}
    if any(only.values()):
        warnings.append(f"部分块只在某些语言里存在：{ {k: len(v) for k, v in only.items() if v} }，"
                        "这些行会在表里缺列")
    # 源文件的 label 范围表：给没块 id 的行（菜单选项等）定位场景
    label_idx = {}
    for path in {b["src_path"] for _, blocks, _ in langs for b in blocks.values()}:
        p = project / path
        if not p.exists():
            continue
        cur = None
        for i, ln in enumerate(p.read_text(encoding="utf-8-sig").splitlines(), 1):
            m = re.match(r"^\s*label (\S+?):", ln)
            if m:
                cur = m.group(1)
            label_idx[f"{path}:{i}"] = cur
    labels = dict(l.split("=", 1) for l in a.lang_labels)
    SRC_COL = f"{a.source_label} source"
    col = {lg: (labels[lg] + f" ({lg})") if lg in labels else f"{lg} translation" for lg, _, _ in langs}
    # tl 文件常混多轮生成批，且注释里的行号会随源脚本改动漂移（实测 day02 有 467/534 不符），
    # 所以行序一律回源脚本按原文文本对号；锚不上的贴在前一块后面，不丢行
    src_cache = {}
    pos, anchored, missed = anchor_blocks(list(ref.values()), src_cache, project)
    check.append(f"行序锚定：在源脚本里对到原文 {anchored}/{len(ref)}，未锚定 {len(missed)} 例：{missed[:5]}")
    if anchored < len(ref) * 0.9:
        warnings.append(f"只有 {anchored}/{len(ref)} 块能在源脚本里对到原文，行序可能不可信；"
                        "请查源脚本是否已大改、或 --corpus-glob 指错了文件")
    # tl 文件常混多轮生成批，文件顺序 != 阅读顺序；必须按章节+源行号排序
    keys = sorted(ref.keys(), key=lambda k: (ref[k]["src_file"], pos.get(k, 0.0), k))
    rows = []
    for i, key in enumerate(keys, 1):
        base = ref[key]
        prefix = re.sub(r"_[0-9a-f]{6,}$", "", base["block_id"]) if base["block_id"] else ""
        scene = scene_map.get(prefix)
        if not scene:
            real_line = int(pos.get(key, base["src_line"]))
            lbl = label_idx.get(f"{base['src_path']}:{real_line}") or ""
            scene = scene_map.get(lbl) or lbl or prefix or "(scene unresolved)"
        if scene == "(scene unresolved)":
            warnings.append(f"{key} 场景未解析，可补进 --scenes 映射表")
        row = {
            "#": i,
            "Chapter": base["src_file"],
            "Scene (what is happening)": scene,
            "Who speaks": speaker_label(base, disp_lang,
                                      by_lang.get(disp_lang, {}).get(base["key"])),
            "Type": base["kind"],
            SRC_COL: base["source"],
        }
        for lg, blocks, _ in langs:
            row[col[lg]] = blocks.get(key, {}).get("translation", "")
        row["Block ID (please quote this when reporting)"] = base["block_id"] or "(strings layer)"
        row["Source file:line"] = base["src_ref"]
        for lg, _, _ in langs:
            row[f"Your notes - {labels.get(lg, lg)}"] = ""
        rows.append(row)

    csv_name = "01_side_by_side_" + "_".join(l[0].split("_")[0] for l in langs) + ".csv"
    with open(out / csv_name, "w", newline="", encoding="utf-8-sig") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)

    BID_COL2 = "Block ID (please quote this when reporting)"
    # 自检
    n_line = sum(1 for r in rows if r["Type"] == "line")
    n_narr = sum(1 for r in rows if r["Who speaks"].startswith("(narration"))
    for lg, _, _ in langs:
        col_lg = col[lg]
        empty = [r["Block ID (please quote this when reporting)"] for r in rows if not r[col_lg].strip()]
        check.append(f"{lg} 空译文 {len(empty)}")
        blank = [r[BID_COL2] for r in rows
                   if not r[col_lg].strip() and not r[SRC_COL].strip()]
        untranslated = [r[BID_COL2] for r in rows
                        if not r[col_lg].strip() and r[SRC_COL].strip()]
        check.append(f"{lg} 空译文 {len(empty)} （其中有原文未译 {len(untranslated)}，原文本身也为空 {len(blank)}）")
        if a.max_empty >= 0 and len(untranslated) > a.max_empty:
            warnings.append(f"{lg} 有原文却未译 {len(untranslated)} 行，超过 --max-empty {a.max_empty}：{untranslated[:8]}")
        if empty:
            warnings.append(f"{lg} 有空译文：{empty[:8]}")
    nosrc = sum(1 for r in rows if not r[SRC_COL].strip())
    check.append(f"缺原文行 {nosrc}")
    unmapped_rows = [r for r in rows if "unmapped speaker variable" in r["Who speaks"]]
    check.append(f"说话人未映射成显示名 {len(unmapped_rows)} 例：" +
                 str(sorted(unmapped)[:10]))
    if unmapped:
        warnings.append(f"以下 Character 变量没反查到显示名，请补 define 抽取或术语表：{sorted(unmapped)}")
    dup = {k: v for k, v in Counter(r["Source file:line"] for r in rows).items() if v > 1}
    check.append(f"同一源行出现多次的条目 {len(dup)}（正常现象，报告请用 Block ID 不用行号）")
    if nosrc:
        warnings.append("存在缺原文的行，需人工确认解析是否漏项")

    # 术语表
    td = pathlib.Path(a.termdb) if a.termdb else None
    if td is None:
        for cand in ["AGENTS/docs/termdb.yaml", "docs/termdb.yaml", "termdb.yaml"]:
            if (project / cand).exists():
                td = project / cand
                break
    trows, tstats = term_rows(td, [l[0] for l in langs], a.source_label) if td else ([], {})
    term_name = "02_terminology_" + "_".join(l[0].split("_")[0] for l in langs) + ".csv"
    if trows:
        with open(out / term_name, "w", newline="", encoding="utf-8-sig") as fh:
            wr = csv.DictWriter(fh, fieldnames=list(trows[0].keys()))
            wr.writeheader()
            wr.writerows(trows)
    else:
        warnings.append(f"没有从术语库导出条目（找到的路径：{td}）；术语表未生成")
    if tstats:
        check.append("术语库对账：解析 {parsed} 条，废止 {deprecated} 条，无目标语词形而不导出 {no_form} 条，"
                     "导出 {exported} 条；源字段没抽到的 {no_source_field} 条，词形键歧义的 {ambiguous} 条".format(**tstats))
        if tstats.get("ambiguous") or tstats.get("no_source_field"):
            warnings.append("术语库有歧义键或抽不到原文的条目，导出表可能缺列，请核 tstats 对账行")

    # 实测排印表
    lines = ["# Measured typography - actual code points in the translated text", ""]
    values = {}
    for lg, blocks, files in langs:
        body = [b["translation"] for b in blocks.values()]
        table, cjk = measured_punctuation(body)
        lines.append(f"## {lg}  ({len(body)} blocks)")
        lines.append("")
        lines.append("| code point | code | occurrences |")
        lines.append("|---|---|---|")
        for name, code, n in table:
            lines.append(f"| {name} | {code} | {n} |")
        lines.append(f"| (any CJK character left in the translation) | — | {cjk} |")
        lines.append("")
        if cjk:
            warnings.append(f"{lg} 译文行内仍有 {cjk} 个中日韩字符，先核实是真残留还是 strings 层 old 行")
        values[f"CP_{lg}_count"] = str(sum(n for _, _, n in table))
    (out / "04_punctuation_measured.md").write_text("\n".join(lines), encoding="utf-8")

    tags = Counter()
    for _, blocks, _ in langs:
        for b in blocks.values():
            for t in re.findall(r"\{[^{}]*\}|\[[^\[\]]*\]", b["translation"]):
                tags[re.sub(r"\d[\d.]*", "N", t)] += 1
    tag_list = "; ".join(f"`{k}` ×{v}" for k, v in tags.most_common()) or "(none)"

    rev = a.rev
    if not rev:
        try:
            rev = subprocess.run(["git", "-C", str(project), "rev-parse", "--short", "HEAD"],
                                 capture_output=True, text=True, timeout=15).stdout.strip() or "unknown"
        except Exception:
            rev = "unknown"
    dirty = ""
    try:
        r = subprocess.run(["git", "-C", str(project), "status", "--porcelain"],
                           capture_output=True, text=True, timeout=20).stdout.splitlines()
        touched = [x for x in r if any(f"tl/{lg}/" in x for lg, _, _ in langs)]
        dirty = str(len(touched))
    except Exception:
        touched, dirty = [], "?"

    named = sorted({r["Who speaks"] for r in rows
                    if not r["Who speaks"].startswith("(")})
    ON = "(on-screen name, not a defined character)"
    n_named = len([s for s in named if not s.endswith(ON)])
    n_temp = len([s for s in named if s.endswith(ON)])
    values.update({
        "DATE": datetime.date.today().strftime("%d %B %Y"),
        "REV": rev,
        "NROWS": str(len(rows)),
        "NLINE": str(n_line),
        "NNARR": str(n_narr),
        "NTERMS": str(len(trows)),
        "NSPEAKERS": str(n_named),
        "NNAMED": str(n_named),
        "NTEMP": str(n_temp),
        "SPEAKER_LIST": ", ".join(named),
        "LANG_LIST": ", ".join(f"`{lg}`" for lg, _, _ in langs),
        "TAG_LIST": tag_list,
        "CSV_NAME": csv_name,
        "TERM_CSV_NAME": term_name,
    })

    # 文档模板代入
    filled = []
    if a.docs:
        for f in sorted(pathlib.Path(a.docs).glob("*.md")):
            txt = f.read_text(encoding="utf-8-sig")
            for k, v in values.items():
                txt = txt.replace("{" + k + "}", v)
            left = sorted(set(re.findall(r"\{([A-Z][A-Z0-9_]{2,})\}", txt)))
            if left:
                warnings.append(f"{f.name} 里有未代入的占位符：{left}")
            (out / f.name).write_text(txt, encoding="utf-8")
            filled.append(f.name)

    check.append("具名说话人 " + str(len(named)) + "：" + ", ".join(named))
    check.append("行内标记：" + tag_list)
    check.append(f"送审语言里未提交的 .rpy 改动数：{dirty}" +
                 ("（发料前先问用户要不要提交定版）" if dirty not in ("0", "?") else ""))
    if dirty not in ("0", "?"):
        warnings.append("送审语料含未提交改动，README 里的版本号只代表基线")
    if warnings:
        check.append("")
        check.append("!! 警告")
        check.extend("  - " + w for w in warnings)
    (out / "_selfcheck.txt").write_text("\n".join(check), encoding="utf-8")

    print("输出目录：", out)
    for c in check:
        print("  ", c)
    return 1 if warnings else 0


if __name__ == "__main__":
    sys.exit(main())
