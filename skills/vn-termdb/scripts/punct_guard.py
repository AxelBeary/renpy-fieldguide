#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""
punct_guard.py -- Volatile-codepoint scanner & fixer for termdb registration layer.

Purpose
-------
Detect and (optionally) fix codepoint-level mismatches between termdb registered
word forms and the canonical codepoint configuration per language.  Covers the
"volatile codepoint classes": apostrophes, quotes, dashes, NBSP, ellipsis,
full-width/half-width punctuation, Thai SARA AM (U+0E33, in BOTH decomposed
orders -- see THAI_SARA_AM_DECOMPOSED_FORMS), and Hangul segments.

This script operates on TWO layers (never both in one invocation):
  --layer termdb   (default) Validate termdb.yaml registered forms vs canonical.
  --layer corpus   Reserved for future use on game/tl/ .rpy files.
                     DISCIPLINE: corpus layer MUST skip comment lines and `old`
                     lines (project ruling: source text lives in comments and
                     old lines; never touch body lines and new lines).

Modes
-----
  scan (default)  Report mismatches.  Never writes.
  fix             Show what would change (dry-run).  Requires --apply to write.

Health rules (eight, all enforced):
  1. Codepoint-precise matching.  NEVER uses NFKC/NFC normalization.
     Evidence: NFKC alters 14.93% of corpus lines and destroys codepoint-level
     rulings (including fr_FR NBSP lock).
  2. Per-language canonical configuration.  A single rule-set across languages
     is FORBIDDEN.  French uses U+2019 curly apostrophe; English/Spanish/
     Portuguese use U+0027 straight apostrophe.  Each language has its own config.
  3. Layered authorization: termdb registration layer vs corpus layer are
     separate.  This batch ONLY allows changes to the termdb registration layer.
     NEVER touches game/tl/ translation files.
  4. If corpus layer is used in future, it MUST skip comment lines and `old`
     lines (project ruling).  This is documented here and enforced in code.
  5. selftest: Before reporting "zero mismatches", the script MUST prove it can
     detect a known mismatch.  Run --selftest to verify detection capability.
  6. Skipped items are COUNTED, never silently continued past.
  7. Fix mode: write-guard delegated to the shared safewrite module --
     backup keep-N before change, atomic write (tempfile + os.replace),
     readback comparison after write, AUTO-ROLLBACK from backup on mismatch,
     append-only audit line.  BOM/CRLF preserved via safewrite.encode_norm.
  8. Output is reproducible: every number can be verified by an independent
     second method.

Usage
-----
  python punct_guard.py scan --db <termdb.yaml> [--langs fr,ko,...]
  python punct_guard.py fix --db <termdb.yaml> [--langs fr,...] [--apply]
  python punct_guard.py --selftest
  python punct_guard.py scan --db <termdb.yaml> --langs all --layer termdb --tl <project>/game/tl
      R9（2026-10-08）：--tl 只把"同轮译文证据"交给脚本。术语库 0 条／本轮 0 词形时报告
      禁打那句 ZERO-MISMATCHES 级结论，改打 [EMPTY-DB]（同轮有译文则升 [WARN][EMPTY-DB]）。
      只加话，rc 口径一律不变（结构无事故仍 0）。

Project-side injection (T1 施工批 2026-10-05, 关掉 R2 卡点 C3):
  python punct_guard.py scan --db <termdb.yaml> --langs it \
      --registry <project>/AGENTS/docs/punct_registry.json \
      --lang-map <project>/lang_map.json
  内置 CANONICAL 住在技能里、且是故意短的（it / es_419 / ... 都不在里面）。以前项目要补
  只能改技能文件，于是脚本给出的补救命令根本执行不通——原样复跑还是 rc=4。现在项目可以
  在自己的登记表里拍板，脚本的报错也会点名"哪张表、哪个键、缺哪几类"。

Exit codes
----------
  0  所选语向全部真校验过（仍可能列出 mismatch，mismatch 从来不影响 scan 的 0）
     ——唯一例外：显式加了 --fail-on-issue 时，只要有一条与登记形不符就转 rc=5
  1  selftest 有 FAIL / 一般性错误（sys.exit("...") 也是 1）
  3  用法或登记表数据不可信：--registry / --lang-map 文件不存在（[MISSING]），
     或 punct_registry.json 里有空串/非法定形/未知子槽/未知类（[REGISTRY]，整轮拒）。
     注意不在此列的：null / 空数组 / 整槽缺席 —— 那是「未拍板」，走 [NOT LOCKED]，
     既不拒也不回退内置默认形（未拍板 ≠ 禁用该语）。
  4  至少一个语向没被（完整）校验 -> PARTIAL，绝不给 "ZERO MISMATCHES"
     （--require-locked 可以把制式槽未拍板的语向也算进这一档）
  5  --fail-on-issue 专属：语向已完整校验、制式槽也已拍板，但内容里有形与登记形不符。
     默认不加这个开关时 scan 仍给 0（旧家规：“mismatch 从来不影响 scan 的 0”，不能弄红
     已有消费方）；要把“点名”升级成“闸门”的子代理流程就显式加上它。
  6  fix 模式专属（FIX-1，2026-10-06）：本轮范围内有「可自动改写类」（FIX_TARGET_CLASSES =
     apostrophe / ellipsis）的目标形**没有项目拍板依据**。内置 CANONICAL 的默认形属伪锁定源，
     不算拍板 -> 整轮拒绝落盘（一字节都不写），点名哪个语、哪个类、该登记成哪个键，并给
     decide 命令。为什么非得加新数字：旧版 fix --apply 拿内置泰文省略号默认形当目标形，把
     官方（ราชบัณฑิตยสถาน，หน้า ๒๘-๓๐）规定的三个 U+002E 归一成非法的单码点形——方向与
     规范相反；而「本轮恰好没有待改行」时打印的 "No changes needed." 还是 rc=0，把缺拍板伪装成干净。
     与 1/3/4/5 都不混义：1=selftest/一般错误，3=登记表不可信，4=语向没被完整校验（读侧），
     6=写入侧缺拍板。audit-all.md 已写明聚合闸门从不接 punct_guard 的 fix --apply，本档不冲击
     任何上层 rc 口径。

All paths are relative or passed via CLI; the script locates itself via __file__.
No hardcoded project absolute paths.
"""
import argparse
import collections
import io
import json
import os
import re
import sys

# ---------------------------------------------------------------------------
# Self-location (no hardcoded project paths)
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------------------
# Shared write-guard: locate & import safewrite.py (sibling skill), LAZILY.
#
# punct_guard.py lives in vn-termdb/scripts/; safewrite.py lives in the sibling
# skill renpy-vn-translation/scripts/.  Both skills sit under the same skills
# root, so candidates are derived from __file__ -- NO hardcoded project
# absolute path.  Import is LAZY (only on the fix --apply write path) so scan
# and --selftest never depend on safewrite being present (backward compat).
# ---------------------------------------------------------------------------
_SAFEWRITE_ENV = "PUNCT_GUARD_SAFEWRITE_DIR"
_SIBLING_REL = os.path.join("renpy-vn-translation", "scripts")


def _load_safewrite(safewrite_dir=None):
    """Locate and import the shared safewrite module; return it.

    Search order (first hit wins), all derived from CLI/env/__file__:
      1. explicit --safewrite-dir
      2. env PUNCT_GUARD_SAFEWRITE_DIR
      3. already importable (on sys.path)
      4. this script's own dir (if safewrite.py copied alongside)
      5. sibling skill dir <skills>/renpy-vn-translation/scripts
      6. upward walk from __file__ looking for renpy-vn-translation/scripts
    Raises RuntimeError with guidance if not found.
    """
    def _try(d):
        if d and os.path.isfile(os.path.join(d, "safewrite.py")):
            if d not in sys.path:
                sys.path.insert(0, d)
            import safewrite
            return safewrite
        return None

    # 3) already importable?
    try:
        import safewrite
        return safewrite
    except ImportError:
        pass

    candidates = []
    if safewrite_dir:
        candidates.append(safewrite_dir)
    env = os.environ.get(_SAFEWRITE_ENV)
    if env:
        candidates.append(env)
    candidates.append(SCRIPT_DIR)
    skills_root = os.path.dirname(os.path.dirname(SCRIPT_DIR))
    candidates.append(os.path.join(skills_root, _SIBLING_REL))
    for d in candidates:
        mod = _try(d)
        if mod:
            return mod

    # 6) upward walk fallback
    d = SCRIPT_DIR
    while True:
        mod = _try(os.path.join(d, _SIBLING_REL))
        if mod:
            return mod
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent

    raise RuntimeError(
        "safewrite.py not found. It ships with the sibling skill "
        "renpy-vn-translation/scripts/. Pass --safewrite-dir <dir> or set "
        "env %s to the directory containing safewrite.py." % _SAFEWRITE_ENV)

# ---------------------------------------------------------------------------
# Per-language canonical codepoint configuration (Health Rule #2)
# Each entry: {codepoint_class: canonical_char}
# Codepoint classes covered:
#   apostrophe   - the character used for apostrophes in that language
#   ellipsis     - single char vs three dots
#   em_dash      - preferred dash
#   en_dash      - preferred dash
#   nbsp         - non-breaking space (U+00A0) vs narrow NBSP (U+202F)
#   quote_open   - opening quotation mark
#   quote_close  - closing quotation mark
# ---------------------------------------------------------------------------
CANONICAL = {
    "fr": {
        "apostrophe": "\u2019",      # RIGHT SINGLE QUOTATION MARK (curly)
        "ellipsis": "\u2026",        # HORIZONTAL ELLIPSIS
        "em_dash": "\u2014",         # EM DASH
        "nbsp": "\u00a0",            # NO-BREAK SPACE (fr uses NBSP before ;:!?)
        "quote_open": "\u00ab",      # LEFT-POINTING DOUBLE ANGLE QUOTATION
        "quote_close": "\u00bb",     # RIGHT-POINTING DOUBLE ANGLE QUOTATION
    },
    "en": {
        "apostrophe": "\u0027",      # APOSTROPHE (straight)
        "ellipsis": "\u2026",
        "em_dash": "\u2014",
        "nbsp": "\u00a0",
        "quote_open": "\u201c",      # LEFT DOUBLE QUOTATION MARK
        "quote_close": "\u201d",     # RIGHT DOUBLE QUOTATION MARK
    },
    "es": {
        "apostrophe": "\u0027",      # straight (Spanish rarely uses apostrophes)
        "ellipsis": "\u2026",
        "em_dash": "\u2014",
        "nbsp": "\u00a0",
        "quote_open": "\u00ab",
        "quote_close": "\u00bb",
    },
    "pt_BR": {
        "apostrophe": "\u0027",
        "ellipsis": "\u2026",
        "em_dash": "\u2014",
        "nbsp": "\u00a0",
        "quote_open": "\u201c",
        "quote_close": "\u201d",
    },
    "th": {
        "apostrophe": "\u0027",
        # FIX-1（2026-10-06）：**本格被摘除——泰文省略号在内置表里没有目标形。**
        # 旧值是 "\u2026"（HORIZONTAL ELLIPSIS）。官方（ราชบัณฑิตยสถาน《หลักเกณฑ์การใช้
        # เครื่องหมายวรรคตอนฯ》 พิมพ์ครั้งที่ ๗ หน้า ๒๘-๓๐）规定泰文省略号 = **三个 U+002E**；
        # 本库各语档写的也是「泰三点」（punct_native.PROFILES["th_TH"] / workflow-steps 第 45 行 /
        # 各项目 glossary 第十一节）。即**档案对、工具错**：两个消费点（check_form_codepoints 的
        # 判据、fix_termdb_file 的改写）都把那枚字面量当目标形，实测 `fix --apply` 把定稿
        # `ไ...บ` 写成 `ไ…บ`（复现证据：（未公开的内部台账）
        # 的 [APPLIED] 行：old non-ASCII CPs U+0E44 U+0E1A → new U+0E44 U+2026 U+0E1A）——
        # 把官方合法形归一成非法形，方向与规范**相反**。
        # 为什么是「摘这一格」而不是「把它改成 "..."」：内置默认形按档案纪律属**伪锁定源**，
        # 根本不该有拍板权（授权件《00-授权与分工》§一.3「不得拿工具内置默认形顶上」）。留一个
        # 「这次恰好对」的内置值，下次口径变更时又是同一处反向缺陷；摘掉它，未拍板就判不了、
        # 也写不了，方向问题不再由工具决定。封死见 BUILTIN_TARGET_FORBIDDEN + import 期守卫。
        # 为什么**不能**整条删掉 CANONICAL["th"]：check_form_codepoints 在 canonical is None 时
        # 直接 return，泰文 SARA AM 分解形检测（T2 批 12 条断言）会一起静默失效——摘格不摘条。
        # 期望后果：不带 --registry 跑 `--langs th` 落 PARTIAL CLASSES missing=ellipsis -> rc=4，
        # 红着问用户拍板（[FILL] 行给 th_TH）；要跑省略号就在 punct_registry.json 里
        # decide th_TH.ellipsis（三个 U+002E 写 U+002E.3，或直接 "..."）。绝不回退内置猜形。
        "em_dash": "\u2014",
        "nbsp": "\u00a0",
        "quote_open": "\u201c",
        "quote_close": "\u201d",
    },
    "ko": {
        "apostrophe": "\u0027",
        "ellipsis": "\u2026",
        "em_dash": "\u2014",
        "nbsp": "\u00a0",
        "quote_open": "\u201c",
        "quote_close": "\u201d",
    },
    # Suspended languages: included for completeness but NOT validated by default
    "de": {
        "apostrophe": "\u2019",      # German uses curly apostrophe
        "ellipsis": "\u2026",
        "em_dash": "\u2014",
        "nbsp": "\u00a0",
        "quote_open": "\u201e",      # German low-9 quotes
        "quote_close": "\u201c",
    },
    "ja": {
        "apostrophe": "\u2019",
        "ellipsis": "\u2026",
        "em_dash": "\u2014",
        "nbsp": "\u00a0",
        "quote_open": "\u300c",      # CJK corner bracket
        "quote_close": "\u300d",
    },
    "ru": {
        "apostrophe": "\u2019",
        "ellipsis": "\u2026",
        "em_dash": "\u2014",
        "nbsp": "\u00a0",
        "quote_open": "\u00ab",
        "quote_close": "\u00bb",
    },
    "zh_TW": {
        "apostrophe": "\u2019",
        "ellipsis": "\u2026",
        "em_dash": "\u2014",
        "nbsp": "\u00a0",
        "quote_open": "\u300c",
        "quote_close": "\u300d",
    },
}

# Default active languages (suspended excluded)
ACTIVE_LANGS = ["en", "es", "fr", "pt_BR", "th", "ko"]
SUSPENDED_LANGS = ["de", "ja", "ru", "zh_TW"]

# ---------------------------------------------------------------------------
# Project-side CANONICAL injection (T1 施工批 2026-10-05, R2 卡点 C3).
#
# CANONICAL 是内置表，故意短：it / es_419 之类一概不在里面。旧版唯一的补法是改技能文件，
# 所以 main() 给出的 "scan --db X --langs all --layer termdb" 是一条**走不通**的路——实测
# 原样复跑仍 rc=4（自引用循环）。下面三个入口给项目真正的杠杆：
#   --registry  项目自己的 punct_registry.json（逐语拍板码点）
#   --lang-map  项目自己的语言桥表（覆盖 scripts/lang_map.json）
# 报错文本同时点名"表 / 键 / 缺的类"。
#
# 诚实约束（新门不许变成新的假绿）：登记表只拍板 ellipsis 时，合并出的 config 仍然没有
# apostrophe / nbsp 键，而 check_form_codepoints 是逐键 `canonical.get(...)` 取值的——
# 键缺失就整类静默跳过。CONFIG_GATED_CHECKS 列出这些"由配置决定是否生效"的类，缺任何一类
# 都进 PARTIAL CLASSES 桶（仍 rc=4），绝不算通过。
# ---------------------------------------------------------------------------
CONFIG_GATED_CHECKS = ("apostrophe", "ellipsis", "nbsp")
CANONICAL_CLASS_KEYS = ("apostrophe", "ellipsis", "em_dash", "en_dash", "nbsp",
                        "quote_open", "quote_close")
REGISTRY_META_FIELDS = ("basis", "status")
CANONICAL_OVERLAY = {}
CANONICAL_OVERLAY_SOURCE = None
CANONICAL_OVERLAY_NOTES = []

# ---------------------------------------------------------------------------
# FIX-1（2026-10-06）：内置默认形**没有拍板权**——写进代码的两道结构性防线。
#
# BUILTIN_TARGET_FORBIDDEN：已确认「与官方/本库档案相反」或「档案本身声明未拍板」的格子，
#   永久禁止出现在内置 CANONICAL 里。import 守卫（canonical_integrity_guard，见下面）逐格对账，
#   谁把它加回去，就在 import 那一刻拿到非 0——反向缺陷从此不能靠「顺手填个默认值」复活。
#   新增条目的门槛：必须有官方/项目档案出处，并同时写进本文件注释与 punct-registry-schema.md。
#
# FIX_TARGET_CLASSES：会被 fix_termdb_file **真写进 termdb** 的码点类。其余类只报告不改写
#   （既有断言 u3_slot_issues_are_report_only_never_auto_edited 钉住了引号/破折号/空格）。
#   读侧（scan）拿内置形当比对标尺还有辩解余地，写侧没有：往文件里落一个没拍板过的字符，就是
#   工具替用户拍板。maintenance-notes.md 记着的「照抄默认跑 --lang all 会改写 420 行定稿句」
#   正是这条路径。所以 fix 的目标形只认项目登记表（registry_target_for），拿不到就整轮拒写。
#
# RC_FIX_UNDECIDED：写入侧缺拍板专属退出码。不复用 1（selftest 失败）/3（表数据不可信）/
# 4（PARTIAL 未完整校验）/5（--fail-on-issue）——数字跨脚本不统一是本库明文的坑，分流读标签。
# audit-all.md 已写明 punct_guard 只接 scan 与 --selftest，从不接 fix --apply，故新 rc 不冲击
# 聚合闸门。
# ---------------------------------------------------------------------------
BUILTIN_TARGET_FORBIDDEN = {"th": ("ellipsis",)}
FIX_TARGET_CLASSES = ("apostrophe", "ellipsis")
FIX_BLOCKED_TARGETS = []   # [(lang, class, 内置默认形, 登记键)]：本轮 fix 拒绝写入的伪拍板形
RC_FIX_UNDECIDED = 6
# 登记通道（2026-10-06 现读主权方 SLOT_KINDS/SLOT_PATHS 与 punct-registry-schema.md L16/L143
# 对账得出，不是抄来的分类）：
#   ellipsis —— 主权六槽之一，kind=="form"，`punct_registry_init.py decide --decide
#     '<语>.ellipsis=U+XXXX[.n]>' 能就地写进表；
#   apostrophe / nbsp / em_dash / en_dash / quote_open / quote_close —— schema L16 明载它们是
#     punct_guard 的键位，却**不在**主权六槽里：主权方 L158 `if slot not in SLOT_KINDS` 直接
#     拒掉，`decide` 写不了它们，只能手写进该语条目（照样要带 basis + status:"decided"）。
# 这条区分不是形式主义：给 apostrophe 拼一句 `--decide x.apostrophe=...` 是一条**永远跑不通**
# 的补救命令（实测主权方 rc!=0 点名"未知槽"），而工具把不可执行的命令抄给用户，正是本库最恨
# 的那种假绿——[FILL] 指 th/fr 短码那一条就是同类事故（FIX-1 已修）。
REGISTRY_DECIDABLE_CLASSES = ("ellipsis",)
REGISTRY_HAND_ONLY_CLASSES = ("apostrophe", "nbsp", "em_dash", "en_dash",
                              "quote_open", "quote_close")

# ---------------------------------------------------------------------------
# U3 制式键位（2026-10-06）：引号 / 破折号 / 制式空格终于有了**可查之处**。
#
# 缺陷本体：档案与技能反复写「去项目标点登记表查锁定形，未锁定即落挂起」，而这份 schema
# 原先只有 ellipsis 一枚键能落地（quotes/dashes/spacing 三类走到下面 `cls not in
# CANONICAL_CLASS_KEYS` 就被当"未知类"整轮 rc=3 拒掉）——那句指令对它们是不可执行的。
# 实测报告 R8 的 S1 同批取证：QUOTE_VARIANTS / DASH_VARIANTS 是**无消费者常量**，
# check_form_codepoints 从来没读过它们，所以内置 CANONICAL 里那些 quote_open/quote_close
# 值一直是装饰（内置默认形按档案纪律属**伪锁定源**，不得当比对基准）。
#
# 三态语义（与 punct_registry_init.py 的 SLOT_KINDS 逐字同构，那边是 schema 主权方）：
#   实形        -> 已拍板 = 已锁定，下面的检查严格按它比对
#   null/[]/{}  -> 未拍板 = **未锁定**：报 [NOT LOCKED] 并给确切补键命令，
#                 绝不回退去猜内置 PROFILES/CANONICAL 的默认形
#   整键缺席    -> 同样是未锁定（不是"该语禁用"——本批曾把空值误读成禁用并删掉了省略号）
#   空串 ""     -> 不属三态：它会把全篇该标点整段删掉且不报错，属数据事故，仍 rc=3
REGISTRY_SLOT_KEYS = ("quotes", "dashes", "spacing")
REGISTRY_SLOT_KINDS = {"quotes.outer": "pair",
                       "quotes.inner": "pair",
                       "dashes": "forms",
                       "spacing.before_high_punct": "form_or_none",
                       "spacing.nbsp_policy": "enum"}
REGISTRY_SLOT_PATHS = tuple(sorted(REGISTRY_SLOT_KINDS))
NBSP_POLICIES = ("keep_nbsp", "keep_narrow_nbsp", "keep_plain_space", "as_is")
REGISTRY_LOCKED = {}       # {登记表语言键: {槽路径: 规范化形}} —— 只有这里有的才算锁定
REGISTRY_UNDECIDED = set()  # {(语言键, 槽路径)}：键在但值为 null/空，或整键缺席
REGISTRY_LANG_KEYS = set()  # 登记表顶层出现过的语言键（不论拍板与否）
# CE-2 卡点 5（2026-10-07 U13）：**显式写 null** 与 **整键没写** 不是一回事，必须分家。
#   显式 null = 项目读过这张表、在这一格上明写「还没拍板」——内置默认形不许再当比对标尺，
#     否则读侧会把伪锁定源投影成「该语已校验、发现 N 处错形」（实测现场：fr_FR.ellipsis
#     =null 却打印 expected=U+2026，而 [NOT LOCKED] 缺槽清单根本不点名 ellipsis）。
#   整键缺席 = 模板可能只是没铺到；仍按旧口径由内置表兜底，但来源必须写在旁边（见
#     canonical_provenance 与 PARTIAL CLASSES 的 cause 行），不许被读成项目口径。
# 这条区分本身是**收紧**：显式 null 那格被 pop 后必落 PARTIAL CLASSES -> rc=4（红着问）。
REGISTRY_EXPLICIT_NULL = set()  # {(语言键, 码点类)}：登记表里**显式**写成 null 的配置依赖类

# 制式类比对用的码点集（检测面，不是拍板形：拍板形只能来自登记表）。
# 破折号刻意**不含 U+002D**：半角连字符在术语串、文件名、日期里无处不在，纳入就是把
# 正常文本打成违规，属于反向的假红。
DASH_PROBE_CODEPOINTS = ("\u2013", "\u2014", "\u2015", "\u2212")
HIGH_PUNCT_CHARS = ("!", "?", ";", ":", "%", "\u00b7", "\u2026")
SPACE_VARIANTS = ("\u0020", "\u00a0", "\u202f", "\u2007", "\u2009")
NBSP_POLICY_ALLOWED = {"keep_nbsp": ("\u00a0",),
                       "keep_narrow_nbsp": ("\u202f",),
                       "keep_plain_space": ("\u0020",),
                       "as_is": None}   # 拍板为 as_is＝有意不锁形，不检查（也不是未锁定）

# 登记表条目形状（schema 主权在 renpy-vn-translation/scripts/punct_registry_init.py：
# 码点一律写 \uXXXX 转义；未拍板的槽写 null 或整槽缺席——那是**未锁定**，不是禁用该语）。
# 示例值一律用 \uXXXX 占位、**绝不给具体字形**（FIX-1）：带真字形的模板本身就是第二个伪拍板源——
# 照 [FILL] 整条抄进登记表，等于让工具替项目定形。泰文省略号那一格就是这么坏的（旧示例给
# \u2026，而官方（ราชบัณฑิตยสถาน พิมพ์ครั้งที่ ๗ หน้า ๒๘-๓๐）要的是三个 U+002E）。
REGISTRY_SHAPE_HINT = ('{"ellipsis": "\\uXXXX[.n]（由项目拍板）", "apostrophe": "\\uXXXX", '
                       '"nbsp": "\\uXXXX", '
                       '"quotes": {"outer": ["\\uXXXX", "\\uXXXX"]（[开,闭] 一对）, "inner": null}, '
                       '"dashes": ["\\uXXXX", "\\uXXXX"]（允许形集合，可只一枚）, '
                       '"spacing": {"before_high_punct": "\\uXXXX|none", '
                       '"nbsp_policy": "keep_nbsp|keep_narrow_nbsp|keep_plain_space|as_is"}, '
                       '"basis": "<出处>", "status": "decided"} '
                       '(未拍板的槽写 null / 空数组 / 整槽缺席 = 未锁定，**不是禁用**；'
                       '尖括号与 | 都是占位提示，不能照抄)')


class RegistryError(ValueError):
    """punct_registry.json 不可信，整轮拒绝（rc=3）——不能"看不懂就当没有"。"""


def slot_undecided(v):
    """未拍板判定，与 punct_registry_init.py 的同名函数同构：缺键 / null / 空数组 /
    子骨架全空 = 未锁定。空串**不是**未拍板（那是数据事故，走 _slot_violation 另判）。"""
    if v is None:
        return True
    if isinstance(v, (list, dict)) and not v:
        return True
    if isinstance(v, dict):
        return all(slot_undecided(x) for x in v.values())
    return False


def _slot_violation(lang_key, slot, v):
    """已拍板槽的形状校验：返回错误串或 None。空串单列——它是本批删省略号事故的同款地雷。"""
    kind = REGISTRY_SLOT_KINDS[slot]
    if kind in ("pair", "forms"):
        if isinstance(v, str):
            v = [v]
        if not isinstance(v, list):
            return "键 %r 槽 %r 必须是%s，实得 %r" % (lang_key, slot,
                       "[开,闭] 两形" if kind == "pair" else "允许形数组", v)
        if kind == "pair" and len(v) != 2:
            return "键 %r 槽 %r 必须是 [开,闭] 两形，实得 %d 段" % (lang_key, slot, len(v))
        for i, p in enumerate(v):
            if not isinstance(p, str) or not p:
                return ("键 %r 槽 %r 第 %d 形是 %r（空串会把全篇该标点整段删掉且不报错，"
                        "2026-10-05 实测事故；未拍板请写 null）" % (lang_key, slot, i + 1, p))
            if len(p) > 1:
                return "键 %r 槽 %r 第 %d 形必须是一个码点，实得 %s" % (
                    lang_key, slot, i + 1, _cp_note(p))
        return None
    if kind == "form_or_none":
        if not isinstance(v, str) or not v:
            return "键 %r 槽 %r 值是 %r（要不留空就写字符串 \"none\"，要待拍板就写 null）" % (
                lang_key, slot, v)
        if v != "none" and len(v) > 1:
            return "键 %r 槽 %r 必须是一个码点或 \"none\"，实得 %s" % (
                lang_key, slot, _cp_note(v))
        return None
    if v not in NBSP_POLICIES:
        return ("键 %r 槽 %r 只接受枚举 %s（实得 %r；留待拍板请写 null，那算未锁定不算违规）"
                % (lang_key, slot, "|".join(NBSP_POLICIES), v))
    return None


def _norm_slot(slot, v):
    """已拍板值的规范化：pair/forms 一律成 list，其余原样。"""
    kind = REGISTRY_SLOT_KINDS[slot]
    if kind in ("pair", "forms"):
        return [v] if isinstance(v, str) else list(v)
    return v


def ingest_registry_slot(lang_key, key, val, locked, undecided, errs):
    """把 quotes / dashes / spacing 三键之一的槽位落到 locked / undecided。

    以字符串常量键取这三键（见本函数调用处）——M20 wiring_check 只认「json.load 结果链上
    的字符串键读取」，不这么写就会被判 UNWIRED，而 UNWIRED 正是「登记表字段无处可查」的
    机器可读形态；把读取坐实，才算真把那条老指令变成可执行。
    """
    if key == "quotes":
        _outer = val.get("outer") if isinstance(val, dict) else None
        _inner = val.get("inner") if isinstance(val, dict) else None
        _kids = ("outer", "inner") if isinstance(val, dict) else ()
        for sub, sv in (("quotes.outer", _outer), ("quotes.inner", _inner)):
            if slot_undecided(sv):
                undecided.add((lang_key, sub))
                continue
            bad = _slot_violation(lang_key, sub, sv)
            if bad:
                errs.append(bad)
                continue
            locked.setdefault(sub, _norm_slot(sub, sv))
        if isinstance(val, dict) and _kids:
            for extra in sorted(k for k in val if k not in _kids):
                errs.append("键 %r 的 quotes.%r 不是已知子槽（已知：outer|inner）" % (lang_key, extra))
        return
    if key == "dashes":
        if slot_undecided(val):
            undecided.add((lang_key, "dashes"))
            return
        bad = _slot_violation(lang_key, "dashes", val)
        if bad:
            errs.append(bad)
            return
        locked["dashes"] = _norm_slot("dashes", val)
        return
    if key == "spacing":
        if val is None:
            # 整个 spacing 键缺席 = 两个子槽都还没拍板（未锁定），不是错误、也不是禁用。
            undecided.add((lang_key, "spacing.before_high_punct"))
            undecided.add((lang_key, "spacing.nbsp_policy"))
            return
        if not isinstance(val, dict):
            errs.append("键 %r 的 spacing 必须是对象 {before_high_punct, nbsp_policy}" % lang_key)
            return
        for sub, sv in (("spacing.before_high_punct", val.get("before_high_punct")),
                        ("spacing.nbsp_policy", val.get("nbsp_policy"))):
            if slot_undecided(sv):
                undecided.add((lang_key, sub))
                continue
            bad = _slot_violation(lang_key, sub, sv)
            if bad:
                errs.append(bad)
                continue
            locked[sub] = sv
        for extra in sorted(k for k in val if k not in ("before_high_punct", "nbsp_policy")):
            errs.append("键 %r 的 spacing.%r 不是已知子槽" % (lang_key, extra))
        return


def load_canonical_overlay(path):
    """读项目登记表 -> ({语言键: {码点类: 字符}}, 并向 REGISTRY_LOCKED 填制式槽）。

    接受形状：顶层除 `_` 元数据键外，每个键逐字等于 game/tl/<目录名>，值形如
        {"ellipsis": "\\uXXXX[.n]", "quotes": {"outer": ["\\uXXXX", "\\uXXXX"], "inner": null},
         "dashes": ["\\uXXXX"], "spacing": {"before_high_punct": "\\uXXXX", "nbsp_policy": null},
         "basis": "...", "status": "decided"}
    status 不是 decided 的条目**不注入**（记进 CANONICAL_OVERLAY_NOTES，语向继续算
    unvalidated）；未拍板（缺键 / null / 空数组）**不报错也不注入**，只记进
    REGISTRY_UNDECIDED 供读取侧报 [NOT LOCKED]——把「还没拍板」当数据事故拒掉整轮，等价于
    把任务书要的 fail-closed 做成 fail-noisy-exit，而且会让零预填模板根本跑不动。
    空串 / 非法定形 / 未知子槽仍属数据事故，直接 RegistryError 拒整轮——默默丢掉
    就等于在本补丁要堵的那个静默放行上再开一扇门。
    """
    with io.open(path, encoding="utf-8") as f:
        data = json.load(f)
    # 不写 `json.load(f) or {}`：那一层 BoolOp 会断掉 M20 wiring_check 的 derived 链
    # （它只认直接赋值 json 调用的名字），整张表在机器眼里就变成「无消费者读」——本批要堵的
    # 就是这种「事实上无处可查」。顶层不是对象（含 null）本来就是事故，直说。
    if not isinstance(data, dict):
        raise RegistryError("%s: 顶层必须是对象（空表也要写 {}），实得 %r" % (path, data))
    overlay, errs, notes = {}, [], []
    REGISTRY_LOCKED.clear()
    REGISTRY_UNDECIDED.clear()
    REGISTRY_LANG_KEYS.clear()
    REGISTRY_EXPLICIT_NULL.clear()
    # 制式键位（quotes / dashes / spacing）单独摄取。这里直接遍历 json.load 的结果而不套
    # sorted()：M20 wiring_check 只认「json.load 结果链上的字符串常量键读取」，套上 sorted()
    # 就断了那条 derived 链，新键位会被判 UNWIRED——而 UNWIRED 正是「登记表字段无处可查」
    # 的机器可读形态。排序只影响报错行序，下面的码点类循环仍按 sorted 走。
    for lang_key, entry in data.items():
        if lang_key.startswith("_") or not isinstance(entry, dict):
            continue
        REGISTRY_LANG_KEYS.add(lang_key)
        if entry.get("status") != "decided":
            continue
        _lock = {}
        for key, val in (("quotes", entry.get("quotes")),
                         ("dashes", entry.get("dashes")),
                         ("spacing", entry.get("spacing"))):
            ingest_registry_slot(lang_key, key, val, _lock, REGISTRY_UNDECIDED, errs)
        # 三枚配置依赖类（ellipsis / apostrophe / nbsp）也以字符串常量键点名读一次：不是装饰，
        # M20 只认这种写法，而「字段无人读」就是「查表指令不可执行」的机器可读形态。
        for _cv, _ck in ((entry.get("ellipsis"), "ellipsis"),
                         (entry.get("apostrophe"), "apostrophe"),
                         (entry.get("nbsp"), "nbsp")):
            if _cv is None:
                REGISTRY_UNDECIDED.add((lang_key, _ck))
        if _lock:
            REGISTRY_LOCKED[lang_key] = _lock
    for lang_key, entry in sorted(data.items()):
        if lang_key.startswith("_"):
            continue
        if not isinstance(entry, dict):
            errs.append("键 %r 必须映射到对象，实得 %r" % (lang_key, entry))
            continue
        status = entry.get("status")
        if status != "decided":
            notes.append("[REGISTRY][SKIP] 键 %r 的 status=%r 不是 'decided' -> 该条**不注入**，"
                         "语向继续算未校验（rc=4）。" % (lang_key, status))
            continue
        cfg = {}
        for cls, val in sorted(entry.items()):
            if cls in REGISTRY_META_FIELDS:
                continue
            if cls in REGISTRY_SLOT_KEYS:
                continue          # 已由上面的 ingest_registry_slot 摄取（不再是"未知类"rc=3）
            if cls not in CANONICAL_CLASS_KEYS:
                errs.append("键 %r 的 %r 不是 punct_guard 会查的码点类也不是已知制式键"
                            "（可能是拼错；码点类：%s；制式键：%s）"
                            % (lang_key, cls, ",".join(CANONICAL_CLASS_KEYS),
                               ",".join(REGISTRY_SLOT_KEYS)))
                continue
            if val is None:
                # null = 未拍板（未锁定），不是数据事故：记入未锁定集，让读取侧报
                # [NOT LOCKED] 并给补键命令。旧版在这里 rc=3 拒整轮，等于让零预填模板跑不动。
                REGISTRY_UNDECIDED.add((lang_key, cls))
                if cls in CONFIG_GATED_CHECKS:
                    # 走到这里说明这个键**在条目里出现过**（本循环遍历 entry.items()）——也就是
                    # 「显式 null」，不是「整键缺席」。它是架在内置标尺前的一道防火墙（卡点 5）。
                    REGISTRY_EXPLICIT_NULL.add((lang_key, cls))
                continue
            if not isinstance(val, str) or not val:
                errs.append("键 %r 类 %r 的值是 %r（空串会把全篇该标点整段删掉且不报错——"
                            "2026-10-05 实测事故；要待拍板请写 null，那是未锁定不是禁用）"
                            % (lang_key, cls, val))
                continue
            if cls == "ellipsis":
                # FIX-1 同批取证到的**第二处「工具与 schema 相反」**：旧闸门写的是
                # `len(val) > 1 and val != "..."`，把 punct-registry-schema.md §2 明许的
                # 「同一码点重复 N 次」双字符形（U+2026.2 = 中/韩项目登记形，JIGSAW 表里就是
                # 这么写的）当非法定形整轮 rc=3 拒掉——实测：带 --registry 扫 JIGSAW 直接红，
                # first-run.md 里文档化的那条命令根本跑不通。B 方案要求「未拍板就得先登记」，
                # 那登记的门就必须真的打得开。放宽规则与主权方 _glyph_form() 同构，由
                # canonical_integrity_guard 第 2 层对账 + selftest 双向断言钉住（混排形仍非法，
                # 空串仍算数据事故 rc=3，不许顺带弄松）。
                if not _legal_ellipsis_shape(val):
                    errs.append("键 %r 类 %r 的省略号形 %s 不合法：必须是单码点，或同一码点"
                                "(U+002E / U+2026) 重复 2..%d 次——三点写 ... 或 U+002E.3，"
                                "两点写 U+2026.2；混排（例：U+2026+U+002E）不是省略号"
                                % (lang_key, cls, _cp_note(val), ELLIPSIS_MULTI_MAX))
                    continue
            elif len(val) > 1:
                errs.append("键 %r 类 %r 必须是一个码点（只有 ellipsis 允许重复形，如 ... 或 "
                            "U+2026.2），实得 %s" % (lang_key, cls, _cp_note(val)))
                continue
            cfg[cls] = val
        if cfg or REGISTRY_LOCKED.get(lang_key):
            if not entry.get("basis"):
                errs.append("键 %r 没有 'basis'（没有出处的拍板不算拍板）" % lang_key)
        if cfg:
            overlay[lang_key] = cfg
    if errs:
        raise RegistryError("%s:\n  - %s" % (path, "\n  - ".join(errs)))
    CANONICAL_OVERLAY_NOTES.extend(notes)
    return overlay


def _registry_key_for(lang_code):
    """登记表里该语向的键名：桥表落地形式优先，再次它本身（与 _overlay_for 同序，
    但多认 REGISTRY_LOCKED——只拍板了制式键的条目不进 CANONICAL_OVERLAY）。"""
    for _k in (norm_lang(lang_code), lang_code):
        if _k in CANONICAL_OVERLAY or _k in REGISTRY_LOCKED:
            return _k
    for _k in (norm_lang(lang_code), lang_code):
        if _k in REGISTRY_LANG_KEYS:
            # 条目在表里、但一个槽都没拍板：仍是「登记过、尚未拍板」，得让 [NOT LOCKED]
            # 报得出处置它的语言键（而不是当成「表里根本没这个语」）。
            return _k
    return None


def registry_locked_for(lang_code):
    """该语向已拍板的制式槽（{槽路径: 形}）——**只**来自项目登记表。

    刻意不读内置 CANONICAL 的 quote_open/em_dash/nbsp 值：内置默认形属伪锁定源（档案已
    明令排除），拿它当基准就是「工具替用户拍了板」。没登记就是空 dict，由调用方报未锁定。
    也不复用 _overlay_for：那条链只认有码点类的 cfg，一个「只拍板了 quotes、尚未拍板
    ellipsis」的条目不在 CANONICAL_OVERLAY 里，用它会退化成「查不到」——又是一个假绿。
    """
    _key = _registry_key_for(lang_code)
    return REGISTRY_LOCKED.get(_key) if _key else {}


def registry_undecided_slots(lang_code):
    """该语向未拍板的槽路径。未登记的语言就是全部五槽——这才是「无处可查」的真话。"""
    _key = _registry_key_for(lang_code)
    got = set(REGISTRY_LOCKED.get(_key) or {}) if _key else set()
    return tuple(sorted(p for p in REGISTRY_SLOT_PATHS if p not in got))


def registry_explicit_null_classes(lang_code):
    """该语向在登记表里**显式写成 null** 的配置依赖类（ellipsis / apostrophe / nbsp）。

    只算显式 null，不算整键缺席——分家理由见 REGISTRY_EXPLICIT_NULL 上方。两个调用方：
      get_lang_canonical() 把这些类从合并结果里 pop 掉（内置兜底形当场失效）；
      not_locked_lines()  把它们点名进 [NOT LOCKED] 缺槽清单（原来只报五枚制式槽，
                          ellipsis 再怎么未拍板都不露面——那正是卡点 5 的「不点名」）。
    """
    _key = _registry_key_for(lang_code)
    if not _key:
        return ()
    return tuple(sorted(c for k, c in REGISTRY_EXPLICIT_NULL if k == _key))


def _overlay_for(lang_code):
    """Overlay entry for a termdb code: the bridge-table locale form first, then itself."""
    for _k in (norm_lang(lang_code), lang_code):
        if _k in CANONICAL_OVERLAY:
            return CANONICAL_OVERLAY[_k], _k
    return None, None


def canonical_key_for(lang_code):
    """项目登记表里该写的那个键名——**逐字等于 game/tl 目录名**（schema §1，且
    punct_registry_init.validate 硬要求），已登记过的键优先，再次桥表落地后的 locale 形。

    FIX-1 顺带修的第二处：旧版第一句是 `if lang_code in CANONICAL: return lang_code`，于是
    [FILL] 提示对有内置短码表的语向（th/fr/es/ko/en/pt_BR…）写的是 "th" 这种 termdb 短码。
    拿它去跑 init decide 确实 rc=0，但写进的是表里一个**没人读**的键（init 只认 tl 目录名）——
    典型的「命令看起来能跑」假绿。泰文省略号改成「必须先登记」之后，[FILL] 是用户唯一的出路，
    它必须指向一个真能被读到的键（th_TH），所以这里改成先问登记表自己的键名。
    """
    _k = _registry_key_for(lang_code)
    if _k:
        return _k
    return norm_lang(lang_code)


def canonical_provenance(lang_code):
    """'这份配置是从哪来的'，写进报错文本，省得用户猜是 lang_map 还是 CANONICAL 缺。"""
    parts = []
    if lang_code in CANONICAL:
        parts.append("builtin CANONICAL['%s']" % lang_code)
    elif norm_lang(lang_code) in CANONICAL:
        parts.append("builtin CANONICAL['%s'] (lang_map)" % norm_lang(lang_code))
    _ov, _key = _overlay_for(lang_code)
    if _ov:
        parts.append("registry['%s'] classes=%s (%s)"
                     % (_key, ",".join(sorted(_ov)),
                        CANONICAL_OVERLAY_SOURCE or "injected"))
    # 卡点 5：显式 null 被 pop 掉的类，cause 必须说清"是谁把它撤下来的"。只写 "classes
    # ellipsis absent" 会被读成"表里没这一格"，而真话是"项目明写未拍板、内置兜底形已被抑制"。
    _en = registry_explicit_null_classes(lang_code)
    if _en:
        parts.append("registry['%s'] %s=null（项目显式未拍板 -> 内置兜底形按伪锁定源抑制，"
                     "本轮不当标尺）" % (_registry_key_for(lang_code), ",".join(_en)))
    return " + ".join(parts) if parts else "no config anywhere"


def canonical_missing_classes(lang_code, canonical=None):
    """该语向里会**静默跳过**的配置依赖类（返回空 tuple = 三类都真校验）。"""
    c = canonical if canonical is not None else get_lang_canonical(lang_code)
    if c is None:
        return tuple(CONFIG_GATED_CHECKS)
    return tuple(k for k in CONFIG_GATED_CHECKS if not c.get(k))

# ---------------------------------------------------------------------------
# Language code bridge (P2-4, 2026-10-05): termdb short code -> locale form.
# Single source of truth: scripts/lang_map.json (project override via --lang-map).
# Matching is EXACT whole-name only. The old startswith() fallback was a coin flip:
#   "es419"/"es_419" silently inherited the "es" quote table (false positives),
#   "zhtw" resolved to None so its 67 pairs were never validated ("ZERO MISMATCHES"),
#   "zh-TW" matched nothing. Both failure modes are now loud (scan returns rc 4).
# ---------------------------------------------------------------------------
LANG_MAP_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lang_map.json")
BUILTIN_LANG_MAP = {
    "en": "en_US", "ru": "ru_RU", "th": "th_TH", "fr": "fr_FR",
    "es": "es_ES", "ko": "ko_KR", "pt": "pt_BR",
    "zhtw": "zh_TW", "ja": "ja_JP", "de": "de_DE",
    "it": "it_IT", "vi": "vi_VN", "id": "id_ID", "es419": "es_419",
    "pl": "pl_PL", "uk": "uk_UA", "tr": "tr_TR", "cs": "cs_CZ",
    "hu": "hu_HU", "fil": "fil_PH", "ptpt": "pt_PT", "nl": "nl_NL",
    "sv": "sv_SE", "fi": "fi_FI",
}


def load_lang_map(path=None):
    import json
    if path and not os.path.isfile(path):
        sys.exit("[ERROR] lang map not found: %s" % path)
    p = path or LANG_MAP_PATH
    if os.path.isfile(p):
        with io.open(p, encoding="utf-8") as f:
            mp = (json.load(f) or {}).get("langs")
        if isinstance(mp, dict) and mp:
            return mp
    return dict(BUILTIN_LANG_MAP)


LANG_MAP = load_lang_map()


def norm_lang(code):
    """Normalize any accepted spelling to the locale form (tl dir name). Unknown -> itself."""
    return LANG_MAP.get(code, code)


def _susp_norm():
    """SUSPENDED_LANGS in normalized (locale) form, so a termdb short code such as zhtw
    counts as deliberately suspended instead of leaking into the unregistered bucket."""
    return set(norm_lang(c) for c in SUSPENDED_LANGS)



# ---------------------------------------------------------------------------
# Volatile codepoint classes: what to look for and what's wrong
# Each class maps variant codepoints -> canonical per language
# ---------------------------------------------------------------------------
APOSTROPHE_VARIANTS = ["\u0027", "\u2019", "\u02bc", "\u2018"]
QUOTE_VARIANTS = ["\u201c", "\u201d", "\u2018", "\u2019", "\u0022",
                  "\u00ab", "\u00bb", "\u300c", "\u300d", "\u300e", "\u300f"]
DASH_VARIANTS = ["\u2013", "\u2014", "\u2015", "\u002d", "\u2212"]
NBSP_VARIANTS = ["\u00a0", "\u202f", "\u2007", "\u2009"]
ELLIPSIS_VARIANTS = ["\u2026", "..."]  # three dots handled specially
THAI_SARA_AM = "\u0e33"
THAI_SARA_AM_DECOMPOSED = "\u0e4d\u0e32"  # NIKHAHIT + SARA AA (decomposition-table order)

# T2 (2026-10-05): U+0E33 carries a *compat* decomposition ('<compat> 0E4D 0E32'), so
# NFC/NFD/NFKC/NFKD leave the decomposed pair untouched -- measured: no fold-back, no
# error.  The SAME two codepoints can also arrive in the REVERSE order (U+0E32 first,
# U+0E4D last; IME / font substitution / cross-editor paste output it), which
# normalization folds back just as little.  A one-order net therefore misses the other
# order SILENTLY (0 issues, rc 0).  Every order must be named here and BOTH the
# detector and the fixer read this single table -- never derived via normalize()
# (Health Rule #1: codepoint-precise, NO NFKC/NFC normalization).
THAI_SARA_AM_DECOMPOSED_FORMS = ("\u0e4d\u0e32", "\u0e32\u0e4d")  # forward, reverse


def _validate_sara_am_forms(forms):
    """Shape guard for the pair table; return None when sound, else a reason string.

    Why this exists (found by mutation testing, not theory): writing the table with a
    missing comma -- ("\u0e4d\u0e32") -- makes it a bare str, so frozenset() yields a
    set of SINGLE codepoints; the fixer slices text[i:i+2], which at i == len-1 is one
    char, so a word-final lone U+0E32 / U+0E4D would silently collapse into U+0E33
    (over-reach on a perfectly legal isolated mark), and the detector would fire on
    every lone mark.  Every order must be exactly the 2 codepoints NIKHAHIT + SARA AA
    in some order; anything else is a table edit bug, not data."""
    if isinstance(forms, str):
        return ("pair table is a bare str (missing comma?): frozenset() would match "
                "SINGLE codepoints")
    for p in forms:
        if not isinstance(p, str) or len(p) != 2:
            return "an order must be exactly 2 codepoints, got %r" % (p,)
        if {ord(c) for c in p} != {0x0E4D, 0x0E32}:
            return "an order must be NIKHAHIT + SARA AA, got %r" % (p,)
    if len(forms) < 2:
        return ("pair table must name at least the two codepoint orders (forward and "
                "reverse); a one-order table is the T2 silent miss")
    return None


_THAI_SARA_AM_FORMS_ERR = _validate_sara_am_forms(THAI_SARA_AM_DECOMPOSED_FORMS)
if _THAI_SARA_AM_FORMS_ERR:
    raise ValueError("THAI_SARA_AM_DECOMPOSED_FORMS integrity: %s"
                     % _THAI_SARA_AM_FORMS_ERR)
_THAI_SARA_AM_PAIRS = frozenset(THAI_SARA_AM_DECOMPOSED_FORMS)

# ---------------------------------------------------------------------------
# FIX-1（2026-10-06）结构性防线：内置默认形再也冒充不了「拍板依据」。
#
# 三层对账，任何一层不对，**import 那一刻**就 raise（宁可红，不可静默）：
#   1) 表内自洽：CANONICAL 的语项必须出现在 ACTIVE_LANGS/SUSPENDED_LANGS 里（schema 不认的
#      语项 = 死键：登记表的键必须逐字等于 game/tl 目录名，它永远不会被拍板，内置也不该替它
#      填形）；类名必须在 CANONICAL_CLASS_KEYS 里；值必须是合法形（单码点，或省略号的
#      「同一码点重复 N 次」）。
#   2) 与 schema 主权表对账：REGISTRY_SLOT_KINDS / REGISTRY_SLOT_PATHS / NBSP_POLICIES 必须与
#      punct_registry_init.py（主权方）里的同名常量逐字一致——用 AST 读源码，不 import 它、
#      不执行它的 main。并且每个**可写类**（FIX_TARGET_CLASSES）都必须是主权表里真实存在的
#      form 槽：否则 [FILL] / decide 那两条补救命令就是不可执行的假绿（2026-10-06 实测的第
#      二处「工具与 schema 相反」：loader 拒收 schema 明许的双字符形 ……，first-run.md 里
#      文档化的 --registry 命令对真项目 JIGSAW 直接 rc=3，B 方案「须先登记」的门因此是坏的）。
#   3) BUILTIN_TARGET_FORBIDDEN 逐格钉死：被禁的那一格不许回到 CANONICAL 里，禁令也不许指到
#      不存在的语项上（装饰性禁令）。泰文省略号就此封死——谁把它「顺手填回来」，谁在 import
#      期就拿到 ValueError，而不是在某项目定稿里把官方合法形归一成非法形。
# 为什么不只在 --selftest 里查：selftest 是「跑了才红」；import 期守卫让任何一次调用（scan /
# fix / 被别的脚本 import）都跑不掉，红在最早、最贵不起来的那一刻。
# ---------------------------------------------------------------------------
ELLIPSIS_MULTI_MAX = 6


def _ig_cpn(s):
    """码点写法（守卫专用，不依赖 _cp_note——本守卫在 _cp_note 定义之前就会执行）。"""
    if not s:
        return "''"
    if len(s) == 1:
        return "U+%04X" % ord(s)
    if any(ord(c) > 127 for c in s):
        return "+".join("U+%04X" % ord(c) for c in s)
    return repr(s)


def _legal_ellipsis_shape(v):
    """省略号目标形的合法形状：单码点，或同一码点（U+002E / U+2026）重复 2..N 次。

    与主权方 punct_registry_init._glyph_form() 同构：那边 `--decide x=U+XXXX.n` 就是把一枚码点
    重复 n 次，所以 `...`（U+002E.3，官方泰文形）与 `……`（U+2026.2，中/韩项目拍板形）都是**表内
    合法值**。旧 loader 只放行 "..." 一枚，schema 明写的双字符形被拒——混排形（`….`）仍然非法：
    省略号没有理由长成两枚不同码点拼起来的样子。
    """
    if not isinstance(v, str) or not v:
        return False
    if len(v) == 1:
        return True
    return (2 <= len(v) <= ELLIPSIS_MULTI_MAX and len(set(v)) == 1
            and ord(v[0]) in (0x002e, 0x2026))


def _sovereign_tables():
    """从 schema 主权方源码取 SLOT_KINDS / NBSP_POLICIES / SLOT_PATHS。返回 (dict, 错误)。"""
    import ast
    _p = os.path.join(os.path.dirname(os.path.dirname(SCRIPT_DIR)), _SIBLING_REL,
                      "punct_registry_init.py")
    if not os.path.isfile(_p):
        return {}, ("schema 主权方文件不存在：%s —— 制式槽表无法对账，不许静默放行" % _p)
    try:
        _tree = ast.parse(io.open(_p, encoding="utf-8").read(), filename=_p)
    except Exception as _e:                                   # noqa: BLE001
        return {}, ("schema 主权方 %s 解析失败：%s" % (_p, _e))
    got = {}
    for _node in _tree.body:
        if not isinstance(_node, ast.Assign):
            continue
        for _t in _node.targets:
            if isinstance(_t, ast.Name) and _t.id in ("SLOT_KINDS", "NBSP_POLICIES",
                                                      "SLOT_PATHS"):
                try:
                    got[_t.id] = ast.literal_eval(_node.value)
                except Exception:                             # noqa: BLE001
                    got[_t.id] = None
    missing = [k for k in ("SLOT_KINDS", "NBSP_POLICIES", "SLOT_PATHS")
               if k not in got or got.get(k) is None]
    if missing:
        return {}, ("schema 主权方 %s 里取不到常量 %s（对账无从做起）"
                    % (_p, ",".join(missing)))
    return got, None


def canonical_integrity_guard(canon=None, forbidden=None, sovereign=None):
    """表内自洽 + 与主权表对账。None = 通过；字符串 = 理由（调用方 import 期直接 raise）。

    参数可注入是给 --selftest 的变异用（把表改坏看它红不红），生产调用一律用默认值。
    """
    canon = CANONICAL if canon is None else canon
    forbidden = BUILTIN_TARGET_FORBIDDEN if forbidden is None else forbidden
    errs = []
    known = set(ACTIVE_LANGS) | set(SUSPENDED_LANGS)
    for lang in sorted(canon):
        if lang not in known:
            errs.append("CANONICAL 语项 %r 不在 ACTIVE_LANGS/SUSPENDED_LANGS 里：登记表的键"
                        "必须逐字等于 game/tl 目录名，这个键永远不会被拍板，内置也不该替它填形"
                        % (lang,))
        if not isinstance(canon[lang], dict):
            errs.append("CANONICAL[%r] 不是 dict" % (lang,))
            continue
        for cls in sorted(canon[lang]):
            if cls not in CANONICAL_CLASS_KEYS:
                errs.append("CANONICAL[%r] 的类名 %r 不在 CANONICAL_CLASS_KEYS(%s) 里——"
                            "这一格没人会读，读它的代码也不存在"
                            % (lang, cls, ",".join(CANONICAL_CLASS_KEYS)))
            else:
                val = canon[lang][cls]
                if not isinstance(val, str) or not val:
                    errs.append("CANONICAL[%r][%r]=%r：空值会把全篇该标点整段删掉且不报错"
                                % (lang, cls, val))
                elif cls == "ellipsis":
                    if not _legal_ellipsis_shape(val):
                        errs.append("CANONICAL[%r][%r]=%s：省略号目标形必须是单码点，或同一码点"
                                    "(U+002E/U+2026) 重复 2..%d 次"
                                    % (lang, cls, _ig_cpn(val), ELLIPSIS_MULTI_MAX))
                elif len(val) != 1:
                    errs.append("CANONICAL[%r][%r]=%s：这一类只能是一枚码点"
                                % (lang, cls, _ig_cpn(val)))
    for lang in sorted(forbidden):
        cells = forbidden[lang] or ()
        if lang not in canon or not isinstance(canon.get(lang), dict):
            errs.append("BUILTIN_TARGET_FORBIDDEN 点名 %r，但 CANONICAL 里没有这个语项——禁令成了"
                        "装饰（整条删掉该语会让它的所有检查静默失效，那不是本禁项的意思）"
                        % (lang,))
        for cls in cells:
            if cls in (canon.get(lang) or {}):
                errs.append("CANONICAL[%r][%r] 又出现了：这一格已由 FIX-1 认定「内置无权拍板」"
                            "（出处写在本文件注释与 punct-registry-schema.md）。内置默认形是"
                            "伪锁定源：被 scan 当标尺已经勉强，被 fix 当目标形就是工具替用户拍板"
                            "——实测反向归一（泰文官方合法的三个 U+002E 被内置 U+2026 判成错形"
                            "再改写回去，与规范方向相反）" % (lang, cls))
            if cls not in CANONICAL_CLASS_KEYS:
                errs.append("BUILTIN_TARGET_FORBIDDEN[%r] 的 %r 不是已知码点类" % (lang, cls))
    _fix_not_gated = set(FIX_TARGET_CLASSES) - set(CONFIG_GATED_CHECKS)
    if _fix_not_gated:
        errs.append("FIX_TARGET_CLASSES 含 %s，不在 CONFIG_GATED_CHECKS 里：这类没有「缺类即 "
                    "PARTIAL」的诚实约束兜底，可写类必须同受管辖"
                    % ",".join(sorted(_fix_not_gated)))
    _fix_unknown = set(FIX_TARGET_CLASSES) - set(CANONICAL_CLASS_KEYS)
    if _fix_unknown:
        errs.append("FIX_TARGET_CLASSES 含未知类名 %s" % ",".join(sorted(_fix_unknown)))
    if sovereign is None:
        sov, _sov_err = _sovereign_tables()
        if _sov_err:
            errs.append(_sov_err)
        sovereign = sov
    if sovereign:
        sk = sovereign.get("SLOT_KINDS") or {}
        sp = set(sovereign.get("SLOT_PATHS") or ())
        npol = tuple(sovereign.get("NBSP_POLICIES") or ())
        # 本文件把 ellipsis 当**码点类**（CANONICAL_CLASS_KEYS），制式槽表里刻意不含它；主权方
        # 的 SLOT_* 把六个槽一起数。所以对账口径 = 「主权表去掉 ellipsis 后与本文件逐字相等」。
        if {k: v for k, v in sk.items() if k != "ellipsis"} != REGISTRY_SLOT_KINDS:
            errs.append("REGISTRY_SLOT_KINDS 与 schema 主权方 SLOT_KINDS 不一致：本文件=%s "
                        "主权=%s" % (sorted(REGISTRY_SLOT_KINDS),
                                     sorted(k for k in sk if k != "ellipsis")))
        if set(REGISTRY_SLOT_PATHS) != (sp - {"ellipsis"}):
            errs.append("REGISTRY_SLOT_PATHS 与主权方 SLOT_PATHS 不一致：对称差=%s"
                        % sorted(set(REGISTRY_SLOT_PATHS) ^ (sp - {"ellipsis"})))
        if npol and npol != NBSP_POLICIES:
            errs.append("NBSP_POLICIES 与主权方不一致：本文件=%s 主权=%s"
                        % (",".join(NBSP_POLICIES), ",".join(npol)))
        for cls in FIX_TARGET_CLASSES:
            if cls in sk:
                if sk.get(cls) != "form" or cls not in REGISTRY_DECIDABLE_CLASSES:
                    errs.append("可写类 %r 在主权表里是 kind=%r 槽（本文件认作可 decide 通道="
                                "%s）：decide 写出来的形状与写入侧要的值对不上"
                                % (cls, sk.get(cls), ",".join(REGISTRY_DECIDABLE_CLASSES)))
            elif cls in REGISTRY_HAND_ONLY_CLASSES:
                continue      # 手写通道：命令文本由 [FILL] / [NOT DECIDED] 按通道分开给
            else:
                errs.append("可写类 %r 既不在主权表 SLOT_KINDS 里，也不在手写键位清单"
                            "（REGISTRY_HAND_ONLY_CLASSES=%s）里：它没有登记通道，等于逼用户"
                            "去登记一个不存在的位置"
                            % (cls, ",".join(REGISTRY_HAND_ONLY_CLASSES)))
        _both = set(REGISTRY_HAND_ONLY_CLASSES) & set(sk)
        if _both:
            errs.append("通道清单重叠 %s：同一个类既能 decide 又只能手写，用户不知道该跑哪条"
                        % ",".join(sorted(_both)))
        if set(REGISTRY_DECIDABLE_CLASSES) - set(sk):
            errs.append("REGISTRY_DECIDABLE_CLASSES 点名 %s，但主权表里没有这个槽：那条"
                        " `--decide` 命令不可执行"
                        % ",".join(sorted(set(REGISTRY_DECIDABLE_CLASSES) - set(sk))))
    return " || ".join(errs) if errs else None


_CANONICAL_INTEGRITY_ERR = canonical_integrity_guard()
if _CANONICAL_INTEGRITY_ERR:
    raise ValueError("CANONICAL integrity guard (FIX-1): %s" % _CANONICAL_INTEGRITY_ERR)


def registry_target_for(lang_code, cls):
    """该码点类的**写入目标形**：只可能是项目登记表拍板过的值，否则 None。

    FIX-1 的结构性防线（与 BUILTIN_TARGET_FORBIDDEN 配套）：CANONICAL_OVERLAY 由
    load_canonical_overlay 填充，而它只收 status=="decided" 且带 basis 的条目——所以这里返回
    的东西就是「用户拍过板的形」，返回 None 就是「没拍板」。刻意不看 get_lang_canonical()：
    那个函数是「比对用配置」，内置值与登记值合并在一起，拿它当写入依据就等于让内置值混进
    写盘路径（泰文那一格正是这样把官方合法形改成非法形的）。
    """
    _ov, _key = _overlay_for(lang_code)
    if _ov:
        _v = _ov.get(cls)
        if _v:
            return _v
    return None


def fix_write_gate_blockages(stats):
    """fix 模式写入闸门的清单：本轮范围内的语向 x 可写类，哪些没有项目拍板过的目标形。

    只对本轮真进入比对的语向说话（stats["langs_seen"]），与 [NOT LOCKED] 同一口径；没参扫的
    语向由 scan 那边的 NO CANONICAL / NO LANG_MAP 点名，不在这里凑数。
    """
    blocked = []
    for lang in sorted(stats.get("langs_seen") or ()):
        for cls in FIX_TARGET_CLASSES:
            if registry_target_for(lang, cls):
                continue
            _c = get_lang_canonical(lang) or {}
            blocked.append((lang, cls, _c.get(cls), _registry_key_for(lang)))
    return blocked

# Full-width / half-width ASCII punctuation ranges
FULLWIDTH_RANGE = re.compile(u"[\uff01-\uff5e]")
HALFWIDTH_KATAKANA = re.compile(u"[\uff65-\uff9f]")


def _cp_note(s):
    """ASCII-safe codepoint notation for reports (Windows console + no-literal rule).

    Single char -> 'U+0E33'; multi-char containing non-ASCII -> 'U+0E4D+U+0E32' (a
    literal combining sequence must never be written into a report an agent can
    copy-paste); pure-ASCII multi-char ('...') keeps the previous repr() rendering so
    existing report text does not drift."""
    if len(s) == 1:
        return "U+%04X" % ord(s)
    if any(ord(c) > 127 for c in s):
        return "+".join("U+%04X" % ord(c) for c in s)
    return repr(s)


def collapse_thai_sara_am(text):
    """Rewrite every decomposed SARA AM pair (ALL orders in the table) into precomposed
    U+0E33.  Single left-to-right pass, therefore IDEMPOTENT: the replacement char is
    not one of the two members and unpaired leftovers can never form a new pair, so
    collapse(collapse(x)) == collapse(x) for any x.  Uses NO normalization (Rule #1).
    Everything else -- lone U+0E4D, U+0E4D + tone mark + U+0E32, lone U+0E32, the
    precomposed U+0E33 -- is returned unchanged (no scope creep)."""
    if not text or not any(p in text for p in _THAI_SARA_AM_PAIRS):
        return text
    out, i, n = [], 0, len(text)
    while i < n:
        pair = text[i:i + 2]
        if pair in _THAI_SARA_AM_PAIRS:
            out.append(THAI_SARA_AM)
            i += 2
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def load_yaml(path):
    """Load YAML without hard dependency at module level."""
    try:
        import yaml
    except ImportError:
        sys.exit("[ERROR] PyYAML required: pip install pyyaml")
    with io.open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_db(db_path):
    """Resolve termdb path (file or directory) to list of entries."""
    entries = []
    if os.path.isdir(db_path):
        names = sorted(n for n in os.listdir(db_path)
                       if (n == "termdb.yaml" or n.startswith("termdb-"))
                       and n.endswith(".yaml"))
        if not names:
            sys.exit("[ERROR] No termdb.yaml / termdb-*.yaml in: %s" % db_path)
        for n in names:
            data = load_yaml(os.path.join(db_path, n))
            if data is None:
                continue  # comments-only/empty shard (termdb_init init product): VALID, 0 entries
            if not isinstance(data, list):
                sys.exit("[ERROR] termdb format error: top level of %s should be a list "
                         "(got %s); an empty library may be comments-only or [], not a mapping"
                         % (n, type(data).__name__))
            entries.extend(data)
    else:
        if not os.path.isfile(db_path):
            sys.exit("[ERROR] termdb not found: %s" % db_path)
        data = load_yaml(db_path)
        if data is None:
            return []  # freshly generated comments-only skeleton: VALID empty, same verdict as termdb_init check
        if not isinstance(data, list):
            sys.exit("[ERROR] termdb format error: top level should be a list (got %s)"
                     % type(data).__name__)
        entries = data
    return entries


def get_lang_canonical(lang_code):
    """Canonical config for a language code: EXACT key, or exact bridge-table mapping of a
    termdb short code to a locale key. NO prefix guessing - a code that does not resolve
    returns None and callers must count it as UNVALIDATED (never as clean).
    es419 -> es_419 (absent from CANONICAL) -> None; zhtw -> zh_TW -> config; zh-TW -> None."""
    base = None
    if lang_code in CANONICAL:
        base = CANONICAL[lang_code]
    else:
        mapped = norm_lang(lang_code)
        if mapped != lang_code and mapped in CANONICAL:
            base = CANONICAL[mapped]
    overlay, _key = _overlay_for(lang_code)
    _slots = registry_locked_for(lang_code)
    _enulled = registry_explicit_null_classes(lang_code)
    if base is None and overlay is None and not _slots and not _enulled:
        return None
    if not overlay and not _slots and not _enulled:
        # 项目没拍板就原样交内置对象本体：selftest 的 `is CANONICAL[...]` 同一性断言
        # （_strict 那五条）依赖这一点，不许因注入层而退化。
        return base
    merged = dict(base or {})
    merged.update(overlay or {})   # 只拍板了制式键时 overlay 是 None，不得拿 None 去 update
    # 卡点 5：项目**明写 null** 的那一格，不管内置表或 overlay 里有谁，一律不当标尺。pop 之后
    # canonical_missing_classes 自然把它算进 PARTIAL CLASSES -> rc=4（红着问），
    # check_form_codepoints 的 `if _ell_target:` 也就再也打不出 expected=U+2026 这种伪拍板行。
    # 只动 merged（副本）——绝不 pop 内置 CANONICAL 本体，那会污染其他语向与同一性断言。
    for _c in _enulled:
        merged.pop(_c, None)
    return merged


def check_registry_slots(text, lang, locked):
    """已拍板制式槽的**严格**比对（约束 3：已拍板就按登记形比，没拍板就不查）。

    只吃 locked（唯一来源是项目 punct_registry.json）。locked 里没有的槽就不查——回退去猜
    内置 CANONICAL/PROFILES 的默认引号形、默认破折号形，就是「工具替用户拍了板」，而内置
    默认形按档案纪律属伪锁定源。未锁定的处置在 not_locked_lines()（[NOT LOCKED]）。
    """
    issues = []
    if not locked:
        return issues

    # --- Quotes: 登记过的形是唯一合法形（内置 QUOTE_VARIANTS 在此第一次真被消费）---
    allow_q = set()
    for sub in ("quotes.outer", "quotes.inner"):
        allow_q.update(locked.get(sub) or ())
    if allow_q:
        _allow_note = " ".join("U+%04X" % ord(c) for c in sorted(allow_q))
        _first = sorted(allow_q)[0]
        _slots = ",".join(sorted(k for k in locked if k.startswith("quotes.")))
        for ch in QUOTE_VARIANTS:
            if ch in allow_q or ch not in text:
                continue
            for pos, c in enumerate(text):
                if c == ch:
                    issues.append((
                        "quote_not_in_registered_form", ch, _first, pos,
                        "U+%04X is not among the registered quote forms [%s] for %s "
                        "(locked slots: %s); this scanner does NOT fall back to the builtin "
                        "default quote form" % (ord(ch), _allow_note, lang, _slots)))

    # --- Dashes: 允许形集合（探测面故意不含 U+002D，见 DASH_PROBE_CODEPOINTS 注）---
    allowed_d = locked.get("dashes")
    if allowed_d:
        dset = set(allowed_d)
        _dnote = " ".join("U+%04X" % ord(c) for c in sorted(dset))
        _dfirst = sorted(dset)[0]
        for ch in DASH_PROBE_CODEPOINTS:
            if ch in dset or ch not in text:
                continue
            for pos, c in enumerate(text):
                if c == ch:
                    issues.append((
                        "dash_not_in_registered_set", ch, _dfirst, pos,
                        "U+%04X is not in dashes=[%s] registered for %s" % (ord(ch), _dnote, lang)))

    # --- spacing.before_high_punct: 高标点前的制式空格必须逐码点相等 ---
    form = locked.get("spacing.before_high_punct")
    if form:
        for i, ch in enumerate(text):
            if ch not in HIGH_PUNCT_CHARS or i == 0:
                continue
            prev = text[i - 1]
            if form == "none":
                if prev in SPACE_VARIANTS:
                    issues.append((
                        "spacing_before_high_punct_unregistered", prev, " ", i - 1,
                        "spacing.before_high_punct is registered as \"none\" for %s, but a "
                        "U+%04X precedes U+%04X" % (lang, ord(prev), ord(ch))))
                continue
            if prev == form:
                continue
            if prev in SPACE_VARIANTS:
                issues.append((
                    "spacing_before_high_punct_mismatch", prev, form, i - 1,
                    "U+%04X before U+%04X, registered spacing is U+%04X for %s"
                    % (ord(prev), ord(ch), ord(form), lang)))
            elif prev == "\u3000":
                issues.append((
                    "spacing_before_high_punct_mismatch", prev, form, i - 1,
                    "ideographic space before U+%04X, registered spacing is U+%04X for %s"
                    % (ord(ch), ord(form), lang)))
            else:
                issues.append((
                    "spacing_before_high_punct_missing", "", form, i,
                    "no space before U+%04X, registered spacing is U+%04X for %s"
                    % (ord(ch), ord(form), lang)))

    # --- spacing.nbsp_policy: 枚举形→允许的空白种类集合（as_is = 有意不锁，不查）---
    pol = locked.get("spacing.nbsp_policy")
    if pol:
        allowed_pol = NBSP_POLICY_ALLOWED.get(pol)
        if allowed_pol is not None:
            okset = set(allowed_pol)
            _pnote = " ".join("U+%04X" % ord(c) for c in sorted(okset))
            for ch in NBSP_VARIANTS:
                if ch in okset or ch not in text:
                    continue
                for pos, c in enumerate(text):
                    if c == ch:
                        issues.append((
                            "nbsp_policy_violation", ch, sorted(okset)[0], pos,
                            "U+%04X violates spacing.nbsp_policy=%s (allows [%s]) for %s"
                            % (ord(ch), pol, _pnote, lang)))
    return issues


def check_form_codepoints(text, lang, canonical):
    """
    Check a single word form against its language's canonical codepoints.
    Returns list of (issue_description, found_char, expected_char, position).
    Health Rule #1: codepoint-precise, NO normalization.
    """
    issues = []
    if canonical is None:
        return issues

    # --- Apostrophe check ---
    expected_apos = canonical.get("apostrophe")
    if expected_apos:
        for ch in APOSTROPHE_VARIANTS:
            if ch == expected_apos:
                continue
            if ch in text:
                for pos, c in enumerate(text):
                    if c == ch:
                        issues.append((
                            "apostrophe_mismatch",
                            ch, expected_apos, pos,
                            "U+%04X found, canonical is U+%04X for %s"
                            % (ord(ch), ord(expected_apos), lang)
                        ))

    # --- Ellipsis check：由**目标形**驱动，两个方向都能报（FIX-1 2026-10-06）---
    # 旧版把目标形硬编成 "\u2026" 字面量，于是内置表在省略号这一类上只会单向推向 U+2026：
    # 官方规定泰文用三个 U+002E，旧判据却把合法的 "..." 判成错形（并把 "…" 供成正确形），
    # 与 fix 侧同一枚字面量再把它写回文件——判与写同向，反向归一因此可以一声不响地发生。
    # 现在按 canonical 里的实际目标形判，且**反方向**（登记成三点时 "…" 才算错形）也真能报；
    # 没有目标形（内置 th 格已摘、项目又未拍板）就**不判**，由 canonical_missing_classes 把它
    # 算进 PARTIAL CLASSES -> rc=4：宁可红着问，不许拿内置形冒充拍板依据。
    _ell_target = canonical.get("ellipsis")
    if _ell_target:
        if "..." in text and "..." not in _ell_target:
            issues.append((
                "ellipsis_three_dots",
                "...", _ell_target, text.find("..."),
                "Three dots (U+002E x3) found, target ellipsis is %s for %s"
                % (_cp_note(_ell_target), lang)
            ))
        if "\u2026" in text and "\u2026" not in _ell_target:
            issues.append((
                "ellipsis_single_char",
                "\u2026", _ell_target, text.find("\u2026"),
                "U+2026 found, target ellipsis is %s for %s"
                % (_cp_note(_ell_target), lang)
            ))
        # 目标形是「同一枚码点重复 N 次」（N>=2，例：U+2026.2 = 中韩登记形）时，文本里只有
        # 孤立一枚也算错形——旧判据看不见这一类，因为它只认 "..." vs "\u2026" 两个常量。
        if len(_ell_target) >= 2 and _ell_target[0] in text \
                and _ell_target not in text and ord(_ell_target[0]) == 0x2026:
            issues.append((
                "ellipsis_run_length",
                _ell_target[0], _ell_target, text.find(_ell_target[0]),
                "Single U+2026 found, target ellipsis is %s for %s"
                % (_cp_note(_ell_target), lang)
            ))

    # --- Thai SARA AM decomposition check (BOTH orders, T2 2026-10-05) ---
    # Every occurrence of every listed order is reported (step-1 scan, so one word
    # form holding both orders yields 2 issues) -- strictly MORE detection than the
    # old forward-only net, which returned 0 issues for the reverse order.
    if lang == "th":
        for _seq in THAI_SARA_AM_DECOMPOSED_FORMS:
            _i = text.find(_seq)
            while _i != -1:
                issues.append((
                    "thai_sara_am_decomposed",
                    _seq, THAI_SARA_AM, _i,
                    "Decomposed SARA AM (%s) found, canonical is U+0E33"
                    % "+".join("U+%04X" % ord(c) for c in _seq)
                ))
                _i = text.find(_seq, _i + 1)

    # --- NBSP variants check (only flag non-canonical NBSP) ---
    expected_nbsp = canonical.get("nbsp")
    if expected_nbsp:
        for ch in NBSP_VARIANTS:
            if ch == expected_nbsp:
                continue
            if ch in text:
                for pos, c in enumerate(text):
                    if c == ch:
                        issues.append((
                            "nbsp_variant",
                            ch, expected_nbsp, pos,
                            "U+%04X found, canonical NBSP is U+%04X for %s"
                            % (ord(ch), ord(expected_nbsp), lang)
                        ))

    # --- Full-width punctuation in non-CJK languages ---
    if not canonical.get("cjk", lang in ("ja", "zh_TW", "ko")):
        fw = FULLWIDTH_RANGE.findall(text)
        for ch in fw:
            issues.append((
                "fullwidth_in_non_cjk",
                ch, chr(ord(ch) - 0xFEE0), text.index(ch),
                "Full-width U+%04X in non-CJK language %s" % (ord(ch), lang)
            ))

    # --- U3 制式键位：引号 / 破折号 / 制式空格（只由项目登记表驱动的严格比对）---
    # 旧版这里根本没有任何引号/破折号/空格检查（QUOTE_VARIANTS / DASH_VARIANTS 是无消费者
    # 常量，实测报告 R8 的 S1），所以“去查登记表”这句对它们不可执行。现在能查了。
    issues.extend(check_registry_slots(text, lang, registry_locked_for(lang)))

    return issues


def scan_termdb(entries, langs_filter=None):
    """
    Scan termdb entries for codepoint mismatches (M9 lightweight validation).
    Returns (results, stats) where results is list of dicts and stats tracks counts.
    Health Rule #6: skipped items are counted.
    """
    if langs_filter and [x.strip() for x in langs_filter] == ["all"]:
        # Explicit full coverage: every language present in the db, minus the ones that are
        # deliberately suspended. Without this, a project with 9 languages silently checks 6.
        seen = set()
        for e in entries:
            for src in ("forms", "inflections"):
                seen.update((e.get(src) or {}).keys())
        langs_to_check = {c for c in seen if norm_lang(c) not in _susp_norm()}
    else:
        langs_to_check = set(langs_filter) if langs_filter else set(ACTIVE_LANGS)
    results = []
    stats = {
        "entries_total": len(entries),
        "entries_scanned": 0,
        "entries_skipped_suspended": 0,
        "entries_skipped_no_forms": 0,
        "entries_skipped_uncovered": 0,
        "entries_skipped_unregistered": 0,
        "uncovered_langs": collections.Counter(),
        "unregistered_langs": collections.Counter(),
        # 语言 -> 会被静默跳过的配置依赖类。check_form_codepoints 逐键取值，键缺即跳过，
        # 所以"半登记"的语向同样是覆盖缺口（R2 C3），不是通过。
        "partial_class_langs": {},
        # 本轮真进入比对的语言码（包含只拍板了制式键的语言）——[NOT LOCKED] 只对这些说话，
        # 不然会拿一堆根本没参扫的语言凑成假缺口。
        "langs_seen": set(),
        "forms_checked": 0,
        "forms_clean": 0,
        "forms_with_issues": 0,
        "issues_total": 0,
        "by_lang": collections.Counter(),
        "by_class": collections.Counter(),
        "skipped_langs": collections.Counter(),
    }

    for e in entries:
        eid = e.get("id", "?")
        status = e.get("status", "?")
        forms = e.get("forms") or {}
        inflections = e.get("inflections") or {}

        if not forms and not inflections:
            stats["entries_skipped_no_forms"] += 1
            continue

        stats["entries_scanned"] += 1
        entry_has_issue = False

        for src_name, src_dict in [("forms", forms), ("inflections", inflections)]:
            for lang, fs in src_dict.items():
                # Check if this language is in our filter
                # Normalize lang code for matching (pt_BR, ko, th etc.)
                # P2-4: EXACT whole-name matching only (bridge table above). Prefix matching
                # used to let es419 inherit the es table and let odd spellings hit nothing.
                lang_norm = norm_lang(lang)
                lang_matches = any(lang_norm == norm_lang(lf) for lf in langs_to_check)

                if not lang_matches:
                    # Health Rule #6: count skips, and name them. A language that is neither active
                    # nor deliberately suspended is a coverage hole, not a pass.
                    if lang_norm in _susp_norm():
                        stats["entries_skipped_suspended"] += 1
                    else:
                        stats["entries_skipped_uncovered"] += 1
                        stats["uncovered_langs"][lang] += 1
                    stats["skipped_langs"][lang] += 1
                    continue

                canonical = get_lang_canonical(lang)
                if canonical is None:
                    # No canonical config = cannot be probed. Passing None down used to return an
                    # empty issue list, i.e. a silent "zero mismatches" for that language.
                    stats["entries_skipped_unregistered"] += 1
                    stats["unregistered_langs"][lang] += 1
                    stats["skipped_langs"][lang] += 1
                    continue
                _missing = canonical_missing_classes(lang, canonical)
                if _missing:
                    # 有配置但缺类：这一类检查对本语言根本没跑，必须点名（Health Rule #6）。
                    stats["partial_class_langs"][lang] = _missing
                stats["langs_seen"].add(lang)   # 进入过比对面：[NOT LOCKED] 的口径就建立在这上
                if not isinstance(fs, list):
                    continue

                for f in fs:
                    text = f["text"] if isinstance(f, dict) else f
                    if not text:
                        continue
                    stats["forms_checked"] += 1
                    issues = check_form_codepoints(text, lang, canonical)
                    if issues:
                        entry_has_issue = True
                        stats["forms_with_issues"] += 1
                        stats["by_lang"][lang] += len(issues)
                        for iss in issues:
                            stats["by_class"][iss[0]] += 1
                            stats["issues_total"] += 1
                        results.append({
                            "id": eid,
                            "status": status,
                            "lang": lang,
                            "source": src_name,
                            "text": text,
                            "issues": [(i[0], _cp_note(i[1]), _cp_note(i[2]),
                                        i[4]) for i in issues],
                        })
                    else:
                        stats["forms_clean"] += 1

    return results, stats


def fix_termdb_file(db_path, langs_filter=None, apply=False,
                    backup_dir=None, audit_path=None, keep=None,
                    no_tmp=False, safewrite_dir=None):
    """
    Fix termdb file: replace non-canonical codepoints in registered forms.
    Health Rule #7: write-guard delegated to the shared safewrite module
    (backup keep-N + atomic write + readback + AUTO-rollback + audit line).
    Only operates on the termdb registration layer (Health Rule #3).
    Returns (changes_made, backup_path).
    """
    entries = resolve_db(db_path)
    results, stats = scan_termdb(entries, langs_filter)

    # FIX-1 写入闸门（**放在 `if not results` 之前**）：本轮范围内每一个「语向 x 可写类」都
    # 必须有项目拍板过的目标形，没有就把整轮 fix 判死。顺序很重要：旧版先 `if not results:
    # return []`，于是「本轮恰好没有待改行」会被打印成一句 "No changes needed."（rc=0），把
    # 「目标形根本没拍板」伪装成「干净」——正是本任务要消灭的那种静默。
    del FIX_BLOCKED_TARGETS[:]
    FIX_BLOCKED_TARGETS.extend(fix_write_gate_blockages(stats))

    if not results and not FIX_BLOCKED_TARGETS:
        return [], None

    # Read the raw file in BINARY to detect BOM / line-ending form, so the
    # re-encode via safewrite.encode_norm is byte-faithful (LF stays LF, BOM
    # stays BOM).  Newlines normalized to \n for the replacement work below.
    with open(db_path, "rb") as f:
        raw_bytes = f.read()
    bom = raw_bytes.startswith(b"\xef\xbb\xbf")
    crlf = b"\r\n" in raw_bytes
    raw_content = raw_bytes.decode("utf-8-sig").replace("\r\n", "\n")

    changes = []

    # Build replacement map per language
    for r in results:
        lang = r["lang"]
        canonical = get_lang_canonical(lang)
        if not canonical:
            continue
        old_text = r["text"]
        new_text = old_text

        # 目标形**只认项目登记表**（FIX-1）：下面两类会真把字符写进 termdb，所以不许吃
        # canonical.get(...) 里的内置默认值——那是伪锁定源（旧版正是拿内置 "\u2026" 把泰文官方
        # 合法的 "..." 归一成非法形，判据与改写共用同一枚硬编字面量，方向与规范相反）。
        # 上面的闸门已经把没拍板的语向整轮拦下，这里再取一次登记形：**方向由用户拍板决定，
        # 不由工具决定**。SARA AM 那一段保持不动（它由双向码点表驱动，不是内置默认形）。
        expected_apos = registry_target_for(lang, "apostrophe")
        if expected_apos:
            for ch in APOSTROPHE_VARIANTS:
                if ch != expected_apos and ch in new_text:
                    new_text = new_text.replace(ch, expected_apos)

        # Apply ellipsis fix（双向：拍板三点就把单枚 "…" 拉回三点；拍板单字符就把三点压成一枚；
        # 拍板重复形 U+2026.2 时三点被拉长，而已经写成两点形的不会被再动一次——幂等）
        _ell_target = registry_target_for(lang, "ellipsis")
        if _ell_target:
            if "..." in new_text and "..." not in _ell_target:
                new_text = new_text.replace("...", _ell_target)
            if "\u2026" in new_text and "\u2026" not in _ell_target:
                new_text = new_text.replace("\u2026", _ell_target)

        # Apply Thai SARA AM fix (both orders -> precomposed U+0E33, idempotent; the
        # fixer and the detector share one table, so "fixed" always means "the
        # detector itself re-reports zero for that form").
        if lang == "th":
            new_text = collapse_thai_sara_am(new_text)

        if new_text != old_text:
            # Do the replacement in raw content (only in forms context)
            # Use the exact old text string for replacement
            if old_text in raw_content:
                raw_content = raw_content.replace(old_text, new_text, 1)
                changes.append({
                    "id": r["id"],
                    "lang": lang,
                    "old": old_text,
                    "new": new_text,
                    "old_codepoints": " ".join("U+%04X" % ord(c) for c in old_text
                                              if ord(c) > 127),
                    "new_codepoints": " ".join("U+%04X" % ord(c) for c in new_text
                                              if ord(c) > 127),
                })

    if FIX_BLOCKED_TARGETS:
        # 闸门生效：**一个字节都不写**（不是"少改几处"地半写）。safewrite 分支整轮跳过，所以
        # 备份目录里也不会多出半份快照；候选改写只作为现场返回给 main() 打印，rc=6。
        return changes, None

    if not changes:
        return [], None

    if not apply:
        # Dry-run: just report what would change
        return changes, None

    # Health Rule #7: backup + atomic write + readback + AUTO-rollback + audit,
    # all provided by the shared safewrite module (unified write-guard).
    # backup_dir/audit_path default to <root>/AGENTS/artifacts/_safewrite_backup
    # and _safewrite_audit.jsonl (never game/, never the project root); override
    # via CLI --backup/--audit or env RVT_BACKUP_DIR/RVT_AUDIT_FILE.
    safewrite = _load_safewrite(safewrite_dir)
    if keep is None:
        keep = safewrite.DEFAULT_KEEP
    data = safewrite.encode_norm(raw_content, bom, crlf)
    res = safewrite.safe_write(
        db_path, data, backup_dir=backup_dir, audit_path=audit_path,
        keep=keep, no_tmp=no_tmp,
        meta={"tool": "punct_guard.fix", "changes": len(changes),
              "bom": bom, "crlf": crlf})
    if not res["ok"]:
        # safewrite already AUTO-rolled back from backup on any failure.
        sys.stderr.write(
            "[FATAL] Safe write failed (status=%s reason=%s). "
            "Auto-rolled back=%s. Backup at: %s\n"
            % (res["status"], res["reason"] or "-", res["rolled_back"],
               res["backup"] or "NONE"))
        sys.exit(1)

    return changes, res["backup"]


# ---------------------------------------------------------------------------
# Selftest (Health Rule #5)
# ---------------------------------------------------------------------------
SELFTEST_SAMPLES = {
    "fr_curly_expected": {
        "lang": "fr",
        "text": "borne d\u2019arcade",  # Already correct (U+2019)
        "expect_issues": 0,
    },
    "fr_straight_wrong": {
        "lang": "fr",
        "text": "borne d\u0027arcade",  # Wrong for French (U+0027)
        "expect_issues": 1,
    },
    "en_straight_correct": {
        "lang": "en",
        "text": "Chaosheng's Father",  # Correct for English (U+0027)
        "expect_issues": 0,
    },
    "en_curly_wrong": {
        "lang": "en",
        "text": "Chaosheng\u2019s Father",  # Wrong for English
        "expect_issues": 1,
    },
    "prefix_containment": {
        "lang": "fr",
        "text": "Pr\u00e9lude d\u0027\u00e9t\u00e9",  # U+0027 in French
        "expect_issues": 1,
    },
    "thai_decomposed": {
        "lang": "th",
        # Build with chr() to avoid NFC normalization during file write
        "text": chr(0x0e19)+chr(0x0e4d)+chr(0x0e32)+chr(0x0e40)+chr(0x0e1e)+chr(0x0e34)+chr(0x0e48)+chr(0x0e19),
        "expect_issues": 1,
    },
    "thai_decomposed_reverse": {
        # T2 real miss: the REVERSE separated order (SARA AA first, NIKHAHIT last).
        # NFC/NFD/NFKC/NFKD pass it through unchanged (measured); the old one-order
        # net reported 0 issues for it.  Must be 1.
        "lang": "th",
        "text": chr(0x0e19)+chr(0x0e32)+chr(0x0e4d)+chr(0x0e40)+chr(0x0e1e)+chr(0x0e34)+chr(0x0e48)+chr(0x0e19),
        "expect_issues": 1,
    },
    "thai_precomposed_clean": {
        # Negative control: a correctly precomposed U+0E33 form must yield 0 issues,
        # proving the widened net is not "any Thai mark is red".
        "lang": "th",
        "text": chr(0x0e19)+chr(0x0e33)+chr(0x0e40)+chr(0x0e1e)+chr(0x0e34)+chr(0x0e48)+chr(0x0e19),
        "expect_issues": 0,
    },
    "th_ellipsis_target_undecided": {
        # FIX-1（2026-10-06）：内置 CANONICAL["th"] 的省略号格已摘（官方定三个 U+002E，旧内置值
        # 是 U+2026，方向相反）。这条样本锁的**不是**「三点合法」，而是「没有目标形就没有判断」：
        # 同一段文本里两种写法都不许被打红——真校验与否由 PARTIAL CLASSES(rc=4) 说，不由这里说。
        "lang": "th",
        "text": chr(0x0e44) + "..." + chr(0x0e1a) + chr(0x2026),
        "expect_issues": 0,
    },
    "en_three_dots_still_flagged": {
        # 反向假对照（同一条 FIX-1）：目标形还在内置表里的语向，判据必须**照旧**工作——摘格只
        # 打在 th 那一格上，不许把 en/fr/es/pt_BR/ko 一起弄瞎（那会把真缺陷换成一片假绿）。
        "lang": "en",
        "text": "wait... nothing changed",
        "expect_issues": 1,
    },
    "clean_no_issue": {
        "lang": "ko",
        "text": "\ud63c\uce74\uafb8",  # 혼카쿠 - clean Hangul
        "expect_issues": 0,
    },
    "fullwidth_in_latin": {
        "lang": "es",
        "text": "arcade\uff01",  # full-width exclamation in Spanish
        "expect_issues": 1,
    },
}


def selftest():
    """
    Selftest: prove detection capability before trusting zero-hit reports.
    Health Rule #5: 'zero mismatches' must be preceded by proof of detection.
    """
    print("=== punct_guard.py selftest ===")
    print("    (Built-in samples, no project files needed)")
    print()
    bad = 0
    for name, sample in sorted(SELFTEST_SAMPLES.items()):
        canonical = get_lang_canonical(sample["lang"])
        issues = check_form_codepoints(sample["text"], sample["lang"], canonical)
        ok = len(issues) == sample["expect_issues"]
        status = "PASS" if ok else "FAIL"
        if not ok:
            bad += 1
        print("  [%s] %-30s lang=%-5s issues=%d (expected %d)"
              % (status, name, sample["lang"], len(issues),
                 sample["expect_issues"]))
        if not ok and issues:
            for iss in issues:
                print("        -> %s" % iss[4])

    # Sentinel: a language outside scope must be counted as an explicit skip, never as clean.
    _s1 = scan_termdb([{"id": "s1", "zh": "x", "forms": {"xx_NOPE": [{"text": "a\u2019b"}]}}])
    _st1 = _s1[1]
    _ok1 = (_st1.get("forms_checked", -1) == 0 and _st1.get("entries_skipped_uncovered", -1) == 1
            and "xx_NOPE" in _st1.get("uncovered_langs", {}))
    print("  [%s] %-30s uncovered lang -> skipped-uncovered %s, forms_checked %s"
          % ("PASS" if _ok1 else "FAIL", "uncovered_lang_sentinel",
             _st1.get("entries_skipped_uncovered"), _st1.get("forms_checked")))
    if not _ok1:
        bad += 1
    _s2 = scan_termdb([{"id": "s2", "zh": "x", "forms": {"xx_NOPE": [{"text": "a\u2019b"}]}}],
                      langs_filter=["all"])
    _st2 = _s2[1]
    _ok2 = (_st2.get("forms_checked", -1) == 0
            and _st2.get("entries_skipped_unregistered", -1) == 1)
    print("  [%s] %-30s --langs all reaches canonical guard (unregistered %s)"
          % ("PASS" if _ok2 else "FAIL", "langs_all_sentinel",
             _st2.get("entries_skipped_unregistered")))
    if not _ok2:
        bad += 1

    # Sentinel: language-code lookup is EXACT - no prefix guessing, both failure modes loud.
    _strict = [
        ("zhtw", get_lang_canonical("zhtw") is CANONICAL.get("zh_TW"), "short code -> zh_TW via lang_map"),
        ("es419", get_lang_canonical("es419") is None, "es419 must NOT inherit the es table"),
        ("zh-TW", get_lang_canonical("zh-TW") is None, "hyphen form is a mismatch, not a hit"),
        ("pt", get_lang_canonical("pt") is CANONICAL.get("pt_BR"), "pt -> pt_BR via lang_map"),
        ("xx_NOPE", get_lang_canonical("xx_NOPE") is None, "unknown code -> None"),
    ]
    print("  --- strict language-code lookup (no prefix matching) ---")
    for _code, _ok, _why in _strict:
        print("  [%s] get_lang_canonical(%-8s) %s" % ("PASS" if _ok else "FAIL", _code, _why))
        bad += 0 if _ok else 1
    print()

    # Prefix containment assertion (M3 requirement)
    print()
    print("  --- Prefix containment assertion ---")
    # A form that is a prefix of another must still be individually checkable
    short_form = "d\u0027\u00e9t\u00e9"   # d'été with straight apostrophe
    long_form = "Pr\u00e9lude d\u0027\u00e9t\u00e9"  # Prélude d'été
    c = get_lang_canonical("fr")
    short_issues = check_form_codepoints(short_form, "fr", c)
    long_issues = check_form_codepoints(long_form, "fr", c)
    prefix_ok = (len(short_issues) >= 1 and len(long_issues) >= 1
                 and short_form in long_form)
    print("  [%s] prefix_containment: short=%d issues, long=%d issues, "
          "short_in_long=%s"
          % ("PASS" if prefix_ok else "FAIL", len(short_issues),
             len(long_issues), short_form in long_form))
    if not prefix_ok:
        bad += 1

    print()
    # Sentinel (R2, 2026-10-05 E2E): an unvalidated language must block the clean verdict.
    _st9 = scan_termdb([{"id": "s9", "zh": "x", "forms": {"it": [{"text": "via"}]}}], ["it"])[1]
    _tx9 = render_scan_report([], _st9, "termdb.yaml", unvalidated_diagnosis(_st9, ["it"]))
    _ok9 = ("it" in _st9["unregistered_langs"]
            and "ZERO MISMATCHES" not in _tx9
            and "PARTIAL - 1 language(s) NOT validated" in _tx9
            and "NO CANONICAL" in _tx9)
    print("  [%s] %-30s unvalidated lang -> PARTIAL, never 'ZERO MISMATCHES'"
          % ("PASS" if _ok9 else "FAIL", "partial_verdict_sentinel"))
    if not _ok9:
        bad += 1

    print("  --- Thai SARA AM bidirectional order net (T2) ---")
    # Every assertion below is individually named and counted (_extra joins the
    # denominator), so any single red line means rc != 0.
    _extra = 0

    def _named(label, cond, note=""):
        nonlocal bad, _extra
        _extra += 1
        print("  [%s] %-38s %s" % ("PASS" if cond else "FAIL", label, note[:80]))
        if not cond:
            bad += 1

    import unicodedata as _ud
    _ct = get_lang_canonical("th")
    _fwd = chr(0x0e4d) + chr(0x0e32)
    _rev = chr(0x0e32) + chr(0x0e4d)
    _am = chr(0x0e33)
    _t_fwd = chr(0x0e19) + _fwd + chr(0x0e40) + chr(0x0e1e)
    _t_rev = chr(0x0e19) + _rev + chr(0x0e40) + chr(0x0e1e)
    _t_mix = _rev + chr(0x0e01) + _fwd
    _t_clean = chr(0x0e19) + _am + chr(0x0e40) + chr(0x0e1e)
    # U+0E4D + tone mark + U+0E32 = legitimate tone-marked separated form; deliberately
    # NOT in the pair table (widening the net here would be scope creep).
    _t_tone = chr(0x0e01) + chr(0x0e4d) + chr(0x0e48) + chr(0x0e32)

    def _hits(s):
        return [i for i in check_form_codepoints(s, "th", _ct)
                if i[0] == "thai_sara_am_decomposed"]

    _named("thai_forward_order_hit", len(_hits(_t_fwd)) == 1, _cp_note(_fwd) + " -> 1")
    _named("thai_reverse_order_hit", len(_hits(_t_rev)) == 1,
           _cp_note(_rev) + " -> 1 (measured 0 before the fix = silent miss)")
    _named("thai_both_orders_in_one_form", len(_hits(_t_mix)) == 2,
           "both orders inside one word form -> 2")
    _named("thai_negative_control_precomposed", len(_hits(_t_clean)) == 0,
           "precomposed U+0E33 stays clean (negative control)")
    _named("thai_negative_control_tone_interleaved", len(_hits(_t_tone)) == 0,
           "U+0E4D+tone+U+0E32 legit form not flagged (no scope creep)")
    _named("thai_normalize_cannot_fold_back",
           all(_ud.normalize(f, s) != _am
                   for f in ("NFC", "NFD", "NFKC", "NFKD")
                   for s in (_fwd, _rev)),
           "4 forms x 2 orders never fold back -> normalization cannot replace the table")
    _named("thai_fix_collapses_both_orders",
           collapse_thai_sara_am(_t_mix) == _am + chr(0x0e01) + _am
           and collapse_thai_sara_am(_t_rev) == chr(0x0e19) + _am + chr(0x0e40) + chr(0x0e1e)
           and len(_hits(collapse_thai_sara_am(_t_mix))) == 0,
           _cp_note(collapse_thai_sara_am(_t_mix)))
    _named("thai_fix_idempotent",
           all(collapse_thai_sara_am(collapse_thai_sara_am(x)) == collapse_thai_sara_am(x)
               for x in (_t_fwd, _t_rev, _t_mix, _t_clean, _t_tone)),
           "collapse(collapse(x)) == collapse(x) over 5 fixtures")
    _named("thai_fix_leaves_legit_untouched",
           collapse_thai_sara_am(_t_clean) == _t_clean
           and collapse_thai_sara_am(_t_tone) == _t_tone,
           "legit forms returned byte-for-byte (fixer never over-reaches)")
    _named("thai_forms_table_two_orders_named",
           len(THAI_SARA_AM_DECOMPOSED_FORMS) == 2
           and all(len(p) == 2 and {ord(c) for c in p} <= {0x0e4d, 0x0e32}
                   for p in THAI_SARA_AM_DECOMPOSED_FORMS)
           and THAI_SARA_AM_DECOMPOSED in THAI_SARA_AM_DECOMPOSED_FORMS,
           "table = forward + reverse, legacy constant still covered")
    _named("thai_report_zero_literal_codepoints",
           all(ord(c) < 128 for c in _cp_note(_fwd))
           and _cp_note(_fwd) == "U+0E4D+U+0E32",
           "report emits ASCII codepoint notation, no literal combining text")
    _named("thai_forms_integrity_guard_accepts_table",
           _validate_sara_am_forms(THAI_SARA_AM_DECOMPOSED_FORMS) is None,
           "shipped table passes the import-time shape guard")
    _named("thai_forms_integrity_guard_rejects_bad_tables",
           _validate_sara_am_forms(_fwd) is not None
           and _validate_sara_am_forms((_fwd + chr(0x0e01),)) is not None
           and _validate_sara_am_forms((_fwd, _rev, chr(0x0e01) + chr(0x0e01))) is not None
           and _validate_sara_am_forms((_fwd,)) is not None,
           "bare str / 3-codepoint / alien pair / one-order table all rejected")
    print()

    print("  --- R2 C3：CANONICAL 项目侧注入口 + 能真走通的下一步（T1 施工批）---")
    global CANONICAL_OVERLAY, CANONICAL_OVERLAY_SOURCE
    import shutil as _sh
    import subprocess as _sp
    import tempfile as _tf
    _me = os.path.abspath(__file__)
    _ov_saved, _src_saved = dict(CANONICAL_OVERLAY), CANONICAL_OVERLAY_SOURCE
    _tmp = _tf.mkdtemp(prefix="pg_selftest_")
    try:
        _db_it = os.path.join(_tmp, "termdb_it.yaml")
        io.open(_db_it, "w", encoding="utf-8").write(
            "- id: it-street\n  status: locked\n  forms:\n    it:\n"
            "      - text: 'via Roma'\n      - text: 'via Roma...'\n")
        _db_bridge = os.path.join(_tmp, "termdb_bridge.yaml")
        io.open(_db_bridge, "w", encoding="utf-8").write(
            "- id: br-1\n  status: locked\n  forms:\n    zz_LATAM:\n"
            "      - text: 'cidade'\n")
        _reg_partial = os.path.join(_tmp, "punct_registry.partial.json")
        io.open(_reg_partial, "w", encoding="utf-8").write(
            '{\n  "_pending": ["it_IT"],\n  "it_IT": {"ellipsis": "\\u2026", '
            '"basis": "selftest fixture", "status": "decided"}\n}\n')
        _reg_half = os.path.join(_tmp, "punct_registry.half.json")
        io.open(_reg_half, "w", encoding="utf-8").write(
            '{"it_IT": {"apostrophe": "\\u0027", "nbsp": "\\u00a0", '
            '"basis": "selftest fixture", "status": "decided"}}\n')
        _reg_bad = os.path.join(_tmp, "punct_registry.empty.json")
        io.open(_reg_bad, "w", encoding="utf-8").write(
            '{"it_IT": {"ellipsis": "", "basis": "x", "status": "decided"}}\n')
        _reg_pending = os.path.join(_tmp, "punct_registry.pending.json")
        io.open(_reg_pending, "w", encoding="utf-8").write(
            '{"it_IT": {"ellipsis": "\\u2026", "basis": "x", "status": "pending"}}\n')
        _lm = os.path.join(_tmp, "lang_map.json")
        io.open(_lm, "w", encoding="utf-8").write(
            '{"langs": {"pt": "pt_BR", "zz_LATAM": "pt_BR"}}\n')

        def _cli(extra, _db, _mode="scan"):
            _r = _sp.run([sys.executable, _me, _mode, "--db", _db] + extra,
                         shell=False, stdout=_sp.PIPE, stderr=_sp.STDOUT,
                         env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            return _r.returncode, _r.stdout.decode("utf-8", "replace")

        # 基准（假对照之一）：it 没有内置表 -> 同一段文本工具是瞎的
        _rcA, _outA = _cli(["--langs", "it", "--layer", "termdb"], _db_it)
        _named("c3_precondition_it_absent_and_run_red",
               "it" not in CANONICAL and _rcA == 4 and "NO CANONICAL" in _outA,
               "rc=%d" % _rcA)
        _named("c3_neg_control_before_injection_this_text_is_invisible",
               "ellipsis_three_dots" not in _outA,
               "'via Roma...' 无配置时根本没被探过（C3 说的就是这个静默）")
        # 只拍板 ellipsis：不许当成"整语已校验"
        _rcB, _outB = _cli(["--langs", "it", "--layer", "termdb", "--registry", _reg_partial],
                           _db_it)
        _named("c3_registry_injection_changes_the_verdict",
               _rcB == 4 and "PARTIAL CLASSES" in _outB and "NO CANONICAL" not in _outB,
               "rc=%d" % _rcB)
        # 报告里的 table= 是 os.path.abspath() 的规范形态；这里按同一形态比，
        # 免得夹具/分配器给出的路径写法（正斜杠、相对写法）把这条断言误判成红。
        _named("c3_next_step_names_table_and_keys",
               "[FILL]" in _outB and "apostrophe" in _outB and "nbsp" in _outB
               and os.path.abspath(_reg_partial) in _outB)
        _named("c3_self_reference_loop_is_broken",
               "[SAME-COMMAND]" in _outB and "--langs all --layer termdb" not in _outB,
               "旧的裸建议已不存在")
        _need = set()
        for _ln in _outB.splitlines():
            if _ln.strip().startswith("[FILL]"):
                _need.update(_ln.split("missing=")[1].split()[0].split(","))
        _named("c3_next_step_names_every_missing_class",
               _need == set(["apostrophe", "nbsp"]), " ".join(sorted(_need)) or "(没解析到)")
        # 照点名的类补齐 -> 这条路必须真走得通（rc 4 -> 0）
        _CLS = {"apostrophe": "\u0027", "ellipsis": "\u2026", "nbsp": "\u00a0"}
        _ent = {"basis": "selftest fixture", "status": "decided"}
        for _k in sorted(_need | set(["ellipsis"])):
            _ent[_k] = _CLS[_k]
        _reg_full = os.path.join(_tmp, "punct_registry.full.json")
        io.open(_reg_full, "w", encoding="utf-8").write(
            json.dumps({"it_IT": _ent}, ensure_ascii=True, indent=2))
        _rcC, _outC = _cli(["--langs", "it", "--layer", "termdb", "--registry", _reg_full],
                           _db_it)
        _named("c3_next_step_command_actually_turns_green",
               _rcC == 0 and "UNVALIDATED LANGUAGES" not in _outC, "rc=%d" % _rcC)
        _named("c3_neg_control_green_run_carries_no_rescue_steps",
               "[FILL]" not in _outC and "[SAME-COMMAND]" not in _outC
               and "\u8865\u5b8c\u540e\u590d\u8dd1" not in _outC,
               "\u5e72\u51c0\u62a5\u544a\u4e0d\u80fd\u5e26 PARTIAL \u7684\u8865\u6551\u6bb5")
        _named("c3_injected_canonical_really_drives_detection",
               "ellipsis_three_dots" in _outC,
               "同一段文本：注入前瞎、注入后报 1 处（门不是装饰）")
        # 假对照之二：漏拍一类，仍然必须红，且点名的正是那一类
        _rcH, _outH = _cli(["--langs", "it", "--layer", "termdb", "--registry", _reg_half],
                           _db_it)
        _named("c3_neg_control_forgotten_class_keeps_run_red",
               _rcH == 4 and "missing=ellipsis " in _outH.replace("\r", ""),
               "rc=%d 只补两类就以为完事 -> 仍然红，且点名的就是漏的那一类" % _rcH)
        # 登记表数据不可信 / 未拍板：都不许混成绿
        _rcD, _outD = _cli(["--langs", "it", "--layer", "termdb", "--registry", _reg_bad],
                           _db_it)
        _named("c3_registry_empty_value_is_refused_not_dropped",
               _rcD == 3 and "[REGISTRY]" in _outD, "rc=%d" % _rcD)
        _rcE, _outE = _cli(["--langs", "it", "--layer", "termdb", "--registry", _reg_pending],
                           _db_it)
        _named("c3_undecided_status_is_not_injected",
               _rcE == 4 and "[REGISTRY][SKIP]" in _outE and "NO CANONICAL" in _outE,
               "rc=%d" % _rcE)
        _rcM, _outM = _cli(["--langs", "it", "--layer", "termdb",
                            "--registry", os.path.join(_tmp, "nope.json")], _db_it)
        _named("c3_missing_injection_file_is_named_rc3",
               _rcM == 3 and "[MISSING]" in _outM, "rc=%d" % _rcM)
        # 桥表注入口：病因从 "NO LANG_MAP" 变成真校验
        _rcF, _outF = _cli(["--langs", "zz_LATAM", "--layer", "termdb"], _db_bridge)
        _named("c3_unbridged_code_is_named_not_skipped",
               _rcF == 4 and "NO LANG_MAP" in _outF and "[BRIDGE]" in _outF, "rc=%d" % _rcF)
        _rcG, _outG = _cli(["--langs", "zz_LATAM", "--layer", "termdb", "--lang-map", _lm],
                           _db_bridge)
        _named("c3_lang_map_injection_bridges_unknown_code",
               _rcG == 0 and "NO LANG_MAP" not in _outG and "ZERO MISMATCHES" in _outG,
               "rc=%d" % _rcG)
        # 进程内：注入层不得扰动内置表本体
        CANONICAL_OVERLAY.clear()
        CANONICAL_OVERLAY.update(load_canonical_overlay(_reg_partial))
        CANONICAL_OVERLAY_SOURCE = _reg_partial
        _named("c3_overlay_does_not_disturb_builtin_identity",
               get_lang_canonical("zhtw") is CANONICAL["zh_TW"]
               and get_lang_canonical("it") is not None
               and canonical_missing_classes("it") == ("apostrophe", "nbsp"),
               "只在有项目拍板时才返回合并副本")
        # FIX-1（2026-10-06）改了这条断言的口径：泰文省略号那一格已从内置 CANONICAL 摘除
        # （内置无权拍板），所以 th **本来就该**落 PARTIAL CLASSES missing=ellipsis。旧写法
        # 「ACTIVE_LANGS 全部无缺类」会把这次摘格伪装成回归失败；新写法同时钉住三件事：
        # ①其他 ACTIVE 语向不受扰动（不过度收紧）；②th 的缺类恰且仅为 ellipsis（没顺手多摘）；
        # ③禁格清单与本文件一致（BUILTIN_TARGET_FORBIDDEN 不是装饰）。
        _named("c3_neg_control_builtin_langs_have_no_class_gap_except_forbidden_cells",
               all(not canonical_missing_classes(_l)
                   for _l in ACTIVE_LANGS if _l not in BUILTIN_TARGET_FORBIDDEN)
               and canonical_missing_classes("th") == ("ellipsis",)
               and BUILTIN_TARGET_FORBIDDEN.get("th") == ("ellipsis",)
               and all(c not in (CANONICAL.get(_l) or {})
                       for _l, _cs in BUILTIN_TARGET_FORBIDDEN.items() for c in _cs),
               "其他语向不受扰动；th 缺类恰为 ellipsis（红着问，不静默）")
        _stc, _stt = scan_termdb([{"id": "s10", "status": "locked",
                                  "forms": {"it": [{"text": "via Roma"}]}}], ["it"])
        _dg = unvalidated_diagnosis(_stt, ["it"])
        _rp = render_scan_report(_stc, _stt, "termdb_it.yaml", _dg,
                                 next_step_lines(_dg, _stt, "termdb_it.yaml", ["it"],
                                                 _reg_partial, None))
        _named("c3_partial_class_gate_blocks_clean_verdict",
               any(_b == "PARTIAL CLASSES" for _l, _b, _c in _dg)
               and "ZERO MISMATCHES" not in _rp
               and "PARTIAL - 1 language(s) NOT validated" in _rp)
        _named("c3_report_carries_the_executable_next_step",
               "[FILL] it_IT" in _rp and "--registry" in _rp and "补完后复跑" in _rp)
        _err = None
        try:
            load_canonical_overlay(_reg_bad)
        except RegistryError as _e:
            _err = str(_e)
        _named("c3_registry_loader_refuses_untrustworthy_data",
               _err is not None and "ellipsis" in _err, (_err or "")[:70])

        # --- U3 制式键位（2026-10-06）：引号/破折号/制式空格终于有处可查 ---
        print()
        print("  --- U3：制式键位可查 + 三态 + [NOT LOCKED] + --require-locked ---")
        _db_fr = os.path.join(_tmp, "termdb_fr_u3.yaml")
        io.open(_db_fr, "w", encoding="utf-8").write(
            "- id: fr-u3\n  status: locked\n  forms:\n    fr:\n"
            "      - text: '\u201coui\u201d'\n"
            "      - text: '\u00aboui\u00bb'\n"
            "      - text: 'Paris\u0020!'\n"
            "      - text: 'Paris\u00a0!'\n"
            "      - text: 'a\u2013b'\n"
            "      - text: 'a\u2014b'\n"
            "      - text: 'a\u002db'\n"
            "      - text: 'x\u202f!'\n")

        def _reg_u3(entry, name):
            _p = os.path.join(_tmp, name)
            io.open(_p, "w", encoding="utf-8").write(
                json.dumps({"fr_FR": entry}, ensure_ascii=True, indent=2))
            return _p
        # 零预填模板的真实形状（punct_registry_init.py new_entry() 逐字同构）
        _u3_null = _reg_u3({"ellipsis": None, "quotes": {"outer": None, "inner": None},
                            "dashes": None,
                            "spacing": {"before_high_punct": None, "nbsp_policy": None},
                            "basis": None, "status": "decided"}, "u3_null.json")
        _CLS3 = {"ellipsis": "\u2026", "apostrophe": "\u0027", "nbsp": "\u00a0"}
        _u3_q = _reg_u3(dict(_CLS3, quotes={"outer": ["\u00ab", "\u00bb"], "inner": None},
                             dashes=["\u2014"],
                             spacing={"before_high_punct": "\u00a0", "nbsp_policy": "keep_nbsp"},
                             basis="selftest fixture", status="decided"), "u3_q.json")
        _u3_full = _reg_u3(dict(_CLS3, quotes={"outer": ["\u00ab", "\u00bb"],
                                             "inner": ["\u2018", "\u2019"]},
                                dashes=["\u2014", "\u2015"],
                                spacing={"before_high_punct": "\u00a0",
                                         "nbsp_policy": "keep_nbsp"},
                                basis="selftest fixture", status="decided"), "u3_full.json")
        _u3_none = _reg_u3(dict(_CLS3, quotes={"outer": ["\u00ab", "\u00bb"]},
                                spacing={"before_high_punct": "none", "nbsp_policy": "as_is"},
                                basis="selftest fixture", status="decided"), "u3_none.json")
        _u3_onlyslots = _reg_u3({"quotes": {"outer": ["\u00ab", "\u00bb"]},
                                 "basis": "selftest fixture", "status": "decided"},
                                "u3_onlyslots.json")

        def _reg_u3_lang(lang_key, entry, name):
            _p = os.path.join(_tmp, name)
            io.open(_p, "w", encoding="utf-8").write(
                json.dumps({lang_key: entry}, ensure_ascii=True, indent=2))
            return _p
        # it 没有内置 CANONICAL：旧版下这个条目会被当成 canonical is None 整语 skip，
        # 这正是「只拍板了引号却依旧无处可查」的最硬现场。
        _u3_onlyslots_it = _reg_u3_lang("it_IT", {"quotes": {"outer": ["\u00ab", "\u00bb"]},
                                                  "basis": "selftest fixture",
                                                  "status": "decided"}, "u3_onlyslots_it.json")
        _db_it_q = os.path.join(_tmp, "termdb_it_u3.yaml")
        io.open(_db_it_q, "w", encoding="utf-8").write(
            "- id: it-u3\n  status: locked\n  forms:\n    it:\n"
            "      - text: '\u201cvia\u201d Roma'\n")
        _u3_empty = _reg_u3({"quotes": {"outer": ["", "\u00bb"]},
                             "basis": "selftest fixture", "status": "decided"},
                            "u3_empty.json")
        _u3_badsub = _reg_u3({"quotes": {"outer": ["\u00ab", "\u00bb"], "median": ["x", "y"]},
                              "basis": "selftest fixture", "status": "decided"},
                             "u3_badsub.json")
        _u3_badenum = _reg_u3({"spacing": {"nbsp_policy": "keep_everything"},
                               "basis": "selftest fixture", "status": "decided"},
                              "u3_badenum.json")

        # ① 零预填模板：旧版会因"未知类"rc=3 整轮拒（这就是"无处可查"的落点）；null 不得崩
        _rcN, _outN = _cli(["--langs", "fr", "--layer", "termdb", "--registry", _u3_null], _db_fr)
        _named("u3_unprefilled_template_is_lookupable_not_rc3",
               _rcN != 3 and "Traceback" not in _outN and "[REGISTRY]" not in _outN
               and "[NOT LOCKED]" in _outN and "quotes.outer" in _outN
               and "nbsp_policy" in _outN, "rc=%d" % _rcN)
        # ② 未拍板→不比对：绝不拿内置 CANONICAL/PROFILES 的默认形当锁定形去报违规
        _named("u3_undecided_never_borrows_builtin_default_forms",
               "quote_not_in_registered_form" not in _outN
               and "dash_not_in_registered_set" not in _outN
               and "PROFILES" in _outN and "未回退内置" in _outN,
               "未拍板只报未锁定，不报形不符")
        # ③ 已拍板→严格比对，且点名的是登记表给的形
        _rcQ, _outQ = _cli(["--langs", "fr", "--layer", "termdb", "--registry", _u3_q], _db_fr)
        _named("u3_locked_quote_slot_names_the_intruder",
               "quote_not_in_registered_form" in _outQ and "U+201C" in _outQ
               and "quotes.outer" in _outQ, "rc=%d" % _rcQ)
        _named("u3_locked_dashes_enforced_but_ascii_hyphen_out_of_probe_face",
               "dash_not_in_registered_set" in _outQ and "U+2013" in _outQ
               and "U+002D" not in _outQ, "rc=%d" % _rcQ)
        _named("u3_locked_spacing_enforced",
               "spacing_before_high_punct_mismatch" in _outQ
               and "nbsp_policy_violation" in _outQ, "rc=%d" % _rcQ)
        # 假对照：登记表里的形本身不得被点名。另造一份只用登记形的库，带同一张表跑，
        # 必须 issues_total=0——不能拿消息文本里的允许集做判据（那里本来就写着 U+00AB）。
        _db_fr_clean = os.path.join(_tmp, "termdb_fr_u3_clean.yaml")
        io.open(_db_fr_clean, "w", encoding="utf-8").write(
            "- id: fr-u3-clean\n  status: locked\n  forms:\n    fr:\n"
            "      - text: '\u00aboui\u00bb'\n"
            "      - text: 'Paris\u00a0!'\n"
            "      - text: 'a\u2014b'\n")
        _rcCL, _outCL = _cli(["--langs", "fr", "--layer", "termdb", "--registry", _u3_full],
                             _db_fr_clean)
        _named("u3_neg_control_registered_forms_themselves_are_clean",
               _rcCL == 0 and re.search(r"issues_total:\s+0", _outCL)
               and re.search(r"forms_with_issues:\s+0", _outCL), "rc=%d" % _rcCL)
        # 假对照：不带 --require-locked 时 [NOT LOCKED] 是新情报不是新闸门（老 run 不许变红）
        _named("u3_neg_control_not_locked_is_report_only_by_default",
               _rcQ == 0, "rc=%d（已拍板齐码点类 -> 仍 rc=0）" % _rcQ)
        # ④′ “点名”与“闸门”可以共存：默认 rc=0 的口径不许破，但显式开关必须能非 0。
        _rcF5, _outF5 = _cli(["--langs", "fr", "--layer", "termdb", "--registry", _u3_q,
                             "--fail-on-issue"], _db_fr)
        _rcF0, _outF0 = _cli(["--langs", "fr", "--layer", "termdb", "--registry", _u3_full,
                             "--fail-on-issue"], _db_fr_clean)
        _named("u3_fail_on_issue_turns_named_mismatch_into_rc5",
               _rcF5 == 5 and "quote_not_in_registered_form" in _outF5
               and "FAIL-ON-ISSUE" in _outF5, "rc=%d" % _rcF5)
        _named("u3_neg_control_fail_on_issue_still_zero_on_registered_forms",
               _rcF0 == 0 and "FAIL-ON-ISSUE" not in _outF0, "rc=%d" % _rcF0)
        # ④ --require-locked 硬闸门：有缺槽 -> rc=4；全拍板 -> rc=0 且不再出现 NOT LOCKED
        _rcR4, _outR4 = _cli(["--langs", "fr", "--layer", "termdb", "--registry", _u3_q,
                              "--require-locked", "all"], _db_fr)
        _rcR0, _outR0 = _cli(["--langs", "fr", "--layer", "termdb", "--registry", _u3_full,
                              "--require-locked", "all"], _db_fr)
        _named("u3_require_locked_turns_undecided_slot_into_rc4",
               _rcR4 == 4 and "[NOT LOCKED]" in _outR4 and "quotes.inner" in _outR4,
               "rc=%d" % _rcR4)
        _named("u3_neg_control_require_locked_green_when_all_slots_decided",
               _rcR0 == 0 and "[NOT LOCKED]" not in _outR0, "rc=%d" % _rcR0)
        # ⑤ 补键命令必须真能执行：抽出模板（带占位符），填上码点后逐字跑 init decide，
        #    必须 rc=0 且把实形落回表里——这才能证明「报未锁定」不是一句空话。
        _cmdline = ""
        for _ln in _outN.splitlines():
            if "decide --registry" in _ln and "quotes.outer" in _ln:
                _cmdline = _ln.strip()
                break
        _ok_cmd = False
        _why_cmd = "(没找到补键行)"
        _m = re.search(r"--decide '([^']*quotes\.outer=[^']*)'", _cmdline)
        if _m:
            _tmpl = _m.group(1)
            _real = _tmpl.split("=")[0] + "=\\u00ab,\\u00bb"
            _r5 = _sp.run([sys.executable, registry_init_cli(), "decide",
                           "--registry", _u3_null, "--decide", _real,
                           "--basis", "selftest via emitted command"],
                          shell=False, stdout=_sp.PIPE, stderr=_sp.STDOUT,
                          env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            _why_cmd = "rc=%d %s" % (_r5.returncode, _real)
            _ok_cmd = (_r5.returncode == 0 and "<U+XXXX" in _tmpl
                       and "u00ab" in open(_u3_null, encoding="utf-8").read().lower())
        _named("u3_not_locked_emits_a_command_that_actually_decides", _ok_cmd, _why_cmd)
        # ⑤b 那条命令必须补到**登记表自己的键**（fr_FR）上，而不是新开一个 termdb 短码条目：
        #    旧版拿 canonical_key_for(fr)→"fr" 去写，decide 确实 rc=0，但写进了一个没人读的
        #    新键——那是"命令看起来能跑"的假绿，本条把它钉住。
        try:
            _after = json.loads(io.open(_u3_null, encoding="utf-8").read())
        except ValueError:
            _after = {}
        _named("u3_not_locked_command_targets_the_registry_own_key",
               bool(_m) and _m.group(1).split("=")[0].startswith("fr_FR.")
               and _after.get("fr_FR", {}).get("quotes", {}).get("outer")
               == ["\u00ab", "\u00bb"] and "fr" not in _after,
               "模板键=%s；表里顶层键=%s" % ((_m.group(1).split("=")[0] if _m else None),
                                            sorted(_after)))
        # ⑥ 只拍板制式键、一个码点类都没给：仍然真被扫（旧版会因 canonical is None 整语 skip）
        _rcS, _outS = _cli(["--langs", "fr", "--layer", "termdb", "--registry", _u3_onlyslots],
                           _db_fr)
        _named("u3_slot_only_registration_is_still_scanned",
               "quote_not_in_registered_form" in _outS and "U+201C" in _outS,
               "rc=%d（有内置码点表的语向：制式槽拍板就生效）" % _rcS)
        _rcS2, _outS2 = _cli(["--langs", "it", "--layer", "termdb", "--registry", _u3_onlyslots_it],
                             _db_it_q)
        _named("u3_slot_only_registration_scans_a_lang_with_no_builtin_table",
               "quote_not_in_registered_form" in _outS2 and "NO CANONICAL" not in _outS2
               and "PARTIAL CLASSES" in _outS2, "rc=%d（无内置表的语向也能只查引号）" % _rcS2)
        # ⑦ 新槽里的空串 / 非法枚值 / 未知子槽：仍然是数据事故 rc=3（null 改成未锁定后，
        #    这道闸门不许被顺带弄松）
        for _badf, _tag in ((_u3_empty, "quotes.outer"), (_u3_badsub, "median"),
                            (_u3_badenum, "nbsp_policy")):
            _rcB2, _outB2 = _cli(["--langs", "fr", "--layer", "termdb", "--registry", _badf],
                                 _db_fr)
            _named("u3_neg_control_%s_data_accident_still_refused_rc3" % _tag.replace(".", "_"),
                   _rcB2 == 3 and "[REGISTRY]" in _outB2, "rc=%d %s" % (_rcB2, _tag))
        # ⑧ 新类只能报告：fixer 不许拿它自动改 termdb 文本（写入侧的伪拍板）
        _rcFx, _outFx = _cli(["--langs", "fr", "--layer", "termdb", "--registry", _u3_full],
                             _db_fr, _mode="fix")
        _named("u3_slot_issues_are_report_only_never_auto_edited",
               _rcFx == 0 and "No changes needed." in _outFx, "rc=%d" % _rcFx)
        # ⑨ 拍板成 "none" / "as_is" 后政策反向：该不留空的地方留了空也算违规，
        #    而 as_is 真的不查（假对照：同一张表带具体形时会报 mismatch）
        _rcZ, _outZ = _cli(["--langs", "fr", "--layer", "termdb", "--registry", _u3_none], _db_fr)
        _named("u3_none_and_as_is_policies_are_honoured_not_treated_as_absent",
               "spacing_before_high_punct_unregistered" in _outZ
               and "spacing_before_high_punct_mismatch" not in _outZ
               and "nbsp_policy_violation" not in _outZ, "rc=%d" % _rcZ)
        # ⑩ 没给 --registry 时一行 NOT LOCKED 都不许出现（保护老行为与 ZERO MISMATCHES 口径）
        _rcNR, _outNR = _cli(["--langs", "fr", "--layer", "termdb"], _db_fr)
        _named("u3_neg_control_no_registry_keeps_the_old_report_shape",
               _rcNR == 0 and "[NOT LOCKED]" not in _outNR
               and "quote_not_in_registered_form" not in _outNR
               and "dash_not_in_registered_set" not in _outNR, "rc=%d" % _rcNR)
        # 进程内：只拍板制式键不得扰动内置表本体（get_lang_canonical 的新分支）
        CANONICAL_OVERLAY.clear()
        CANONICAL_OVERLAY.update(load_canonical_overlay(_u3_onlyslots))
        CANONICAL_OVERLAY_SOURCE = _u3_onlyslots
        _named("u3_slot_only_overlay_still_returns_builtin_identity_for_others",
               get_lang_canonical("zhtw") is CANONICAL["zh_TW"]
               and get_lang_canonical("fr") is not None
               and registry_locked_for("fr").get("quotes.outer") == ["\u00ab", "\u00bb"]
               and "dashes" in registry_undecided_slots("fr"),
               "内置本体不受扰动；制式槽只从登记表来")
        # --- U13-B⑥（2026-10-07）：显式 null 与整键缺席分家\u2014\u2014只有前者能撤内置标尺 ---
        # CE-2 卡点 5 的现场是「fr_FR.ellipsis=null，scan 却打印 expected=U+2026，而 [NOT
        # LOCKED] 的缺槽清单根本不点名 ellipsis」。修法是读侧把显式 null 的那一格从合并结果里
        # pop 掉（内置兜底形当场失效），并让它进 [NOT LOCKED] 名单。下面三条把这件事钉成双向：
        # 收紧（null 不再借内置形）与不放宽（缺席/已拍板两类的判据一条都没少）。
        _b6_db = os.path.join(_tmp, "termdb_b6_ellipsis.yaml")
        io.open(_b6_db, "w", encoding="utf-8").write(
            "- id: b6-fr\n  status: locked\n  forms:\n    fr:\n"
            "      - text: 'essai\u2026'\n      - text: 'essai...'\n")
        _B6_REST = {"quotes": {"outer": ["\u00ab", "\u00bb"]}, "dashes": ["\u2014"],
                    "spacing": {"before_high_punct": " ", "nbsp_policy": "keep_nbsp"},
                    "basis": "U13-B6 selftest fixture", "status": "decided"}
        _b6_null = _reg_u3(dict(_B6_REST, ellipsis=None), "b6_null.json")
        _b6_absent = _reg_u3(dict(_B6_REST), "b6_absent.json")
        _b6_decided = _reg_u3(dict(_B6_REST, ellipsis="\u2026"), "b6_decided.json")
        _b6_apnull = _reg_u3(dict(_B6_REST, ellipsis="\u2026", apostrophe=None),
                             "b6_apnull.json")
        _rcB6a, _outB6a = _cli(["--langs", "fr", "--layer", "termdb",
                                "--registry", _b6_null], _b6_db)
        _rcB6b, _outB6b = _cli(["--langs", "fr", "--layer", "termdb",
                                "--registry", _b6_absent], _b6_db)
        _rcB6c, _outB6c = _cli(["--langs", "fr", "--layer", "termdb",
                                "--registry", _b6_decided], _b6_db)
        _rcB6d, _outB6d = _cli(["--langs", "fr", "--layer", "termdb",
                                "--registry", _b6_apnull], _b6_db)
        _named("b6_explicit_null_ellipsis_suppresses_the_builtin_ruler",
               _rcB6a == 4 and "ellipsis_three_dots" not in _outB6a
               and "expected=U+2026" not in _outB6a
               and re.search(r"缺槽=[^\n]*ellipsis", _outB6a)
               and "null（项目显式未拍板" in _outB6a, "rc=%d" % _rcB6a)
        # 假对照 1：整键缺席**不**等于显式未拍板\u2014\u2014内置标尺必须照旧生效（不许一律抑制，
        #          那会把 ru/th 一类"表没铺到 ellipsis"的既有判据整片弄瞎）。
        _named("b6_neg_control_absent_key_still_borrows_builtin_ruler",
               "ellipsis_three_dots" in _outB6b and "expected=U+2026" in _outB6b
               and not re.search(r"缺槽=[^\n]*ellipsis", _outB6b), "rc=%d" % _rcB6b)
        # 假对照 2：真拍板成 … 时，三点形仍被点名\u2014\u2014检测面活着，判定没被这次收紧顺带削掉。
        _named("b6_neg_control_decided_ellipsis_still_flags_the_other_shape",
               _rcB6c == 0 and "ellipsis_three_dots" in _outB6c
               and "expected=U+2026" in _outB6c
               and not re.search(r"缺槽=[^\n]*ellipsis", _outB6c), "rc=%d" % _rcB6c)
        # 假对照 3：[NOT LOCKED] 给 ellipsis 的补键行只准有占位符，一个具体字形都不许给
        #          （带真字形的提示本身就是第二个伪拍板源\u2014\u2014与 [FILL] 那条同一家规）。
        _b6_hint = [l for l in _outB6a.splitlines() if "ellipsis=<" in l or "ellipsis=<" in l]
        _named("b6_not_locked_ellipsis_hint_carries_no_concrete_glyph",
               _b6_hint and "<U+XXXX[.n]>" in _b6_hint[0]
               and "\u2026" not in _b6_hint[0] and "..." not in _b6_hint[0]
               and "U+2026" not in _b6_hint[0], (_b6_hint[0][:70] if _b6_hint else "(无补键行)"))
        # 假对照 4：apostrophe 这类**不在主权六槽**的键位，不许被拼成一条永远跑不通的
        #          decide 命令（六槽之外 decide 写不了它）\u2014\u2014分流到手写通道。
        _named("b6_hand_only_class_is_named_but_never_commanded",
               _rcB6d == 4 and re.search(r"缺槽=[^\n]*apostrophe", _outB6d)
               and "手写" in _outB6d
               and "--decide 'fr_FR.apostrophe=" not in _outB6d, "rc=%d" % _rcB6d)
        # --- FIX-1（2026-10-06）：泰文省略号「内置反向缺陷」——摘格 + 双向判据 + 写入闸门 + 守卫 ---
        print()
        print("  --- FIX-1：内置默认形没有拍板权（泰文省略号反向缺陷）---")
        _t_dots = chr(0x0e44) + "..." + chr(0x0e1a)          # 官方泰文形：三个 U+002E
        _t_elli = chr(0x0e44) + chr(0x2026) + chr(0x0e1a)    # 旧内置表供成的"正确形"（实为非法）
        _db_th = os.path.join(_tmp, "termdb_fix1_th.yaml")
        io.open(_db_th, "w", encoding="utf-8").write(
            "- id: th-ellipsis\n  status: locked\n  forms:\n    th:\n"
            "      - text: '%s'\n      - text: '%s'\n" % (_t_dots, _t_elli))
        _ENT3 = {"apostrophe": "\u0027", "nbsp": "\u00a0",
                 "basis": "FIX-1 selftest fixture", "status": "decided"}
        _reg_th_dots = _reg_u3_lang("th_TH", dict(_ENT3, ellipsis="..."), "fix1_th_dots.json")
        _reg_th_elli = _reg_u3_lang("th_TH", dict(_ENT3, ellipsis="\u2026"), "fix1_th_elli.json")
        _bk = os.path.join(_tmp, "fix1_bk")
        _au = os.path.join(_tmp, "fix1_audit.jsonl")
        if not os.path.isdir(_bk):
            os.makedirs(_bk)

        _named("fix1_builtin_th_ellipsis_cell_removed",
               "ellipsis" not in CANONICAL["th"]
               and BUILTIN_TARGET_FORBIDDEN.get("th") == ("ellipsis",),
               "缺陷本体已摘：内置不再持有泰文省略号目标形（官方=三个 U+002E，旧内置=U+2026 反向）")
        _named("fix1_builtin_th_entry_still_drives_sara_am",
               get_lang_canonical("th") is CANONICAL["th"] and len(_hits(_t_dots)) == 0
               and len(_hits(chr(0x0e19) + _fwd + chr(0x0e40))) == 1,
               "摘格不摘条：泰文 SARA AM 检测仍活着（假对照，防「顺手删整条」把 T2 那 12 条一起弄瞎）")
        _rcT, _outT = _cli(["--langs", "th", "--layer", "termdb"], _db_th)
        _named("fix1_th_without_registry_is_partial_not_green",
               _rcT == 4 and "PARTIAL CLASSES" in _outT and "missing=ellipsis" in _outT
               and "ellipsis_three_dots" not in _outT and "ellipsis_single_char" not in _outT,
               "正向：项目未登记 -> 不改写也不判，落 PARTIAL rc=%d（旧版在这里把合法形判成错形）" % _rcT)
        _named("fix1_fill_hint_points_at_a_registrable_key",
               "[FILL] th_TH" in _outT and "[FILL] th " not in _outT,
               "补救键名逐字等于 tl 目录名（旧版给 th：拿它跑 decide 写进的是没人读的死键）")
        _rcTD, _outTD = _cli(["--langs", "th", "--layer", "termdb",
                             "--registry", _reg_th_dots], _db_th)
        _named("fix1_registry_dots_target_judges_u2026_wrong",
               "ellipsis_single_char" in _outTD and "ellipsis_three_dots" not in _outTD,
               "反向：登记三点 -> 单码点形才算错形，三个 U+002E 不再被打红（方向由登记表决定）")
        _rcTE, _outTE = _cli(["--langs", "th", "--layer", "termdb",
                             "--registry", _reg_th_elli], _db_th)
        _named("fix1_registry_u2026_target_is_honoured_not_overridden",
               "ellipsis_three_dots" in _outTE and "ellipsis_single_char" not in _outTE,
               "变异①：登记成单码点也照登记形判，内置不许把自己塞回目标位（不回退、不改口）")
        _b_before = open(_db_th, "rb").read()
        _rcX, _outX = _cli(["--langs", "th", "--layer", "termdb", "--apply",
                            "--backup", _bk, "--audit", _au], _db_th, _mode="fix")
        _named("fix1_unregistered_fix_refuses_to_write_rc6",
               _rcX == RC_FIX_UNDECIDED and "[NOT DECIDED]" in _outX
               and open(_db_th, "rb").read() == _b_before
               and "No changes needed." not in _outX,
               "变异②：未登记跑 fix --apply -> 拒绝写盘、rc=%d、文件逐字节不动，且不打印假干净" % _rcX)
        _rcX2, _outX2 = _cli(["--langs", "th", "--layer", "termdb"], _db_th, _mode="fix")
        _named("fix1_dry_run_without_registry_also_refuses",
               _rcX2 == RC_FIX_UNDECIDED and "No changes needed." not in _outX2
               and open(_db_th, "rb").read() == _b_before,
               "dry-run 也一样红（rc=%d）：方向没拍板就不许把计划报成可执行" % _rcX2)
        _rcY, _outY = _cli(["--langs", "th", "--layer", "termdb", "--registry", _reg_th_dots,
                            "--apply", "--backup", _bk, "--audit", _au], _db_th, _mode="fix")
        _after_th = io.open(_db_th, encoding="utf-8").read()
        _named("fix1_fix_writes_toward_the_registered_shape_only",
               _rcY == 0 and "[APPLIED]" in _outY and chr(0x2026) not in _after_th
               and _t_dots in _after_th,
               "写入方向 = 登记方向：拍板三点后单码点被拉回三个 U+002E（与旧内置的反向归一正好相反）")

        _c_readd = dict(CANONICAL)
        _c_readd["th"] = dict(CANONICAL["th"], ellipsis="\u2026")
        _named("fix1_guard_red_when_th_cell_is_readded",
               canonical_integrity_guard(_c_readd) is not None
               and "th" in canonical_integrity_guard(_c_readd),
               "结构性防线：把那一格填回去 -> import 期守卫当场红（变异③ 的等价现场，不必真改文件）")
        _c_alien = dict(CANONICAL)
        _c_alien["sx_NOT_A_SCHEMA_KEY"] = {"guillemet": "\u00ab"}
        _named("fix1_guard_red_for_alien_lang_and_class_keys",
               canonical_integrity_guard(_c_alien) is not None
               and "sx_NOT_A_SCHEMA_KEY" in canonical_integrity_guard(_c_alien)
               and "guillemet" in canonical_integrity_guard(_c_alien),
               "schema 里不存在的语项/类名（死键：项目登记表永远读不到它）必须点名")
        _c_deco = dict(CANONICAL)
        del _c_deco["th"]
        _named("fix1_guard_red_when_ban_becomes_decorative",
               canonical_integrity_guard(_c_deco) is not None,
               "禁格指向不存在的语项 = 装饰性禁令，也红（防「删整条冒充摘格」把 SARA AM 一起弄瞎）")
        _c_shape = dict(CANONICAL)
        _c_shape["fr"] = dict(CANONICAL["fr"], ellipsis="\u2026.")
        _named("fix1_guard_red_for_illegal_ellipsis_shape",
               canonical_integrity_guard(_c_shape) is not None,
               "混排省略号形（U+2026 + U+002E）不是合法目标形")
        _named("fix1_guard_accepts_the_shipped_table",
               canonical_integrity_guard() is None,
               "假对照：出厂表必须过守卫（含与主权方 SLOT_KINDS/NBSP_POLICIES/SLOT_PATHS 的 AST 对账）")

        _reg_ko_pair = _reg_u3_lang("ko_KR", dict(_ENT3, ellipsis="\u2026\u2026"),
                                    "fix1_ko_pair.json")
        _db_ko = os.path.join(_tmp, "termdb_fix1_ko.yaml")
        io.open(_db_ko, "w", encoding="utf-8").write(
            "- id: ko-ell\n  status: locked\n  forms:\n    ko:\n"
            "      - text: '\uadf8...'\n      - text: '\uac00\u2026\u2026\uae00'\n"
            "      - text: '\uac00\u2026\uae00'\n")
        _rcK, _outK = _cli(["--langs", "ko", "--layer", "termdb",
                            "--registry", _reg_ko_pair], _db_ko)
        _named("fix1_loader_accepts_schema_legal_repeated_shape",
               _rcK == 0 and "[REGISTRY]" not in _outK and "ellipsis_three_dots" in _outK
               and "ellipsis_run_length" in _outK,
               "第二处「工具与 schema 相反」已修：U+2026.2 双字符形可登记（旧 loader rc=3 拒收，"
               "文档化命令对真项目跑不通），孤立一枚也报得出来")
        _reg_ko_mixed = _reg_u3_lang("ko_KR", dict(_ENT3, ellipsis="\u2026."), "fix1_ko_mixed.json")
        _rcK2, _outK2 = _cli(["--langs", "ko", "--layer", "termdb",
                              "--registry", _reg_ko_mixed], _db_ko)
        _named("fix1_loader_still_refuses_mixed_ellipsis_shape_rc3",
               _rcK2 == 3 and "[REGISTRY]" in _outK2,
               "放宽只放开「同一码点重复」；混排形仍算不可信数据 rc=%d（没被顺带弄松）" % _rcK2)

        _reg_ru_in = _reg_u3_lang("ru_RU", dict(_ENT3, quotes={"outer": ["\u00ab", "\u00bb"],
                                                              "inner": ["\u201e", "\u201c"]},
                                                dashes=["\u2014"]), "fix1_ru_inner.json")
        _reg_ru_no_in = _reg_u3_lang("ru_RU", dict(_ENT3, quotes={"outer": ["\u00ab", "\u00bb"]}),
                                     "fix1_ru_no_inner.json")
        _db_ru = os.path.join(_tmp, "termdb_fix1_ru.yaml")
        io.open(_db_ru, "w", encoding="utf-8").write(
            "- id: ru-inner\n  status: locked\n  forms:\n    ru:\n"
            "      - text: '\u00ab\u0432\u043e\u0442 \u201e\u044d\u0442\u043e\u201c \u0442\u0430\u043c\u00bb'\n")
        _rcR, _outR = _cli(["--langs", "ru", "--layer", "termdb",
                            "--registry", _reg_ru_in], _db_ru)
        _named("fix1_ru_registered_inner_quotes_make_no_false_positive",
               _rcR == 0 and "quote_not_in_registered_form" not in _outR,
               "ru inner 判定：内层拍板成 U+201E/U+201C 后正确的嵌套引号不被当错形"
               "（allow_q 合并 outer+inner；U+201E 不在 QUOTE_VARIANTS 探测面上，只有漏报无假红）")
        _rcR2, _outR2 = _cli(["--langs", "ru", "--layer", "termdb",
                              "--registry", _reg_ru_no_in], _db_ru)
        _named("fix1_ru_inner_undecided_outer_only_flags_nested_u201c",
               _rcR2 == 0 and "quote_not_in_registered_form" in _outR2,
               "锁住现状（本批不改这条判据）：outer 已拍板而 inner 未拍板时，内层 U+201C 会被判错形"
               "——处置是把它拍进登记表（NORM-1 已 DECIDED），不是让工具回退内置猜形")
        _named("fix1_blocked_hint_uses_only_executable_channels",
               "--decide 'th_TH.ellipsis=" in _outX
               and "--decide 'th_TH.apostrophe" not in _outX
               and '手写 "apostrophe"' in _outX,
               "补救命令分通道：ellipsis 给能跑的 decide，apostrophe 明说只能手写进表"
               "（六槽之外，decide 写不了它——把不可执行命令抄给用户就是假绿）")
        _shape_line = [ln for ln in _outT.splitlines() if "形状：" in ln]
        _named("fix1_fill_shape_hint_carries_no_pseudo_decided_glyph",
               bool(_shape_line) and r"\uXXXX" in _shape_line[0]
               and not any(g in _shape_line[0] for g in
                           (r"\u2026", r"\u00ab", r"\u2014", r"\u0027", r"\u00a0")),
               "[FILL] 的形状示例只用 \\uXXXX 占位，一个具体字形都不给：带真字形的模板本身就是"
               "第二个伪拍板源（照整条抄进登记表=让工具替项目定形，泰文省略号当初就是这么坏的）")

        # R8（2026-10-08 步七阻断闭合）：本 scan 读侧与 termdb_init 的 check 对
        # "同一份顶层形态"必须同向。造注释-only 空骨架(None)与映射(dict)各一份，
        # 空骨架两支都绿、映射两支都红；dict 的这条就是假对照（任一静默转绿即翻红）。
        _ti = os.path.join(os.path.dirname(_me), "termdb_init.py")
        _xe = os.path.join(_tmp, "xconsist_empty.yaml")
        io.open(_xe, "w", encoding="utf-8").write(u"# 空骨架：注释 only，无条目\n")
        _xd = os.path.join(_tmp, "xconsist_dict.yaml")
        io.open(_xd, "w", encoding="utf-8").write(u"foo: bar\n")

        def _ti_check(_p):
            _r = _sp.run([sys.executable, _ti, "check", _p],
                         shell=False, stdout=_sp.PIPE, stderr=_sp.STDOUT,
                         env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            return _r.returncode

        if os.path.isfile(_ti):
            _pg_e = _cli(["--langs", "all", "--layer", "termdb"], _xe)[0]
            _ti_e = _ti_check(_xe)
            _named("xconsist_empty_skeleton_scan_and_check_both_green",
                   _pg_e == 0 and _ti_e == 0,
                   "punct_guard=%s termdb_init=%s（步2 绿、步7 红的安慰已消）" % (_pg_e, _ti_e))
            _pg_d = _cli(["--langs", "all", "--layer", "termdb"], _xd)[0]
            _ti_d = _ti_check(_xd)
            _named("xconsist_dict_scan_and_check_both_red__neg_control",
                   _pg_d != 0 and _ti_d != 0,
                   "punct_guard=%s termdb_init=%s（任一静默放行映射即翻红）" % (_pg_d, _ti_d))
        else:
            _named("xconsist_termdb_init_present", False, u"未找到 termdb_init.py（%s）" % _ti)
        print()

    finally:
        CANONICAL_OVERLAY.clear()
        CANONICAL_OVERLAY.update(_ov_saved)
        CANONICAL_OVERLAY_SOURCE = _src_saved
        CANONICAL_OVERLAY_NOTES[:] = []
        REGISTRY_LOCKED.clear()
        REGISTRY_UNDECIDED.clear()
        REGISTRY_LANG_KEYS.clear()
        _sh.rmtree(_tmp, ignore_errors=True)
    print()

    # Assertions actually run: len(SELFTEST_SAMPLES) + 2 scope sentinels (uncovered /
    # langs_all) + len(_strict) code lookups + 1 prefix + 1 partial-verdict sentinel
    # + _extra named assertions (Thai SARA AM T2 批 + R2 C3 注入闸门).  分母仍由实际跑掉的
    # checks (the old hardcoded "+7" claimed 15/15 while 17 PASS lines printed); the
    # pass/fail rule (bad==0 -> rc 0) is unchanged (no fail-closed relaxation).
    import tempfile as _tf
    # --- R9（CI-终版认证I H-I3）：0 条／0 词形禁打 ZERO MISMATCHES ---
    print("  --- R9 empty-db verdict (never 'ZERO MISMATCHES' on 0 forms) ---")
    _r9tmp = _tf.mkdtemp(prefix="pg_r9tl_")
    try:
        _r9tl = os.path.join(_r9tmp, "tl", "en_US")
        os.makedirs(_r9tl)
        io.open(os.path.join(_r9tl, "script.rpy"), "w", encoding="utf-8",
                newline="\n").write(u'translate english ch01:\n'
                                    u'    old "你好，很高兴见到你。"\n'
                                    u'    new "Hello, nice to meet you."\n')
        _r9nt = os.path.join(_r9tmp, "tl2", "en_US")
        os.makedirs(_r9nt)
        io.open(os.path.join(_r9nt, "script.rpy"), "w", encoding="utf-8",
                newline="\n").write(u'translate english ch01:\n'
                                    u'    old "你好"\n    new ""\n')
        _ev1 = tl_translation_evidence(os.path.join(_r9tmp, "tl"))
        _ev0 = tl_translation_evidence(os.path.join(_r9tmp, "tl2"))
        _named("r9_tl_evidence_proves_it_can_hit",
               _ev1 == (1, 1) and _ev0 == (0, 0),
               "有译文=%s／只有 old 与空 new=%s（自证能命中，不是空转断言）" % (_ev1, _ev0))
        _s9e = scan_termdb([], ["all"])[1]
        _t9a = render_scan_report([], _s9e, "termdb.yaml", (), (), (), None)
        _named("r9_empty_db_never_says_zero_mismatches",
               "## Result: ZERO MISMATCHES" not in _t9a
               and "[EMPTY-DB]" in _t9a and "NOTHING CHECKED" in _t9a, "未传 --tl 也要给标签")
        _t9b = render_scan_report([], _s9e, "termdb.yaml", (), (), (), _ev1)
        _named("r9_empty_db_with_tl_evidence_escalates_to_warn",
               "[WARN][EMPTY-DB]" in _t9b and "termdb_init" in _t9b, "升为可见警示")
        _t9c = render_scan_report([], _s9e, "termdb.yaml", (), (), (), _ev0)
        _named("r9_empty_db_without_translation_no_warn__neg_control",
               "[EMPTY-DB]" in _t9c and "[WARN][EMPTY-DB]" not in _t9c, "防过度收紧")
        _s9g = scan_termdb([{"id": "g1", "zh": u"她", "forms": {"fr": [u"elle"]}}], ["fr"])[1]
        _t9d = render_scan_report([], _s9g, "termdb.yaml",
                                  unvalidated_diagnosis(_s9g, ["fr"]), (), (), _ev1)
        _named("r9_nonempty_db_still_says_zero__neg_control",
               _s9g["forms_checked"] == 1
               and "## Result: ZERO MISMATCHES" in _t9d
               and "[EMPTY-DB]" not in _t9d, "原行为不回退")
        _s9p = scan_termdb([{"id": "p5", "zh": u"主角"}], ["fr"])[1]
        _t9e = render_scan_report([], _s9p, "termdb.yaml", (), (), (), _ev1)
        _named("r9_truncated_db_zero_forms_no_zero_verdict",
               _s9p["entries_total"] == 1 and _s9p["forms_checked"] == 0
               and "## Result: ZERO MISMATCHES" not in _t9e
               and "[EMPTY-DB]" in _t9e,
               "认证 P5 病例：有条目但 forms 为空")
        _t9f = render_scan_report([], _s9e, "termdb.yaml",
                                  [("xx_NOPE", "NO CANONICAL CONFIG", "injected")],
                                  (), (), _ev1)
        _named("r9_unvalidated_bucket_wins_over_empty_label__no_fail_downgrade",
               "PARTIAL - 1 language(s) NOT validated" in _t9f
               and "[EMPTY-DB]" not in _t9f, "rc=4 的红灯不被改写")
    finally:
        _sh.rmtree(_r9tmp, ignore_errors=True)
    print()

    total = len(SELFTEST_SAMPLES) + 2 + len(_strict) + 1 + 1 + _extra
    print("Selftest result: %d/%d passed" % (total - bad, total))
    if bad == 0:
        print("ALL PASS -- zero-hit reports from this script are trustworthy.")
    else:
        print("FAILURES DETECTED -- do NOT trust zero-hit reports.")
    return 0 if bad == 0 else 1


# ---------------------------------------------------------------------------
# Output rendering
# ---------------------------------------------------------------------------
def registry_init_cli():
    """拍板子命令的完整可执行路径（schema 主权方在 vn-translation 那边）。"""
    return os.path.join(os.path.dirname(os.path.dirname(SCRIPT_DIR)),
                        _SIBLING_REL, "punct_registry_init.py")


def not_locked_lines(stats, registry_path, require_locked=None):
    """[NOT LOCKED]：制式键位未拍板的具名清单 + 确切补键命令（约束 3 的正题）。

    为什么不能默默略过：档案里那句「去项目标点登记表查锁定形，未锁定即落挂起」以前对
    引号/破折号/空格是不可执行的——表里没地方可查，工具也不说，于是“没报”被读成“没违规”。
    本函数就是把“查不到”本身变成显式输出。默认不改 rc（它是情报，不是新闸门）；
    要把它当硬闸门用 --require-locked（并入 rc=4 的未校验桶）。
    """
    if not registry_path:
        # 没给登记表时不报：那一刻用户根本没开「项目拍板」这条路，报 5 槽×N 语只会把
        # 真正的缺口（PARTIAL CLASSES / NO CANONICAL）埋进噪音里。老行为一字不改。
        return []
    rows = []
    for lang in sorted(stats.get("langs_seen") or ()):
        # 制式五槽之外，还要点名**显式写 null** 的码点类（卡点 5：ellipsis 以前从不露面）。
        miss = list(registry_undecided_slots(lang))
        for _c in registry_explicit_null_classes(lang):
            if _c not in miss:
                miss.append(_c)
        miss = tuple(sorted(miss))
        if miss:
            # 补键命令里的键名必须是**登记表自己那个键**（例 fr_FR），不是 termdb 短码 fr：
            # 拿短码去跑 init decide 会在表里新开一个条目，看上去 rc=0 成功了，实际把用户
            # 引到一处永远不会被读到的死键上（2026-10-06 变异反证实跑仍抓到了这一条）。
            rows.append((_registry_key_for(lang) or canonical_key_for(lang), lang, miss))
    if not rows:
        return []
    _reg = os.path.abspath(registry_path)
    out = ["    [NOT LOCKED] %d 个语向的制式键位/码点类未拍板（未拍板 ≠ 禁用；本轮未回退内置"
           " PROFILES/CANONICAL 的默认形去猜）：" % len(rows)]
    for key, _lang, miss in rows:
        out.append("      %-12s 缺槽=%s" % (key, ",".join(miss)))
        _args, _hand = [], []
        for p in miss:
            if p in REGISTRY_HAND_ONLY_CLASSES:
                _hand.append(p)      # 六槽之外：decide 写不了它，给不可执行的命令就是假绿
                continue
            _rhs = ("<U+XXXX[.n]>" if p in REGISTRY_DECIDABLE_CLASSES
                    else ("<keep_nbsp|keep_narrow_nbsp|keep_plain_space|as_is>"
                          if p.endswith("nbsp_policy")
                          else ("<U+XXXX|none>" if p.endswith("before_high_punct")
                                else ("<U+XXXX,U+XXXX>" if p.startswith("quotes.")
                                      else "<U+XXXX[,U+XXXX...]>"))))
            _args.append("--decide '%s.%s=%s'" % (key, p, _rhs))
        if _args:
            out.append("        补：%s decide --registry \"%s\" %s --basis '<拍板出处>'"
                       % (registry_init_cli(), _reg, " ".join(_args)))
        if _hand:
            out.append("        手写（不在主权六槽里，decide 写不了它）：在 \"%s\" 的 %r 条目里给 %s"
                       " 各写一个 \"\\uXXXX\"，并与已有 basis/status 共存"
                       % (_reg, key, ",".join(_hand)))
    if require_locked is None:
        out.append("      （以上只报告不改判定；要把它当硬闸门：--require-locked 让它进 rc=4 的"
                   "未校验桶）")
    return out


def unvalidated_diagnosis(stats, langs_filter=None):
    # R2（2026-10-05 E2E）：旧的补救句对每一种情况都写 "lang_map.json + CANONICAL"，
    # 把病因指错了地方——实测 it 早就在 lang_map（it -> it_IT），缺的只是 CANONICAL 表；
    # 而 es 什么都没缺，它只是不在 --langs it 的筛选口径里。本函数按实际缺的那张表说话。
    # 返回 [(lang, bucket, cause)]；空表 = 所选语言全部真校验过。
    out = []
    for lang in sorted(stats["uncovered_langs"]):
        ln = norm_lang(lang)
        if langs_filter and any(norm_lang(c) == ln for c in langs_filter):
            out.append((lang, "NO CANONICAL", "listed in --langs but absent from CANONICAL"))
            continue
        if langs_filter:
            out.append((lang, "OUT OF SCOPE",
                        "not in the selected scope (--langs %s); no table is missing for it"
                        % ",".join(langs_filter)))
        else:
            out.append((lang, "NOT ACTIVE",
                        "neither ACTIVE_LANGS nor SUSPENDED_LANGS covers it"))
    for lang in sorted(stats["unregistered_langs"]):
        if lang in LANG_MAP:
            out.append((lang, "NO CANONICAL",
                        "lang_map already bridges %s -> %s, so the missing table is "
                        "CANONICAL (not lang_map)" % (lang, norm_lang(lang))))
        elif norm_lang(lang) != lang:
            out.append((lang, "NO CANONICAL",
                        "lang_map maps %s -> %s but CANONICAL has no such key"
                        % (lang, norm_lang(lang))))
        else:
            out.append((lang, "NO LANG_MAP",
                        "no lang_map.json bridge entry for this code, and no CANONICAL key"))
    for lang in sorted(stats.get("partial_class_langs") or {}):
        _miss = stats["partial_class_langs"][lang]
        out.append((lang, "PARTIAL CLASSES",
                    "config = %s; classes %s absent -> those checks silently skip, so %s is "
                    "NOT fully validated (see [FILL] for the exact key to add)"
                    % (canonical_provenance(lang), "/".join(_miss), lang)))
    return out


def next_step_lines(diag, stats, db_path, langs_filter, registry_path=None,
                    lang_map_path=None):
    """未校验语向的**可执行**下一步（R2 C3 的正题）。

    旧版只有一句硬编码：
        python punct_guard.py scan --db X --langs all --layer termdb
    缺口长在**表**里，参数换不出数据，于是这条命令原样复跑还是 rc=4——自引用循环。
    现在每一行都说清三件事：改哪个文件（[FILL] table=）、补哪个键的哪几类（missing=）、
    补完之后重跑哪一条。本轮若已经带了 --registry，就明确标 [SAME-COMMAND]：这条命令和
    刚才跑的那条一样，不复跑它才对，先补数据。
    """
    if not diag:
        return []          # 没有缺口就不许出现补救步骤，免得全绿报告和 PARTIAL 报告同长相
    _db = os.path.abspath(db_path)
    _langs = ",".join(langs_filter) if langs_filter else "all"
    _reg = (os.path.abspath(registry_path) if registry_path
            else os.path.join(os.path.dirname(_db), "punct_registry.json"))
    body = []
    for _lg, _bucket, _cause in diag:
        if _bucket == "OUT OF SCOPE":
            body.append("      [SCOPE] %-12s 本轮 --langs 不含它，缺的不是表；要领这个语向就"
                        "把它加进 --langs，否则忽略此行" % _lg)
            continue
        if _bucket == "NO LANG_MAP":
            body.append("      [BRIDGE] %-11s 表=%s 需补 {\"langs\": {\"%s\": \"<game/tl 目录名>\"}}"
                        % (_lg, os.path.abspath(lang_map_path or LANG_MAP_PATH), _lg))
        _miss = (stats.get("partial_class_langs", {}).get(_lg)
                 if _bucket == "PARTIAL CLASSES" else canonical_missing_classes(_lg))
        body.append("      [FILL] %-12s missing=%s table=%s"
                    % (canonical_key_for(_lg), ",".join(_miss) or "-", _reg))
    out = ["    下一步（补的是表里的数据，不是再换一个参数）："]
    out.extend(body)
    out.append("      形状：%s   basis=出处，status 必须是 decided" % REGISTRY_SHAPE_HINT)
    if not registry_path:
        out.append("      生成登记表：python %s init --tl <project>/game/tl --out \"%s\""
                   % (os.path.join(os.path.dirname(os.path.dirname(SCRIPT_DIR)),
                                   _SIBLING_REL, "punct_registry_init.py"), _reg))
        out.append("      （建议落点是惯例位置 <project>/AGENTS/docs/punct_registry.json，"
                   "上面按 db 同目录推的，按项目实际路径替换）")
        out.append("      内置 CANONICAL 在技能文件 %s —— 项目侧不要改它，用 --registry 覆盖"
                   % os.path.abspath(__file__))
    _cmd = ("python %s scan --db \"%s\" --langs %s --layer termdb --registry \"%s\""
            % (os.path.abspath(__file__), _db, _langs, _reg))
    if lang_map_path:
        _cmd += " --lang-map \"%s\"" % os.path.abspath(lang_map_path)
    out.append("      补完后复跑：%s" % _cmd)
    if registry_path:
        out.append("      [SAME-COMMAND] 本轮已带 --registry %s：上面那条就是刚跑过的命令，"
                   "原样复跑不会变绿，必须先按 [FILL] 行补齐它点名的类" % _reg)
    return out


def tl_translation_evidence(target):
    u"""同轮译文证据（R9，CI-终版认证I H-I3）：target 下几个 rpy、几行真 new 译文。

    与 Health Rule #4 同一口径：注释行、`old` 源文槽、`translate` 块头都不算；引号里
    为空（new ""）还没翻，也不算证据。本工具不猜路径——没传 --tl 就返回 None，由调用
    方（audit_all 自己数一份）决定是否升级警示。
    """
    if not target:
        return None
    if not os.path.isdir(target):
        return (0, 0)
    n_files = n_lines = 0
    for root, _dirs, files in os.walk(target):
        if os.sep + "cache" in root or root.endswith(os.sep + "cache"):
            continue
        for name in files:
            if not name.endswith(".rpy"):
                continue
            _hit = 0
            try:
                with io.open(os.path.join(root, name), encoding="utf-8",
                             errors="replace") as fh:
                    for line in fh:
                        s = line.strip()
                        if (not s or s.startswith("#") or s.startswith("translate ")
                                or s.startswith("old ") or s.startswith("new $")):
                            continue
                        m = re.match(r'^new\s+"(.*)"\s*$', s)
                        if not m or not m.group(1).strip():
                            continue
                        _hit += 1
            except (IOError, OSError):
                continue
            if _hit:
                n_files += 1
                n_lines += _hit
    return (n_files, n_lines)


def empty_db_lines(stats, tl_evidence=None):
    u"""[EMPTY-DB]：0 条目／0 词形时的可见结论行（R9）。

    entries_total 是"库里有多少"，forms_checked 是"本轮比了多少"，任一为零就意味着这一
    层根本没有事实进入比对。健康律 #5（零命中前先自证能命中）在这种轮次里从来没被满足，
    所以 "ZERO MISMATCHES" 这句结论禁用。返回行不含 issues 计数，也不含 NOT COVERED／
    NO CANONICAL 这些既有具名桶，上游 find_int 口径不受影响；rc 一律不动。
    """
    out = ["## Result: NOTHING CHECKED (0 word form entered comparison) - "
           "zero-hit NOT self-proven",
           "  [EMPTY-DB] 术语库 %d 条 / 本轮比对 %d 个词形 ⇒ termdb 层未做任何比对；"
           % (stats["entries_total"], stats["forms_checked"]),
           "   按健康律 #5，没自证能命中的零命中不作数，故本轮不给 ZERO-MISMATCHES 级结论。",
           "  注：本标签只描述覆盖面，不改变 rc（结构无事故仍 0）。"]
    n_files, n_lines = tl_evidence if tl_evidence else (0, 0)
    if n_files:
        out.append("  [WARN][EMPTY-DB] 同轮 game/tl 下有 %d 个 rpy / %d 行译文，术语库却 %d 条"
                   " ⇒ 译文在跑而没有词形依据，这是事故不是绿；下一步：termdb_init 录入拍板"
                   "条目，或确认本项目确实无术语库。"
                   % (n_files, n_lines, stats["entries_total"]))
    elif tl_evidence is None:
        out.append("  (同轮译文证据：本轮未传 --tl，本工具不猜路径；聚合链路 audit_all 会"
                   "自己数并升 WARN)")
    else:
        out.append("  (同轮译文证据：该 --tl 目录下没有非空 new 译文 ⇒ 不升级)")
    return out


def render_scan_report(results, stats, db_path, unvalidated=(), next_steps=(),
                       not_locked=(), tl_evidence=None):
    """Render scan results as ASCII-safe report (Windows console discipline).

    next_steps（R2 C3）：可执行的补表步骤要进报告本体，否则 --out 落盘后只剩一句走不通的
    旧建议，读报告的人拿不到"往哪个键补什么"。
    not_locked（U3）：制式键位的未拍板清单同理——“查不到”必须写在纸上，不能只活在工具
    记忆里；它不改变上面的 PARTIAL / ZERO MISMATCHES 结论口径。
    """
    lines = []
    lines.append("# punct_guard scan report")
    lines.append("# Source: %s" % os.path.basename(db_path))
    lines.append("# Health Rule #1: codepoint-precise, NO NFKC/NFC normalization")
    lines.append("# Health Rule #2: per-language canonical config")
    lines.append("# Health Rule #3: termdb registration layer only")
    lines.append("# Health Rule #6: skips counted below")
    lines.append("")
    lines.append("## Summary")
    lines.append("  entries_total:            %d" % stats["entries_total"])
    lines.append("  entries_scanned:          %d" % stats["entries_scanned"])
    lines.append("  entries_skipped_suspended:%d" % stats["entries_skipped_suspended"])
    lines.append("  entries_skipped_no_forms: %d" % stats["entries_skipped_no_forms"])
    lines.append("  entries_skipped_uncovered: %d" % stats["entries_skipped_uncovered"])
    lines.append("  entries_skipped_unregistered: %d" % stats["entries_skipped_unregistered"])
    for _k, _lbl in (("uncovered_langs", "NOT COVERED (not active, not suspended)"),
                     ("unregistered_langs", "NO CANONICAL CONFIG (codepoints not validated)")):
        if stats[_k]:
            lines.append("  [!] %-42s %s" % (_lbl + ":",
                       ", ".join("%s x%d" % (a, b) for a, b in sorted(stats[_k].items()))))
    if (stats["uncovered_langs"] or stats["unregistered_langs"]
            or stats.get("partial_class_langs")):
        lines.append("      Word forms above were NEVER (fully) validated. The gap lives in a TABLE,")
        lines.append("      not in a flag: fill the key named by [FILL] below (project-side --registry")
        lines.append("      punct_registry.json) and rerun. Re-running this unchanged command reproduces")
        lines.append("      rc=4; either way this is not a clean bill of health.")
    for _lg, _bucket, _cause in unvalidated:
        lines.append("  [NOT VALIDATED] %-8s %-13s cause: %s" % (_lg, _bucket, _cause))
    for _l in next_steps:
        lines.append(_l)
    for _l in not_locked:
        lines.append(_l)
    lines.append("  forms_checked:            %d" % stats["forms_checked"])
    lines.append("  forms_clean:              %d" % stats["forms_clean"])
    lines.append("  forms_with_issues:        %d" % stats["forms_with_issues"])
    lines.append("  issues_total:             %d" % stats["issues_total"])
    lines.append("")
    if stats["by_lang"]:
        lines.append("## Issues by language")
        for lang, cnt in sorted(stats["by_lang"].items()):
            lines.append("  %-8s %d" % (lang, cnt))
        lines.append("")
    if stats["by_class"]:
        lines.append("## Issues by class")
        for cls, cnt in sorted(stats["by_class"].items()):
            lines.append("  %-30s %d" % (cls, cnt))
        lines.append("")
    if stats["skipped_langs"]:
        lines.append("## Skipped languages (Health Rule #6)")
        for lang, cnt in sorted(stats["skipped_langs"].items()):
            lines.append("  %-8s %d forms skipped" % (lang, cnt))
        lines.append("")
    if results:
        lines.append("## Mismatch details")
        for r in results:
            lines.append("  [%s] id=%-20s lang=%-6s status=%s"
                         % (r["source"], r["id"], r["lang"], r["status"]))
            # Print text with codepoint annotations for non-ASCII
            annotated = ""
            for ch in r["text"]:
                if ord(ch) > 127:
                    annotated += "<U+%04X>" % ord(ch)
                else:
                    annotated += ch
            lines.append("    text: %s" % r["text"])
            lines.append("    codepoints: %s" % annotated)
            for iss in r["issues"]:
                lines.append("    ISSUE: %s | found=%s expected=%s | %s"
                             % (iss[0], iss[1], iss[2], iss[3]))
            lines.append("")
    else:
        # R2：只要有语言从没被校验过，就禁止给出 "ZERO MISMATCHES" 结论。
        if unvalidated:
            lines.append("## Result: PARTIAL - %d language(s) NOT validated" % len(unvalidated))
            lines.append("  (issues_total=0 covers ONLY the validated languages; the languages")
            lines.append("   named above were never probed, so this is NOT a zero-mismatch verdict)")
        elif not stats["entries_total"] or not stats["forms_checked"]:
            # R9（H-I3）：空骨架与截断库（有条目但 0 词形，认证 P5 病例）以前都能打出
            # "ZERO MISMATCHES"。分支顺序必须是 unvalidated -> 本档 -> ZERO：把本档放
            # 在前面会把 rc=4 的真红灯改写成话术，那等于为消现象而降既有 FAIL。
            lines.extend(empty_db_lines(stats, tl_evidence))
        else:
            lines.append("## Result: ZERO MISMATCHES")
            lines.append("  (selftest must have passed before trusting this)")
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="Volatile-codepoint scanner/fixer for termdb registration layer.",
        epilog=(
            "DISCIPLINE (Health Rule #4): If --layer corpus is used in future, "
            "the script MUST skip comment lines and `old` lines. "
            "Project ruling: source text lives in comments and old lines; "
            "never touch body lines and new lines. "
            "This batch ONLY allows --layer termdb."
        ))
    ap.add_argument("mode", nargs="?", default="scan", choices=["scan", "fix"],
                    help="scan=report only (default), fix=show/apply changes")
    ap.add_argument("--db", help="Path to termdb.yaml or directory containing it")
    ap.add_argument("--langs", help="Comma-separated language codes to check "
                    "(default: active 6 languages)")
    ap.add_argument("--layer", default="termdb", choices=["termdb", "corpus"],
                    help="Which layer to operate on (default: termdb)")
    ap.add_argument("--apply", action="store_true",
                    help="Actually write changes (fix mode only; default=dry-run)")
    ap.add_argument("--out", help="Write report to file (default: stdout)")
    ap.add_argument("--selftest", action="store_true",
                    help="Run built-in self-test (no project files needed)")
    # --- Optional write-guard overrides (fix --apply only).  All default to
    #     None/False, so existing CLI calls behave EXACTLY as before. ---
    ap.add_argument("--backup", help="Backup directory (default: "
                    "<root>/AGENTS/artifacts/_safewrite_backup)")
    ap.add_argument("--audit", help="Audit jsonl path (default: "
                    "<root>/AGENTS/artifacts/_safewrite_audit.jsonl)")
    ap.add_argument("--keep", type=int, help="Backup keep-N (default: 5)")
    ap.add_argument("--no-tmp", action="store_true",
                    help="Direct-write fallback (no atomic tempfile)")
    ap.add_argument("--safewrite-dir", help="Directory containing safewrite.py "
                    "(auto-detected from the sibling skill by default)")
    # --- 项目侧注入口（R2 C3）：缺文件/坏数据一律非 0，绝不"看不懂就当没给"。 ---
    ap.add_argument("--registry", help="Project punct_registry.json used as a CANONICAL "
                    "override: top-level keys are literally game/tl/<dir> names, each mapping "
                    "to %s. 三态：实形=已拍板，纳入严格比对；null/空数组/整槽缺席=未拍板，"
                    "报 [NOT LOCKED] 并给出补键命令（未拍板≠禁用该语，也绝不回退内置默认形）；"
                    "空串/非法定形/未知子槽=数据事故，整轮 rc=3。"
                    % REGISTRY_SHAPE_HINT)
    ap.add_argument("--require-locked", dest="require_locked", metavar="SLOTS",
                    help="严格档：把制式槽仍未拍板的语向并入未校验桶（rc=4）。值为逗号分隔的"
                    "槽路径或 all；不传则保持旧行为（[NOT LOCKED] 只报告不改判定）。可用槽：%s"
                    % ",".join(REGISTRY_SLOT_PATHS))
    ap.add_argument("--fail-on-issue", dest="fail_on_issue", action="store_true",
                    help="把“与登记形不符”从纯报告升成闸门：只要 issues_total>0 就退 rc=5。"
                         "不加此开关时保持旧口径（scan 的 rc 只反映校验覆盖度，mismatch 不给 0 以外）")
    ap.add_argument("--lang-map", help="Project language bridge json {\"langs\": {short: locale}} "
                    "overriding scripts/lang_map.json (exact whole-name matching only)")
    ap.add_argument("--tl", help="R9: optional game/tl root used ONLY as translation "
                    "evidence, so an empty termdb escalates to [WARN][EMPTY-DB] in the "
                    "report. It never changes the exit code; omitting it still prints "
                    "[EMPTY-DB] but without the escalation (the tool will not guess "
                    "paths).")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    if args.layer == "corpus":
        sys.exit("[BLOCKED] --layer corpus is reserved for future use. "
                 "This batch only allows --layer termdb (Health Rule #3). "
                 "DISCIPLINE: corpus layer MUST skip comment lines and `old` lines.")

    if not args.db:
        ap.error("--db is required for scan/fix modes")

    langs_filter = None
    if args.langs:
        langs_filter = [x.strip() for x in args.langs.split(",")]

    # 注入口落地（R2 C3）。全部在扫描之前生效，所以 scan / fix 两条模式吃同一份配置。
    global LANG_MAP, CANONICAL_OVERLAY, CANONICAL_OVERLAY_SOURCE
    CANONICAL_OVERLAY_NOTES[:] = []
    if args.registry and not os.path.isfile(args.registry):
        print("[MISSING] --registry 指向的登记表不存在：%s" % os.path.abspath(args.registry))
        print("          生成：python %s init --tl <project>/game/tl --out \"%s\""
              % (os.path.join(os.path.dirname(SCRIPT_DIR), _SIBLING_REL,
                              "punct_registry_init.py"), os.path.abspath(args.registry)))
        return 3
    if args.lang_map and not os.path.isfile(args.lang_map):
        print("[MISSING] --lang-map 指向的桥表不存在：%s" % os.path.abspath(args.lang_map))
        print("          形状：{\"langs\": {\"<termdb 短码>\": \"<game/tl 目录名>\"}}")
        return 3
    if args.lang_map:
        LANG_MAP = load_lang_map(args.lang_map)
        print("[lang-map] 本轮用项目侧桥表：%s（内置 %s 已被覆盖）"
              % (os.path.abspath(args.lang_map), LANG_MAP_PATH))
    if args.registry:
        try:
            CANONICAL_OVERLAY = load_canonical_overlay(args.registry)
        except RegistryError as exc:
            print("[REGISTRY] 登记表不可信，整轮拒绝（不注入、不扫描）：%s" % exc)
            return 3
        CANONICAL_OVERLAY_SOURCE = os.path.abspath(args.registry)
        for _n in CANONICAL_OVERLAY_NOTES:
            print(_n)
        print("[registry] 已注入项目侧 CANONICAL 覆盖层：%s（覆盖语向 %s）"
              % (CANONICAL_OVERLAY_SOURCE,
                 ",".join(sorted(CANONICAL_OVERLAY)) or "(无，全部条目未拍板)"))

    if args.mode == "scan":
        entries = resolve_db(args.db)
        results, stats = scan_termdb(entries, langs_filter)
        _diag = unvalidated_diagnosis(stats, langs_filter)
        _next = next_step_lines(_diag, stats, args.db, langs_filter,
                                args.registry, args.lang_map) if _diag else []
        _rl = None
        if args.require_locked is not None:
            _rl = (tuple(REGISTRY_SLOT_PATHS)
                   if (args.require_locked or "all").strip().lower() == "all"
                   else tuple(x.strip() for x in args.require_locked.split(",") if x.strip()))
            _bad = [p for p in _rl if p not in REGISTRY_SLOT_PATHS]
            if _bad or not _rl:
                print("[ARG] --require-locked 里的 %s 不是已知槽；可用：%s"
                      % (", ".join(_bad) or "(空)", ",".join(REGISTRY_SLOT_PATHS)))
                return 3
        _notlocked = not_locked_lines(stats, args.registry, _rl)
        _rl_langs = ([] if _rl is None else
                     [lg for lg in sorted(stats.get("langs_seen") or ())
                      if set(_rl) & set(registry_undecided_slots(lg))])
        _tlev = tl_translation_evidence(args.tl)
        _empty_db = ((not stats["entries_total"]) or (not stats["forms_checked"]))
        report = render_scan_report(results, stats, args.db, _diag, _next,
                                    _notlocked, _tlev)
        _unchecked = sorted(set(list(stats["uncovered_langs"])
                                + list(stats["unregistered_langs"])
                                + list(stats["partial_class_langs"])
                                + list(_rl_langs)))
        if args.out:
            with io.open(args.out, "w", encoding="utf-8") as f:
                f.write(report + "\n")
            print("Report written to: %s" % os.path.abspath(args.out))
            if _empty_db and not _diag:
                # R9：--out 落盘时屏幕上只剩一句 "Report written"，报告里的话没人看见，
                # 那就又是一处静默。把空骨架结论段回显出来（只回显这一段）。
                for _l in empty_db_lines(stats, _tlev):
                    print(_l)
        else:
            print(report)
        if _unchecked:
            # P2-4: word forms in these languages were NEVER validated. While this list is
            # non-empty a clean issues_total is not a pass -> loud exit, not silent skip.
            print("[!] UNVALIDATED LANGUAGES: %s" % ", ".join(_unchecked))
            for _lg, _bucket, _cause in _diag:
                print("    - %-8s %-13s %s" % (_lg, _bucket, _cause))
            print("    PARTIAL - %d language(s) NOT validated; until then this scan is NOT"
                  " zero-mismatch. rc=4." % len(_diag))
            # 旧文本这里硬编码一句 "scan --db X --langs all --layer termdb"，而它本轮很可能
            # 已经就是这条命令（实测复跑仍 rc=4）。现在按分桶给可执行步骤；--out 时报告落盘了，
            # 所以把这同样几行打到控制台，不让它只活在文件里。
            if args.out:
                for _l in _next:
                    print(_l)
            else:
                print("    （可执行步骤见上面 [FILL]/[BRIDGE] 与 补完后复跑）")
            if _rl_langs:
                print("    [NOT LOCKED] --require-locked 把 %s 计为未校验（槽=%s）"
                      % (", ".join(_rl_langs), ",".join(_rl)))
            return 4
        if _notlocked:
            # 零缺口也不静默：[NOT LOCKED] 行必须到控制台，不让它只活在 --out 文件里。
            for _l in _notlocked:
                print(_l)
        if args.fail_on_issue and stats["issues_total"]:
            # 旧家规是“mismatch 从来不影响 scan 的 0”，那句不能默认破；但“点名了却报绿”
            # 对上层流程确实不够用，所以把它做成显式开关的 rc=5（非 0，但不与 1/3/4 混义）。
            print("[!] FAIL-ON-ISSUE: %d 处与项目登记形不符（Issues by class 已逐条列出）。"
                  "默认口径下 scan 不为此变红，本行由 --fail-on-issue 触发。rc=5"
                  % stats["issues_total"])
            return 5
        return 0

    elif args.mode == "fix":
        changes, backup_path = fix_termdb_file(
            args.db, langs_filter, apply=args.apply,
            backup_dir=args.backup, audit_path=args.audit, keep=args.keep,
            no_tmp=args.no_tmp, safewrite_dir=args.safewrite_dir)
        if FIX_BLOCKED_TARGETS:
            # FIX-1 写入闸门：自动改写的目标形必须有**项目拍板**依据。内置 CANONICAL 的默认形
            # 按档案纪律属伪锁定源，拿它往 termdb 里落字符就是工具替用户拍板——实测后果：泰文
            # 官方合法的三个 U+002E 被内置 "\u2026" 判成错形并改写回去，方向与规范相反。
            # 这里既不写盘也不给 0：宁可红，不可静默（rc=%d，与 1/3/4/5 都不混义）。
            print("[NOT DECIDED] fix 拒绝执行：%d 个「语向 x 可写类」的自动改写目标形没有项目"
                  "拍板依据（内置 CANONICAL 默认形**不算**拍板）：" % len(FIX_BLOCKED_TARGETS))
            for _lg, _cls, _builtin, _key in FIX_BLOCKED_TARGETS:
                print("    - lang=%-7s class=%-11s 登记键=%-9s 内置默认形=%s"
                      % (_lg, _cls, _key or canonical_key_for(_lg),
                         _cp_note(_builtin) if _builtin else "(内置也没有这一格)"))
            # 按**登记通道**分开给：能 decide 的给可执行命令，只能手写的绝不拼 `--decide`
            # （那条命令对 apostrophe 永远跑不通——把不可执行的命令抄给用户就是假绿）。
            _dec, _hand = [], []
            for _lg, _cls, _b, _key in FIX_BLOCKED_TARGETS:
                _k = _key or canonical_key_for(_lg)
                if _cls in REGISTRY_DECIDABLE_CLASSES:
                    _dec.append("--decide '%s.%s=<U+XXXX[.n]>'" % (_k, _cls))
                else:
                    _hand.append('%s.%s —— 不在主权六槽里，decide 写不了它：手写 "%s": '
                                 '\\uXXXX 进该语条目（照样要带 basis 与 status:"decided"）'
                                 % (_k, _cls, _cls))
            if _dec:
                print("    补键（可执行）：%s decide --registry \"%s\" %s"
                      " --basis '<拍板出处>'"
                      % (registry_init_cli(),
                         os.path.abspath(args.registry) if args.registry
                         else "<项目 punct_registry.json>", " ".join(_dec)))
            for _h in _hand:
                print("    补键（手写通道）：%s" % _h)
            print("    本轮%s，**未落盘**（下面 %d 处候选改写只是现场，一字节都没写）。rc=%d"
                  % ("--apply" if args.apply else "dry-run（未加 --apply）",
                     len(changes), RC_FIX_UNDECIDED))
            for c in changes:
                print("    [REFUSED] id=%s lang=%s" % (c["id"], c["lang"]))
                print("      old: %s" % c["old"])
                print("      new: %s" % c["new"])
            return RC_FIX_UNDECIDED
        if not changes:
            print("No changes needed.")
            return 0
        print("Changes (%d):" % len(changes))
        for c in changes:
            print("  [%s] id=%s lang=%s" % ("APPLIED" if args.apply else "DRY-RUN",
                                             c["id"], c["lang"]))
            print("    old: %s" % c["old"])
            print("    new: %s" % c["new"])
            print("    old non-ASCII CPs: %s" % c["old_codepoints"])
            print("    new non-ASCII CPs: %s" % c["new_codepoints"])
        if args.apply and backup_path:
            print("\nBackup saved to: %s" % backup_path)
            print("Atomic write completed. Readback verified.")
        elif not args.apply:
            print("\n[DRY-RUN] No files modified. Use --apply to write.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
