# -*- coding: utf-8 -*-
"""
mech_scan.py — 本地化审计机械预扫（确定性、语言无关）

SCOPE（本脚本管什么）
  只扫 Ren'Py 译文里的 **strings 块 old/new 行（S3/S4）** 与 **对话块译文行**，
  做确定性、语言无关的机械检查，只报不改：
    A 未翻译   : ①new 为空 ②strings 的 new 与 old 逐字节完全相同 ③对话译文行与源注释
                 行逐字节完全相同（2026-10-02 回馈 P0-1 补：`translate <lang>` 默认把
                 每个槽位**预填成源文副本**，"非空"绝不等于"已译"；旧判据"相同且含
                 汉字"既漏掉泰/韩/俄等非拉丁源语，也整条漏掉对话通道）
                 同文能否定性看 same_text_signal：非拉丁文种⇒判未译；拉丁同文／纯
                 演出标记／纯标点数字⇒无法区分故意保留与漏翻，落豁免不硬判
    B 中文残留 : new 行内出现汉字或中文标点（注释原文行天然不参与）
    C 括号配对 : 排除 [[ / {{ 转义后，[ ] 或 { } 数量不配对
    D 解析异常 : old/new 行无法完整解析为引号字符串（引号/转义可疑）
    E 读取失败 : 文件打不开
    F 重复old  : 同一语言内 old 行跨文件重复登记（M4b，预防性——同语内重复登记
                 会让 Ren'Py 引擎抛 already exists、启动即崩；重跑 translate 会撞
                 大量 Exception）。跨文件聚合，只报不改。
    G 插值保真 : old/new 对与对话块的 **插值 token 多重集不相等**（M19，自研）。
                 判据是多重集相等（允许译文调整插值顺序），**绝不把「译文以插值
                 占位开头」当异常**——那是假阳性发生器（我方 game/tl 有大量合法
                 形态正是如此，逐行核证过全是合法插值）。

DOES NOT MANAGE（不管什么 / 已知局限）
  * 不做语言级判断（术语、翻译腔、母语读感）——那是 mech_lang.py 与母语子代理的活。
  * 对话译文行的汉字/全角标点残留不在本脚本覆盖面（S1/S2 归 mech_lang.py）；
    对话行本脚本只做「预填未译」与「插值保真」两项确定性检查。
  * **与 renpy-vn-translation/scripts/verify.py 同源但不等价**（2026-10-02 Round C 逐条实跑对拍）：
      ① 对话行的 `{…}` 花括号占位符**归 verify**（本脚本 G 档只核 `[...]` 方括号插值，
         C 档的括号配对只跑 strings 的 new 行）——对话行漏了 `{a}` 本脚本不报，别指望它。
      ② 完成度分态（已译/未译/空/豁免/判不了/未解析块头）只在 verify 出数，本脚本只报命中处数，
         两者的数**不可相加也不可互换**。
      ③ 同文（逐字节==原文）判定：verify 另比「折叠空白＋NFC 归一」，本脚本只比逐字节——
         预填被塞了个空格的，verify 判未译而本脚本不判（NFD 谚文同理）。
      ④ 块头形态：本脚本一直宽松（允许缩进、块名不限字符类），verify/extract 在 Round C 才放宽，
         并加了 `unparsed_block_lines` 登记；两把闸门现在对同一份异形 tl 结论一致。
    一句话：**任一把闸门报绿都不等于完成**，交差前两把都要跑，并把 verify 的 unverified/
    unparsed/coverage_gap 一并读。
  * 对话块内源注释与译文行按**队列 1:1 配对**（一个 translate 块可含多条语句）；
    行数不等时只比已配上的部分，多出的源注释/译文行**不报**——整块未译扫描请看 verify.py。
    （旧写法用单个变量装源文，遇多语句块会错配并把后续译文行整条跳掉＝假绿。）
  * 只读，绝不修改任何文件；F/G 只报不改。

INPUTS / OUTPUTS
  输入：tl 目录（递归扫 *.rpy）；可选 --langs 过滤、--exempt-cjk 按目录名豁免 B、
        --exempt-string 精确豁免整句。
  输出：紧凑文本报告（每处发现 `L<行号> [<类别>-<类别名>] <描述>`，末行总计），
        可选 --out 落文件。

EXIT CODES
  0  正常完成（有无发现都返回 0；发现数以报告文本呈现，由上层 audit_all 判级）
  2  tl 目录不存在（用法/配置错误）

用法:
  python scripts/mech_scan.py <tl目录> [--langs th_TH,pt_BR] [--out 报告文件]
                        [--exempt-cjk ja_JP] [--exempt-string 简体中文]
  python scripts/mech_scan.py --selftest      # 用内置坏样本自证 A-G「能命中」

说明:
  - 只读，不改任何文件；支持单引号与三引号（多行）字符串
  - B 项对合法用汉字的目标语言（如日语）用 --exempt-cjk 按目录名豁免
  - 故意保留的界面词（如语言菜单的"简体中文"）用 --exempt-string 精确豁免
  - new 与 old 相同但只含拉丁字母/标点/符号（如 SAVE、曲名）不报——同文无法定性，
    交母语审；非拉丁文种（汉字/假名/谚文/西里尔/泰文/阿拉伯…）同文一律判未译
  - 「预填未译」与 verify.py 的 judge_pair **同源但覆盖面不等价**（2026-10-02 反方格2
    实证）：三引号折叠空白、尾随注释、悬空括号三处两把闸门结论相反。豁免分档口径
    （非拉丁⇒未译；拉丁同文/纯标记/无字母⇒不判）两边一致；**配对方式**不同（本脚本按
    队列 1:1，verify 按语句 1:1 并单列 unverified）。⇒ 收口必须两把都跑，不得以一把
    绿灯代另一把；改任一边的判据必须同步检查另一边并补能真报错的样本（清单见 `tests/cases.py`，条数由跑批打印）
"""
import argparse
import collections
import io
import os
import re
import unicodedata
import sys

CJK_RE = re.compile(u"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
# 西里尔测试样本一律码点构造（组合文字硬纪律：不写形近字面量、期望值不取自记忆）：
# U+0442 т / U+0435 е / U+0441 с / U+0442 т
_CYR = u"".join(chr(c) for c in (0x0442, 0x0435, 0x0441, 0x0442))
CN_PUNCT_RE = re.compile(u"[\u3000-\u303f\uff01-\uff60]")
QUOTED_RE = re.compile(r'^\s*(old|new)\s+"((?:\\.|[^"\\])*)"\s*(?:#.*)?$')
TRIPLE_RE = re.compile(r'^\s*(old|new)\s+"""(.*)$', re.S)
BLOCK_RE = re.compile(r'^\s*translate\s+\S+\s+\S+')
STRINGS_RE = re.compile(r'^\s*translate\s+\S+\s+strings\s*:')
# M19: dialogue source (the `# speaker "source"` comment) + say line, for
# interpolation-multiset fidelity on dialogue blocks (strings old/new handled
# via last_old below).
# 头记号：字面量之前允许**任意多个**记号（角色＋图像属性 `w calm`、`e happy` 是 shipped
# 语料的主流台词形态）。2026-10-02 交叉辩论 Round C：反方格1 在 verify.py 揭出的 D-A
# 同样存在于本脚本——旧写法只认**一个**标识符说话人，`# w calm "…"` 既不入队也配不上，
# A 档对这类块整条不检＝假绿。现与 renpy-vn-translation/scripts/verify.py 的 stmt_head 同口径。
_SPK = r'(?:"[^"]*"|[A-Za-z_][\w\.]*(?:\s*=\s*)?)'
COMMENT_SRC_RE = re.compile(
    r'^#\s*((?:' + _SPK + r')(?:\s+(?:' + _SPK + r'))*)?\s*"(.*)"\s*$')
SAY_RE = re.compile(
    r'^(\s*)((?:' + _SPK + r')(?:\s+(?:' + _SPK + r'))*)?\s*'
    r'"((?:\\.|[^"\\])*)"')
INTERP_RE = re.compile(r'\[([^\[\]]*)\]')
BRACE_SUB_RE = re.compile(r'\{[^{}]*\}')
SQUARE_SUB_RE = re.compile(r'\[[^\[\]]*\]')


def interp_multiset(text):
    """M19: interpolation tokens as a multiset (Counter), after dropping [[
    escapes. Multiset equality allows a translation to REORDER interpolations;
    it never cares whether a line STARTS with an interpolation (that legal form
    must not be flagged)."""
    return collections.Counter(INTERP_RE.findall(text.replace("[[", "")))


def same_text_signal(text):
    """译文与原文逐字节相同时，这条"相同"能说明什么？（口径与 verify.py 同源）
    none  剥掉 {…}/[…] 后没内容，或整条不含字母 ⇒ 同文是必然（纯标记/纯标点）
    latin 有字母但全是拉丁文种（码点 < U+0370）⇒ 无法区分故意保留与漏翻
    nonlatin 含希腊及以东文种的字母（西里尔/泰/谚/假名/汉字…）⇒ 同文即未译
    """
    letters = [c for c in text if unicodedata.category(c).startswith("L")]
    body = SQUARE_SUB_RE.sub('', BRACE_SUB_RE.sub('', text))
    if not body.strip() or not letters:
        return "none"
    if all(ord(c) < 0x370 for c in letters):
        return "latin"
    return "nonlatin"


def check_balance(text):
    """排除 [[ / {{ 转义后检查括号配对，返回问题列表。"""
    problems = []
    t = text.replace("[[", "").replace("{{", "")
    if t.count("[") != t.count("]"):
        problems.append("[ ] 不配对（%d/%d）" % (t.count("["), t.count("]")))
    if t.count("{") != t.count("}"):
        problems.append("{ } 不配对（%d/%d）" % (t.count("{"), t.count("}")))
    return problems


def check_new(idx, kind_line, text, last_old, exempt_cjk, exempt_strings, issues):
    """对一段 new 文本跑 A/B/C 三档检查（D/E/F/G 在别处）。"""
    if text in exempt_strings:
        return
    if text == "":
        issues.append((idx, "A", "new 为空（old: %s）" % (last_old or "?")[:60]))
    elif last_old is not None and text == last_old and same_text_signal(text) == "nonlatin":
        issues.append((idx, "A", "new 与 old 完全相同（非拉丁文种＝预填未译）: %s" % text[:60]))
    if not exempt_cjk:
        if CJK_RE.search(text) or CN_PUNCT_RE.search(text):
            issues.append((idx, "B", "中文残留: %s" % text.replace("\n", "\\n")[:80]))
    for p in check_balance(text):
        issues.append((idx, "C", "%s: %s" % (p, text[:60])))


def check_prefill(idx, src_text, new_text, exempt_strings, issues):
    """对话通道预填未译（2026-10-02 回馈 P0-1）：译文与源注释的字符串字面量逐字节
    相同 ⇒ 该槽从未填过（引擎生成骨架时把源文原样抄进 new 行）。旧版对对话行只做
    插值检查，整条通道在"未译"判据外。"""
    if new_text in exempt_strings or new_text != src_text:
        return
    if same_text_signal(new_text) == "nonlatin":
        issues.append((idx, "A",
                       u"对话 new 与原文完全相同（非拉丁文种＝预填未译）: %s" % new_text[:60]))


def check_interp(idx, src_text, new_text, issues):
    """M19 (G): report iff the interpolation multisets differ. Reordering is
    allowed (multiset, not sequence). Starting with an interpolation is NOT an
    anomaly. Only a genuine token added/dropped/changed is reported."""
    if src_text is None:
        return
    ms_src, ms_new = interp_multiset(src_text), interp_multiset(new_text)
    if ms_src != ms_new:
        issues.append((idx, "G", "插值失真 源%s / 译%s"
                       % (sorted(ms_src.elements()), sorted(ms_new.elements()))))


def scan_file(path, exempt_cjk, exempt_strings):
    """扫单个 .rpy。返回 (issues, old_occurrences)：
      issues          每条为 (行号, 类别, 描述)，类别 ∈ A..G
      old_occurrences 每条为 (行号, old_text)，供 M4b 跨文件聚合重复 old
    """
    issues = []
    old_occ = []
    try:
        with io.open(path, "r", encoding="utf-8-sig") as f:
            lines = f.readlines()
    except Exception as e:
        return [(0, "E", "文件读取失败: %s" % e)], old_occ

    last_old = None
    in_strings = False
    pending_srcs = []            # M19 + 预填未译：块内源注释**队列**（多语句块必须逐条配对）
    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]
        i += 1
        # strings 块头（BLOCK_RE 也会匹配它，故先判 STRINGS_RE）
        if STRINGS_RE.match(raw):
            in_strings = True
            last_old = None
            pending_srcs = []
            continue
        if BLOCK_RE.match(raw):
            in_strings = False
            last_old = None
            pending_srcs = []
            continue
        stripped = raw.strip()
        if not stripped:
            continue
        # 注释原文行：对话块的源文（预填比对与 M19 插值配对用）；对 B-E 天然无副作用
        # 不入队的注释（如译者在块内自加的说明行）不占槽位，避免错配
        if stripped.startswith("#"):
            if not in_strings:
                mc = COMMENT_SRC_RE.match(stripped)
                if mc:
                    pending_srcs.append(mc.group(2))
            continue
        # 三引号（可多行）字符串
        m3 = TRIPLE_RE.match(raw)
        if m3:
            kind = m3.group(1)
            buf = [m3.group(2)]
            start = i
            closed = '"""' in m3.group(2)
            while not closed and i < n:
                seg = lines[i]
                i += 1
                if '"""' in seg:
                    buf.append(seg.split('"""', 1)[0])
                    closed = True
                else:
                    buf.append(seg.rstrip("\n"))
            if not closed:
                issues.append((start, "D", "三引号字符串未闭合"))
                continue
            text = "\n".join(buf)
            if kind == "old":
                last_old = text
                old_occ.append((start, text))
            else:
                check_new(start, raw, text, last_old, exempt_cjk, exempt_strings, issues)
                check_interp(start, last_old, text, issues)   # M19 strings
                last_old = None
            continue
        # 普通 old/new 行
        if (stripped.startswith("old ") or stripped.startswith("new ")
                or stripped in ("old", "new")):
            m = QUOTED_RE.match(raw.rstrip("\n"))
            if not m:
                issues.append((i, "D", "无法解析为完整引号串: %s" % stripped[:80]))
                continue
            kind, text = m.group(1), m.group(2)
            if kind == "old":
                last_old = text
                old_occ.append((i, text))
            else:
                check_new(i, raw, text, last_old, exempt_cjk, exempt_strings, issues)
                check_interp(i, last_old, text, issues)       # M19 strings
                last_old = None
            continue
        # 对话译文行（仅在非 strings 块、且队列里有源文时做预填未译与插值保真）
        if not in_strings and pending_srcs:
            sm = SAY_RE.match(raw.rstrip("\r\n"))
            if sm and sm.group(3) is not None:
                src_text = pending_srcs.pop(0)          # 按语句逐条配对，不拿最后一句比全部
                check_prefill(i, src_text, sm.group(3), exempt_strings, issues)
                check_interp(i, src_text, sm.group(3), issues)   # M19 dialogue
    return issues, old_occ


# ---------------------------------------------------------------- 自检（M21/M4b/M19）
SELFTEST_FILES = {
    # F: same-language duplicate old across two files
    "dup_a": (
        u'translate xx_XX strings:\n'
        u'    old "Start"\n'
        u'    new "เริ่ม"\n'),
    "dup_b": (
        u'translate xx_XX strings:\n'
        u'    old "Start"\n'
        u'    new "เริ่ม"\n'),
    # G: strings new drops an interpolation token present in old
    "interp_strings_bad": (
        u'translate xx_XX strings:\n'
        u'    old "Hello [name], welcome"\n'
        u'    new "สวัสดี ยินดีต้อนรับ"\n'),
    # G: dialogue drops an interpolation token present in the source comment
    "interp_dialog_bad": (
        u'translate xx_XX d1:\n'
        u'    # e "You have [count] items"\n'
        u'    e "คุณมี ไอเทม"\n'),
    # FP-guard: translation LEGALLY starts with an interpolation -> must NOT fire G
    "interp_starts_ok": (
        u'translate xx_XX d2:\n'
        u'    # e "[name] is here"\n'
        u'    e "[name] อยู่ที่นี่"\n'),
    # FP-guard: reordering interpolations is legal (multiset equal) -> must NOT fire G
    "interp_reorder_ok": (
        u'translate xx_XX strings:\n'
        u'    old "[a] and [b]"\n'
        u'    new "[b] กับ [a]"\n'),
    # A（2026-10-02 回馈 P0-1）：对话行被 translate 命令预填成源文 → 必须命中
    "prefill_dialog_bad": (
        u'translate xx_XX d4:\n'
        u'    # e "中文旁白一句。"\n'
        u'    e "中文旁白一句。"\n'),
    # A（2026-10-02 Round C D-A 同源）：说话人＋图像属性两段记号的逐字节预填——
    # 旧写法两条正则都只认一个标识符，这类块既不入队也配不上 ⇒ A 档整条不检＝假绿
    "prefill_attr_dialog_bad": (
        u'translate xx_XX d5:\n'
        u'    # w calm "中文旁白一句。"\n'
        u'    w calm "中文旁白一句。"\n'),
    # FP-guard：同形态真译了 → 绝不得误报
    "attr_dialog_ok": (
        u'translate xx_XX d6:\n'
        u'    # w happy "中文旁白二句。"\n'
        u'    w happy "本当の翻訳です。"\n'),
    # A：预填源语是非拉丁非汉字文种（西里尔 тест，码点构造）→ 旧判据只认汉字会漏
    "prefill_cyrillic_bad": (
        u'translate xx_XX strings:\n'
        u'    old "%s"\n    new "%s"\n' % (_CYR, _CYR)),
    # FP-guard：拉丁同文（SAVE 一类）无法区分故意保留与漏翻 → 绝不得判未译
    "prefill_latin_ok": (
        u'translate xx_XX strings:\n'
        u'    old "SAVE"\n    new "SAVE"\n'),
    # A（2026-10-02 回馈 P0-1 ＋ 反方格1 补）：多语句块里首句预填 → 必须命中
    # （旧写法把源文装进单个变量，遇多语句会错配并把后续译文行整条跳掉＝假绿）
    "prefill_multi_first_bad": (
        u'translate xx_XX d5:\n'
        u'    # e "\u7b2c\u4e00\u53e5\u4e2d\u6587\u3002"\n'
        u'    # e "\u7b2c\u4e8c\u53e5\u4e2d\u6587\u3002"\n'
        u'    e "\u7b2c\u4e00\u53e5\u4e2d\u6587\u3002"\n'
        u'    e "translated second."\n'),
    # A：多语句块里次句预填 → 同样必须命中（错配时这一条会被漏判）
    "prefill_multi_second_bad": (
        u'translate xx_XX d6:\n'
        u'    # e "\u7b2c\u4e00\u53e5\u4e2d\u6587\u3002"\n'
        u'    # e "\u7b2c\u4e8c\u53e5\u4e2d\u6587\u3002"\n'
        u'    e "translated first."\n'
        u'    e "\u7b2c\u4e8c\u53e5\u4e2d\u6587\u3002"\n'),
    # FP-guard：多语句块两条都真译了 → 一条都不许报
    "prefill_multi_clean": (
        u'translate xx_XX d7:\n'
        u'    # e "\u7b2c\u4e00\u53e5\u4e2d\u6587\u3002"\n'
        u'    # e "\u7b2c\u4e8c\u53e5\u4e2d\u6587\u3002"\n'
        u'    e "first translated."\n'
        u'    e "second translated."\n'),
    # clean
    "clean": (
        u'translate xx_XX d3:\n'
        u'    # e "Good morning"\n'
        u'    e "อรุณสวัสดิ์"\n'),
}


def selftest():
    import tempfile
    import shutil
    tmp = tempfile.mkdtemp(prefix="mech_scan_selftest_")
    try:
        lg = os.path.join(tmp, "xx_XX")
        os.makedirs(lg)
        for name, content in SELFTEST_FILES.items():
            with io.open(os.path.join(lg, name + ".rpy"), "w", encoding="utf-8", newline="\n") as f:
                f.write(content)
        # scan every file, aggregate like main() does
        all_issues = []
        old_map = collections.defaultdict(list)
        for name in SELFTEST_FILES:
            fp = os.path.join(lg, name + ".rpy")
            issues, old_occ = scan_file(fp, False, set())
            for it in issues:
                all_issues.append((name + ".rpy",) + it)
            for ln, txt in old_occ:
                if txt.strip():
                    old_map[txt].append((name + ".rpy", ln))
        # M4b: inject F issues for duplicated old
        for txt, occs in old_map.items():
            if len(occs) > 1:
                for rel, ln in occs:
                    all_issues.append((rel, ln, "F", "dup old"))
        cats = collections.Counter(c for _f, _l, c, _d in all_issues)

        def fired(cat, fname=None):
            return any(c == cat and (fname is None or f == fname) for f, _l, c, _d in all_issues)

        expect = [
            (u"F 同语重复 old 必须命中（dup_a/dup_b 各一处）", cats.get("F", 0) >= 2),
            (u"G strings 插值丢失必须命中", fired("G", "interp_strings_bad.rpy")),
            (u"G 对话插值丢失必须命中", fired("G", "interp_dialog_bad.rpy")),
            (u"FP-guard 译文以插值开头不得误报 G", not fired("G", "interp_starts_ok.rpy")),
            (u"FP-guard 插值重排（多重集相等）不得误报 G", not fired("G", "interp_reorder_ok.rpy")),
            (u"A 对话预填必须命中（旧版对话行整条在「未译」判据外）",
             fired("A", "prefill_dialog_bad.rpy")),
            (u"A 说话人＋图像属性（w calm）的对话预填必须命中（Round C D-A 同源缺陷）",
             fired("A", "prefill_attr_dialog_bad.rpy")),
            (u"FP-guard 说话人＋图像属性真译了不得误报（同形态负向对照）",
             not fired("A", "attr_dialog_ok.rpy")),
            (u"A 多语句块首句预填必须命中（旧版源文装单变量会错配漏判）",
             fired("A", "prefill_multi_first_bad.rpy")),
            (u"A 多语句块次句预填必须命中（按语句 1:1 配对才测得出）",
             fired("A", "prefill_multi_second_bad.rpy")),
            (u"FP-guard 多语句块全译了不得误报",
             not any(f == "prefill_multi_clean.rpy" for f, _l, _c, _d in all_issues)),
            (u"A 非拉丁非汉字源语（西里尔）预填必须命中（旧判据只认汉字）",
             fired("A", "prefill_cyrillic_bad.rpy")),
            (u"FP-guard 拉丁同文（SAVE）不得判未译", not fired("A", "prefill_latin_ok.rpy")),
            (u"干净文件零命中（不误报）",
             not any(f == "clean.rpy" for f, _l, _c, _d in all_issues)),
        ]
        bad = 0
        print(u"=== mech_scan.py 自检（内置坏样本，不依赖任何项目文件）===")
        for label, ok in expect:
            print(u"  [%s] %s" % (u"PASS" if ok else u"FAIL", label))
            if not ok:
                bad += 1
        print(u"  档位实测计数：%s" % dict(sorted(cats.items())))
        print(u"  断言 %d 项（本数字由自检当场数出，勿抄进文档）" % len(expect))
        print(u"自检结果：%s" % (u"全部通过——「零命中」可信" if bad == 0
                              else u"%d 项失败——扫描器有盲区，勿采信其零命中" % bad))
        return 0 if bad == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=u"本地化审计机械预扫")
    ap.add_argument("tl_dir", nargs="?", help=u"tl 目录（如 game/tl），递归扫 *.rpy")
    ap.add_argument("--langs", help=u"只扫指定语言目录，逗号分隔（默认全部）")
    ap.add_argument("--out", help=u"报告写入文件（默认只打印）")
    ap.add_argument("--exempt-cjk", default="", help=u"豁免 B 项的语言目录名，逗号分隔（如日语）")
    ap.add_argument("--exempt-string", action="append", default=[], help=u"精确豁免的整句（可重复，如语言菜单的 简体中文）")
    ap.add_argument("--selftest", action="store_true", help=u"跑内置坏样本自检（证明 A-G 能命中）")
    args = ap.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if args.selftest:
        sys.exit(selftest())

    if not args.tl_dir:
        print(u"[错误] 需要 tl 目录参数（或用 --selftest）")
        sys.exit(2)
    root = os.path.abspath(args.tl_dir)
    if not os.path.isdir(root):
        print(u"[错误] 目录不存在: %s" % root)
        sys.exit(2)
    lang_filter = set(x.strip() for x in args.langs.split(",") if x.strip()) if args.langs else None
    exempt = set(x.strip() for x in args.exempt_cjk.split(",") if x.strip())
    exempt_strings = set(args.exempt_string)

    CAT_NAMES = {"A": u"未翻译", "B": u"中文残留", "C": u"括号配对", "D": u"解析异常",
                 "E": u"读取失败", "F": u"重复old", "G": u"插值保真"}
    total = {"A": 0, "B": 0, "C": 0, "D": 0, "E": 0, "F": 0, "G": 0}
    report = []
    files_scanned = 0

    for lang_dir in sorted(os.listdir(root)):
        lang_path = os.path.join(root, lang_dir)
        if not os.path.isdir(lang_path) or lang_dir == "None":
            continue
        if lang_filter and lang_dir not in lang_filter:
            continue
        file_issues = {}                                   # rel -> issues list
        old_map = collections.defaultdict(list)            # old_text -> [(rel, lineno)]
        for dirpath, _dirnames, filenames in os.walk(lang_path):
            for fn in sorted(filenames):
                if not fn.endswith(".rpy"):
                    continue
                fp = os.path.join(dirpath, fn)
                issues, old_occ = scan_file(fp, lang_dir in exempt, exempt_strings)
                files_scanned += 1
                rel = os.path.relpath(fp, root)
                if issues:
                    file_issues.setdefault(rel, []).extend(issues)
                for ln, txt in old_occ:
                    if txt.strip():
                        old_map[txt].append((rel, ln))
        # M4b (F): same-language duplicate old across files
        for txt, occs in old_map.items():
            if len(occs) > 1:
                for rel, ln in occs:
                    file_issues.setdefault(rel, []).append(
                        (ln, "F", u"同语言 old 重复登记（%d 处）: %s" % (len(occs), txt[:50])))
        lang_issues = []
        for rel in sorted(file_issues):
            iss = sorted(file_issues[rel], key=lambda x: x[0])
            if iss:
                lang_issues.append((rel, iss))
        report.append((lang_dir, lang_issues))
        for _rel, issues in lang_issues:
            for _ln, cat, _desc in issues:
                total[cat] += 1

    # 输出
    out_lines = []
    out_lines.append(u"机械预扫报告：根目录 %s" % root)
    out_lines.append(u"扫描文件数：%d" % files_scanned)
    out_lines.append("")
    for lang_dir, lang_issues in report:
        n = sum(len(x[1]) for x in lang_issues)
        out_lines.append(u"== %s：%d 处问题 ==" % (lang_dir, n))
        if not lang_issues:
            out_lines.append(u"  （干净）")
        for rel, issues in lang_issues:
            out_lines.append(u"  [%s]" % rel)
            for ln, cat, desc in issues:
                out_lines.append(u"    L%d [%s-%s] %s" % (ln, cat, CAT_NAMES[cat], desc))
        out_lines.append("")
    out_lines.append(u"总计：" + u"、".join(u"%s %d" % (CAT_NAMES[k], total[k]) for k in "ABCDEFG"))
    text = u"\n".join(out_lines)
    print(text)
    if args.out:
        with io.open(args.out, "w", encoding="utf-8") as f:
            f.write(text + u"\n")
        print(u"\n报告已写入：%s" % os.path.abspath(args.out))


if __name__ == "__main__":
    main()
