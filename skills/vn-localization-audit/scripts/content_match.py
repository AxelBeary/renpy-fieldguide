# -*- coding: utf-8 -*-
r"""
content_match.py v2 — 按引文对位的内容级块对账（只读）

背景：0.2.4 合并后原文行号漂移，锚点注释（# game/...rpy:N）已不可靠，
      故不再按行号对账，改为：
  1. 解析原文所有 say 语句（含同一行多句），取 (说话人, 文本) 序列；
  2. 解析译文所有 translate 块，取块内引文注释（# 原文）或旧译行；
  3. 按"原文引文 == 块内注释引文"配对：
     - 原文语句找不到任何块承载        → [漏译]
     - 块内引文在原文中不存在            → [幽灵块]（原文已删改/孤儿）
     - 同一原文语句被多个块承载        → [重复]（双分支同句属正常，仅登记）
  4. 空块（无译文行）单独列出。
  5. **增写检测（2026-09-03 T4 拍板①）**：块内译文语句数 > 块内原文注释引文数
     → [增写]。这是"译者凭空增写整句台词"的**唯一防线**（`mech_scan` 不覆盖此档，
     它只扫 old/new 单行文本；`verify` 只查空/占位符/引号）。实战教训：韩语
     day03 孙思通块（用户已拍板 K24 补句）此前靠主代理临时脚本才发现，本工具
     现在把它固化成静态闸门。
  6. **豁免清单（--exempt JSON）**：台账登记的合法补句/拆句块（如 K24）
     命中清单则打印 `[豁免] <lang> <块id>（台账登记）`，不报 [增写]。
  7. **疑似注释行污染（2026-09-29 交叉辩论批固化）**：源注释行被批处理脚本改坏时，
     lint/verify/mech_scan 全不报，本工具旧版只给出 [幽灵块]+[漏译] 两条误导信号。
     现对未配对块引文与漏译原文做字符级近邻（相似度>=0.8）判定，命中归类为
     [疑似注释行污染] 并消除配对的假漏译，直接指出被改坏的行。注意：亲译本导演节拍
     （块级拆合挪）同样产 [幽灵块]，属基线正常量，逐条甄别前先对照项目台账。

用法：
  python content_match.py <语言代码> [game目录] [--exempt <json>]
  例：python content_match.py ko_KR <项目根>\game --exempt <项目根>\AGENTS\docs\block_exemptions.json
  （两个路径都是**参数传入**，本脚本内不硬编码任何项目绝对路径；章节文件自动发现，
   章节目录名不是 scripts 时用 --scripts-dir 指定）

豁免清单 JSON 格式（**用 JSON 不用 YAML，零依赖**——外部报告 C6 警告过
PyYAML 缺失会让闸门静默不可用）：
  {"ko_KR": ["day03_afternoon_xia_23c7de5c"], "th_TH": ["day01_xxx"]}

SCOPE 边界（M21 自述：管什么 / 不管什么）
  管：原文 say 语句序列 与 译文 translate 块内引文注释 的**内容级对位**——
      [漏译]/[幽灵块]/[块多于原文]/[空块]/[增写]，以及 --exempt 台账豁免命中。
      本批新增 M27：译文侧章节文件目录形态**自动探测**（不再硬编码 scripts/ 子目录），
      探测不到就 SKIP 并计数给原因（绝不静默漏）；M11：所有静默 continue 补计数。
  不管：不做码点/标点/术语扫描（归 mech_lang/mech_scan/font_coverage）；不判译文质量
      （归母语子代理）；不解析未闭合三引号（交 mech_scan/verify）；只读，绝不改文件。

M27 目录形态假设（本批修复的静默漏检）
  旧版把译文侧硬编码为 <root>/tl/<lang>/scripts/<day>.rpy：不带 scripts/ 子目录
  （扁平布局）的语言会**整块漏检**且无任何提示。现按 nested→flat→walk 三级探测，
  命中任一形态即对账；全落空则该章 [SKIP] 计数并打印原因，绝不当作空块静默放行。

INPUTS / OUTPUTS
  输入：<lang> <game 目录> [--scripts-dir 原文目录名] [--exempt 台账 JSON] [--selftest]
  输出：按章节的 [漏译]/[幽灵块]/[块多于原文]/[空块]/[增写]/[SKIP] 文本报告（stdout）

EXIT CODES
  0  正常完成（含 SKIP：SKIP 是信息级，不驱动非零退出）；--selftest 全过亦为 0
  1  --selftest 有断言失败（探测逻辑有盲区，SKIP/命中不可信）
  2  配置/目录错误（豁免清单缺失、原文目录不存在、无原文 .rpy、译文语言目录不存在）
"""
import argparse, io, json, re, sys, os, glob
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")


def resolve_tl_day_file(tl_lang_root, scripts_dir, day):
    """M27: locate a translation-side chapter file WITHOUT assuming a fixed
    `scripts/` subdir. Returns (path, shape) or (None, reason).

    Probe order (first hit wins):
      1. <tl_lang_root>/<scripts_dir>/<day>.rpy   nested (this project's shape)
      2. <tl_lang_root>/<day>.rpy                 flat layout
      3. recursive walk under <tl_lang_root>       any other nesting
    If none found -> (None, reason) so the caller SKIPs+COUNTs instead of
    silently treating the whole chapter as empty (the M27 defect).
    """
    fname = day + ".rpy"
    cand = os.path.join(tl_lang_root, scripts_dir, fname)
    if os.path.isfile(cand):
        return cand, "nested:" + scripts_dir
    cand2 = os.path.join(tl_lang_root, fname)
    if os.path.isfile(cand2):
        return cand2, "flat"
    if os.path.isdir(tl_lang_root):
        for dp, _dn, fns in os.walk(tl_lang_root):
            if fname in fns:
                return os.path.join(dp, fname), "walk:" + os.path.relpath(dp, tl_lang_root)
    return None, "no %s under %s" % (fname, tl_lang_root)


def _selftest():
    """M27 bad-sample proof: the resolver finds nested AND flat shapes, and
    reports a missing chapter as (None, reason) -> SKIP, never silent-empty."""
    import tempfile, shutil
    tmp = tempfile.mkdtemp(prefix="content_match_selftest_")
    bad = 0
    try:
        nested = os.path.join(tmp, "nested", "ko_KR", "scripts")
        os.makedirs(nested)
        with io.open(os.path.join(nested, "day01.rpy"), "w", encoding="utf-8") as f:
            f.write(u"translate ko_KR x:\n")
        p1, s1 = resolve_tl_day_file(os.path.join(tmp, "nested", "ko_KR"), "scripts", "day01")
        flat = os.path.join(tmp, "flat", "th_TH")
        os.makedirs(flat)
        with io.open(os.path.join(flat, "day01.rpy"), "w", encoding="utf-8") as f:
            f.write(u"translate th_TH x:\n")
        p2, s2 = resolve_tl_day_file(flat, "scripts", "day01")
        p3, r3 = resolve_tl_day_file(os.path.join(tmp, "gone", "xx_XX"), "scripts", "day01")
        checks = [
            (u"nested scripts/ \u5f62\u6001\u5fc5\u987b\u63a2\u5230", p1 is not None and s1.startswith("nested")),
            (u"flat \u6241\u5e73\u5f62\u6001\u5fc5\u987b\u63a2\u5230\uff08\u65e7\u786c\u7f16\u7801\u4f1a\u9759\u9ed8\u6f0f\u68c0\uff09",
             p2 is not None and s2 == "flat"),
            (u"\u7f3a\u5931\u7ae0\u8282\u5fc5\u987b\u8fd4\u56de (None, reason) \u2192 SKIP\uff0c\u7edd\u4e0d\u9759\u9ed8",
             p3 is None and r3.startswith("no ")),
        ]
        print(u"=== content_match.py selftest\uff08M27 \u76ee\u5f55\u5f62\u6001\u63a2\u6d4b\u574f\u6837\u672c\uff09===")
        for label, ok in checks:
            print(u"  [%s] %s" % (u"PASS" if ok else u"FAIL", label))
            if not ok:
                bad += 1
        print(u"  shapes: nested=%s flat=%s missing=%s" % (s1, s2, r3))
        print(u"selftest: %s" % (u"ALL PASS -- \u63a2\u6d4b\u903b\u8f91\u53ef\u4fe1" if bad == 0
                                   else u"%d FAILED -- \u63a2\u6d4b\u6709\u76f2\u533a" % bad))
        return 0 if bad == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


ap = argparse.ArgumentParser(description="按引文对位的内容级块对账（只读）")
ap.add_argument("lang", nargs="?", help="语言代码（如 ko_KR）；--selftest 时可省")
ap.add_argument("root", nargs="?", default=os.path.join(os.getcwd(), "game"),
                help="game 目录（缺省为当前工作目录下的 game/）")
ap.add_argument("--exempt", help="豁免清单 JSON 路径（{lang: [block_id, ...]}）")
ap.add_argument("--scripts-dir", default="scripts",
                help="原文章节目录名（缺省 scripts）；章节文件自动全量发现，不再硬编码 day01/02/03")
ap.add_argument("--selftest", action="store_true",
                help="用内置坏样本自证 M27 目录形态探测（nested/flat/missing）能区分")
args = ap.parse_args()

if args.selftest:
    sys.exit(_selftest())

if not args.lang:
    ap.error("需要 <lang>（或改用 --selftest）")

LANG = args.lang
ROOT = args.root

# 读豁免清单（JSON 零依赖，不用 YAML）
EXEMPT = set()
if args.exempt:
    if not os.path.isfile(args.exempt):
        print("[!] 豁免清单不存在: %s" % args.exempt)
        sys.exit(2)
    try:
        with io.open(args.exempt, encoding="utf-8") as fh:
            data = json.load(fh)
    except (ValueError, OSError) as e:
        print("[!] 豁免清单读取失败: %s（%s）" % (args.exempt, e))
        sys.exit(2)
    EXEMPT = set(data.get(LANG, []))
    if EXEMPT:
        print("[i] 豁免清单：%s（%s %d 块）" % (args.exempt, LANG, len(EXEMPT)))

SAY_RE = re.compile(r'^\s*(?:([A-Za-z_]\w*)\s+)?"(.*)"\s*(?:#.*)?$')
TRIPLE_OPEN_RE = re.compile(r'^\s*(?:([A-Za-z_]\w*)\s+)?"""(.*)$')
NON_SAY = re.compile(r'^\s*(label|menu|jump|call|scene|show|hide|with|play|stop|queue|pause|window|if|elif|else|while|\$|python|nvl\s|return|pass|voice|define|image|transform|add|old|new)\b')

def src_stmts(path):
    """原文 (行号, 说话人, 文本) 列表。

    **支持三引号跨行 say 语句**（2026-09-03 修）：Ren'Py 生成翻译模板时会把跨行串
    压成单行、各段以**单个空格**连接写进 `#` 注释，所以本函数按同口径拼接。
    不修后果（实证）：day03 诗句块原文用三引号跨 9 行写（poetry 后接三引号），单行正则提不到
    → 原文侧缺这句 → **七语译文块全被误判为 [幽灵块]**（每语 1 个、共 7 个假阳性），
    会淹没真的孤儿块。当时误定性为“0.2.4 标签改名产生的孤儿块”，实为本工具盲区。
    """
    out = []
    lines = io.open(path, encoding="utf-8-sig").read().splitlines()
    i, n = 0, len(lines)
    while i < n:
        ln = lines[i]
        s = ln.strip()
        if not s or s.startswith("#") or NON_SAY.match(ln):
            i += 1
            continue
        mt = TRIPLE_OPEN_RE.match(ln)
        if mt:
            spk, rest = mt.group(1) or "", mt.group(2)
            if '"""' in rest:                       # 同一行闭合
                out.append((i + 1, spk, rest.split('"""', 1)[0]))
                i += 1
                continue
            buf, j, closed = [rest], i + 1, False
            while j < n:
                seg = lines[j]
                if '"""' in seg:
                    buf.append(seg.split('"""', 1)[0])
                    closed = True
                    break
                buf.append(seg)
                j += 1
            if closed:
                out.append((i + 1, spk,
                            " ".join(x.strip() for x in buf if x.strip())))
                i = j + 1
            else:
                i += 1            # 未闭合：属解析异常，交 mech_scan/verify 管，此处不猜
            continue
        m = SAY_RE.match(ln)
        if m:
            out.append((i + 1, m.group(1) or "", m.group(2)))
        i += 1
    return out

BLK_RE = re.compile(r'^translate\s+%s\s+(\S+):' % re.escape(LANG))
COMMENT_SRC_RE = re.compile(r'^#\s*(?:([A-Za-z_]\w*)\s+)?"(.*)"\s*$')

def tl_blocks(path):
    """译文块列表：(块ID, 文件内起始行, 块内注释引文[(说话人,文本)], 译文行数)。"""
    lines = io.open(path, encoding="utf-8-sig").read().splitlines()
    blocks, cur = [], None
    def flush():
        if cur and cur["id"] != "strings":
            blocks.append(cur)
    for idx, ln in enumerate(lines):
        m = BLK_RE.match(ln)
        if m:
            flush()
            cur = {"id": m.group(1), "line": idx + 1, "quotes": [], "stmts": 0}
            continue
        if cur is None:
            continue
        s = ln.strip()
        if not s:
            continue
        if s.startswith("#"):
            mc = COMMENT_SRC_RE.match(s)
            if mc:
                cur["quotes"].append((mc.group(1) or "", mc.group(2)))
            continue
        if SAY_RE.match(ln) or TRIPLE_OPEN_RE.match(ln):
            # 三引号译文也算 1 个语句（开头行计入，中间行与闭合行不匹配两个正则故不重计）；
            # 不计的话三引号块的 stmts 恒为 0，[增写] 检测对它就失效（en/ru 诗句块即此形）。
            cur["stmts"] += 1
    flush()
    return blocks

def _unescape(s):
    """decode_say_string 形转义（\\n/\\"/\\\\/\\ ）还原，供近邻比对；仅用于污染档，不改既有配对口径。"""
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            nx = s[i + 1]
            if nx == "n":
                out.append("\n"); i += 2; continue
            if nx in ("\"", "\\"):
                out.append(nx); i += 2; continue
            if nx == " ":
                out.append(" "); i += 2; continue
        out.append(c); i += 1
    return "".join(out)


def contamination(unpaired, miss_list):
    """[疑似注释行污染]：未配对块引文与漏译原文做近邻比对（码点严格，无 NFC/NFKC 归一，
    守 SKILL 纪律"校验/比对路径禁归一"），相似度>=0.8 判定并消除成对假漏译。"""
    import difflib
    hits, used = [], set()
    for sp, tx, bid, fn, ln in unpaired:
        a = _unescape(tx)
        best, bi = 0.0, -1
        for i, (mln, msp, mtx) in enumerate(miss_list):
            if i in used or abs(len(mtx) - len(tx)) > 8:
                continue
            r = difflib.SequenceMatcher(None, a, _unescape(mtx)).ratio()
            if r > best:
                best, bi = r, i
        if bi >= 0 and best >= 0.8:
            used.add(bi)
            hits.append((bid, fn, ln, sp, tx, miss_list[bi], best))
    return hits, used


results = {}
exempted_all = []  # T4：跨章节的豁免命中汇总
SKIP = Counter()   # M11/M27：任何静默跳过都计数，绝不静默漏
skip_reasons = []  # [(day, reason)]
shapes_seen = Counter()

# 章节文件自动发现（2026-09-03 修）：原本硬编码 ("day01","day02","day03")，
# 导致别的项目（章节名不同，如 chapter0/0A/1A）**直接跑不了**——这是跨项目复用的硬障碍。
# 现改为扫 ROOT/scripts/*.rpy 全量，排序后逐文件对账；可用 --scripts-dir 改目录名。
SCRIPTS_DIR = getattr(args, "scripts_dir", None) or "scripts"
_sdir = os.path.join(ROOT, SCRIPTS_DIR)
if not os.path.isdir(_sdir):
    print("[!] 原文目录不存在：%s（用 --scripts-dir 指定）" % _sdir)
    sys.exit(2)
DAYS = sorted(os.path.splitext(f)[0] for f in os.listdir(_sdir) if f.endswith(".rpy"))
if not DAYS:
    print("[!] %s 下没有 .rpy 原文文件" % _sdir)
    sys.exit(2)
print("[i] 原文章节自动发现（%s/）：%d 个 → %s"
      % (SCRIPTS_DIR, len(DAYS), ", ".join(DAYS[:8]) + (" …" if len(DAYS) > 8 else "")))

# M27: 译文侧语言目录也必须存在，否则整体 SKIP（旧版会静默空块）
tl_lang_root = os.path.join(ROOT, "tl", LANG)
if not os.path.isdir(tl_lang_root):
    print("[!] 译文语言目录不存在：%s" % tl_lang_root)
    sys.exit(2)

for day in DAYS:
    src = src_stmts(os.path.join(_sdir, day + ".rpy"))
    src_counter = Counter((sp, tx) for _, sp, tx in src)
    # M27: 自动探测译文侧章节文件目录形态（nested→flat→walk），探测不到就 SKIP+计数
    tlpath, shape = resolve_tl_day_file(tl_lang_root, SCRIPTS_DIR, day)
    if tlpath is None:
        SKIP["tl_file_not_found"] += 1
        skip_reasons.append((day, shape))
        results[day] = None
        continue
    shapes_seen[shape.split(":")[0]] += 1
    blocks = [(b, os.path.basename(tlpath)) for b in tl_blocks(tlpath)]
    blk_counter = Counter()
    empty, ghost, overwrite = [], [], []
    for b, fn in blocks:
        if not b["quotes"]:
            if b["stmts"] == 0:
                empty.append((b["id"], fn, b["line"]))
            else:
                # M11: 块内有译文语句却无原文引文注释——旧版静默 continue，现计数
                SKIP["block_no_source_quote"] += 1
            continue
        for sp, tx in b["quotes"]:
            blk_counter[(sp, tx)] += 1
            if (sp, tx) not in src_counter:
                ghost.append((b["id"], fn, b["line"], sp, tx))
        # T4 新增：增写检测（块内译文语句数 > 块内原文注释引文数）
        if b["stmts"] > len(b["quotes"]):
            if b["id"] in EXEMPT:
                exempted_all.append((b["id"], fn, b["line"], len(b["quotes"]), b["stmts"]))
            else:
                overwrite.append((b["id"], fn, b["line"], len(b["quotes"]), b["stmts"]))
    missing = sorted([(ln, sp, tx) for ln, sp, tx in src
                      if (sp, tx) not in blk_counter], key=lambda x: x[0])
    unpaired = [(sp, tx, b["id"], fn, b["line"]) for b, fn in blocks
                for sp, tx in b["quotes"] if (sp, tx) not in src_counter]
    contam, used_idx = contamination(unpaired, missing)
    missing = [m for i, m in enumerate(missing) if i not in used_idx]
    ghost = [g for g in ghost if not any(g[0] == h[0] and g[2] == h[2] and g[4] == h[4] for h in contam)]
    dup = {k: (src_counter[k], blk_counter[k]) for k in src_counter
           if blk_counter[k] > src_counter[k]}
    results[day] = (len(src), sum(blk_counter.values()), missing, ghost, dup, empty, overwrite)

if shapes_seen:
    print("[i] 译文目录形态探测（M27）：%s"
          % "、".join("%s×%d" % (k, v) for k, v in sorted(shapes_seen.items())))

for day in DAYS:
    if results[day] is None:
        # M27: 未探到译文章节文件——SKIP 可见，绝不当作空章静默放行
        reason = next((r for d, r in skip_reasons if d == day), "unknown")
        print("== %s == [SKIP] 未探到译文章节文件（原因：%s）" % (day, reason))
        continue
    n_src, n_blk, missing, ghost, dup, empty, overwrite = results[day]
    print("== %s == 原文语句 %d | 译文块引文 %d" % (day, n_src, n_blk))
    print("   [漏译] %d 条: %s" % (len(missing),
          ["L%d %s%s" % (ln, sp + " " if sp else "", tx[:24]) for ln, sp, tx in missing] or "无"))
    print("   [幽灵块] %d 个: %s" % (len(ghost),
          ["%s(%s:L%d) %s%s" % (bid, fn, ln, sp + " " if sp else "", tx[:24]) for bid, fn, ln, sp, tx in ghost] or "无"))
    print("   [块多于原文] %d 组: %s" % (len(dup),
          {("%s %s" % (sp, tx[:18])): "%d原文/%d块" % (a, b) for (sp, tx), (a, b) in dup.items()} or "无"))
    print("   [空块] %d 个: %s" % (len(empty), empty or "无"))
    print("   [增写] %d 个: %s" % (len(overwrite),
          ["%s(%s:L%d) 原文%d句/译文%d句" % (bid, fn, ln, q, s) for bid, fn, ln, q, s in overwrite] or "无"))
    print("   [疑似注释行污染] %d 条: %s" % (len(contam),
          ["%s(%s:L%d)" % (bid, fn, ln) for bid, fn, ln, sp, tx, m, r in contam] or "无"))
    for bid, fn, ln, sp, tx, (mln, msp, mtx), r in contam:
        print("      %s(%s:L%d) 注释≈原文L%d 相似度%.2f ｜ 注释:%s ｜ 原文:%s"
              % (bid, fn, ln, mln, r, (sp + " " if sp else "") + tx[:30],
                 (msp + " " if msp else "") + mtx[:30]))

# T4 新增：豁免清单命中打印（跨 day 汇总，让"被豁免"这件事可见、可审）
if exempted_all:
    print("")
    print("== 台账豁免（--exempt）==")
    for bid, fn, ln, q, s in exempted_all:
        print("   [豁免] %s %s（台账登记）" % (LANG, bid))

# M11/M27：跳过计数汇总（供 audit_all 解析；SKIP 是信息级，不驱动非零退出）
if SKIP or skip_reasons:
    print("")
    print("== 跳过计数（M11/M27，永不静默）==")
    for k, v in sorted(SKIP.items()):
        print("   [SKIP] %s = %d" % (k, v))
    for day, reason in skip_reasons:
        print("   [SKIP-detail] %s: %s" % (day, reason))
print("skip_events=%d" % sum(SKIP.values()))
sys.exit(0)
