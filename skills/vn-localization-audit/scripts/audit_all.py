#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
audit_all.py -- Unified READ-ONLY localization-audit entry (vn-localization-audit).

WHY
    Running a full audit pass used to mean invoking 7-8 separate gate scripts,
    each one a separate Bash round-trip + a separate output read for the agent.
    Round-trips (not single-call size) are the dominant billing factor. This
    entry collapses the whole in-use gate chain into ONE command that produces
    ONE compact machine-readable summary (a few dozen ASCII lines) plus one
    detail file per step. The agent reads the summary and is done.

DESIGN CONTRACT (see task requirements)
    * Dependency order is fixed: data-layer check -> whitelist -> mechanical
      scan -> symbol scan -> font coverage -> block reconciliation ->
      regression matrix. Wrong order = conclusions drawn from dirty data.
    * Every SKIP is counted and carries a reason. Never a silent `continue`.
    * Unified exit-code semantics (below). The "prove-you-can-hit before you
      claim zero-hit" selftest rule is enforced at the entry layer via a
      pre-flight phase (mech_lang --selftest, punct_guard --selftest).
    * --only / --skip select steps; --fail-fast stops on first FAIL.
    * PURE READ-ONLY BY DEFAULT. Any write action needs an explicit flag:
        - --allow-write       : regenerate whitelist.json / badforms.json
        - --allow-game-write  : verify_gate (DELETES .rpyc, RECOMPILES into
                                game/, and LAUNCHES the game). OFF by default
                                and highlighted loudly when enabled.
    * No step is run twice. Complementary tools (mech_scan S3/S4 + mech_lang
      S1-S4) are both run because the SKILL documents them as a pair; their
      counts are reported separately, never merged/double-counted.
    * Two output layers: SUMMARY.txt (ASCII, dozens of lines, per-step
      PASS/FAIL/SKIP + key counts, no embedded source text) and one detail
      file per step (full raw tool output).
    * A single step failing does NOT swallow the rest (default: run all, then
      summarize); --fail-fast for the opposite.
    * Cross-project: languages, directory shapes and fact-source paths are all
      parameterized or auto-probed. NO project absolute path is hardcoded. If
      something cannot be probed, the step reports SKIP with a reason.

PORTABILITY / TOOL LOCATION
    This file lives in <skills>/vn-localization-audit/scripts/. Sibling gate
    tools are located relative to __file__ (same technique as run_regression.py):
        SKILLS = <...>/.agents/skills
        vn-termdb/scripts/{termdb_init,gen_whitelist,punct_guard}.py
        renpy-vn-translation/scripts/{font_coverage,verify_gate}.py
        vn-localization-audit/scripts/{mech_scan,mech_lang,content_match,
                                    consistency_check,wiring_check}.py
        vn-localization-audit/tests/run_regression.py
    Only the Python standard library is imported here. Wrapped tools may need
    PyYAML / fontTools; if such a tool fails to run, the step reports it
    honestly (FAIL/SKIP) instead of faking a pass.

EXIT CODES
    0  every executed step PASS or legitimately SKIP; pre-flight selftests OK.
    1  at least one step FAIL (real findings or a gate error).
    2  configuration / usage error (project or tl dir not found, no languages,
       a required path missing and not probeable).  Since R2 C5 this also covers
       the missing --out-dir ([MISSING]) and an --out-dir inside the skills tree
       ([POLLUTION]) -- both refuse the run before anything is written.
    2  另含 C12 的入口前提：lang_coverage 步骤本身不参与退出码，它 FAIL 走 1。

K4（2026-10-07）被调方分流口径：gen_whitelist 的 rc 只给粗粒度成败，**细分原因看它输出的
    那一行 `EXIT_REASON=<TOKEN>[+TOKEN...]`**（本入口按 parse_exit_reason + GW_PASS_REASONS
    fail-closed 判定：整行缺失/未知 token/UNMAPPED_RC* 一律 FAIL）。缺 --out-dir 在 --dry 档
    是合法用法，标签 MISSING_ARG，不参与判红。
K4-R5（2026-10-08）**本入口自己也打标签**。CE-6 §2.3 实测：未知开关 / 项目根不存在 /
    --out-dir 指进技能目录 / 缺 --out-dir 四种病因**全是 rc=2 且零标签**，新人无法分流。现在
    整轮**恰好一行** `EXIT_REASON=<TOKEN>[+附加…]`：主病因在前，附加信号在后（附加不参与 rc）。
    全部 token 枚举（与源码 AA_PRIMARY_REASONS/AA_EXTRA_REASONS **双向**对账，--selftest 有
    断言钉住：任何一侧漏登记都会红）：
    AA_TOKENS: BEGIN
      OK                rc=0  已执行步全 PASS/合法 SKIP，pre-flight 也自证过
      STEP_FAIL         rc=1  至少一步 FAIL（真发现或闸门报错）
      PREFLIGHT_FAIL    rc=3  闸门自证不过，本轮所有"零命中"都不可信
      SELFTEST_PASS     rc=0  --selftest 断言全过
      SELFTEST_FAIL     rc=1  --selftest 有断言不过
      USAGE_ERROR       rc=2  argparse 用法错（未知开关/缺必需参数）；点名不上的配置病因也归它
      HELP_ONLY         rc=0  --help 只读咨询，压根没跑审计
      OUTDIR_MISSING    rc=2  没给 --out-dir（R2 C5：建目录之前拦住，本轮零写盘）
      OUTDIR_POLLUTION  rc=2  --out-dir 落在技能目录树内（拒绝写回全机共享区）
      PROJECT_MISSING   rc=2  --project 指的项目根找不到
      GAMEDIR_MISSING   rc=2  项目根在，game/ 不在
      TLDIR_MISSING     rc=2  game/ 在，game/tl 不在
      LANGS_NONE        rc=2  tl 下没有任何语向被选中（--langs 打空或被 --skip-langs 全摘）
      CRASH             rc=1  未捕获异常（rc 与改动前一致，标签只多不减）
      REGISTRY_BAD      附加  免死金牌登记表读不了/指进技能树 → 本轮按 0 条采纳运行（不参与 rc）
      兜底形态（非全集成员，故不计入对账）：UNMAPPED_RC<code> —— rc 落进没人命名的空档 = 本入口自身缺陷
    AA_TOKENS: END
    **rc 数值一律不改**：标签是附加通道，只加不减，所以不可能把真错误挤成静默。rc=2 故意**不配**
    兜底名（五个 rc=2 病因必须自己点名）；rc 落进没人命名的空档 -> 末行退化为  UNMAPPED_RC<code>
    （本入口自身缺陷）；整轮标签行数 != 1 同样属自身缺陷 -> 强制非 0。
K7（2026-10-07）桥表生产者：项目侧 <project>/AGENTS/docs/lang_map.json 现在由 lang_coverage
    步骤在 --allow-write 档调 `gen_whitelist --emit-lang-map` 从技能侧逐字节派生；只读档不写
    盘，只在 reason/detail 里给出同一条命令。派生不覆盖已有不同内容（[CONFLICT] rc=3 -> FAIL）。
    3  pre-flight selftest FAILED: a gate cannot prove it can hit, so its
       zero-hit conclusions are NOT trustworthy. Fix the gate before believing
       any "clean" result.

USAGE
    python audit_all.py --project <root> --out-dir <dir>   # read-only full pass
    python audit_all.py --project <root> --out-dir <dir> --skip-langs de_DE,ja_JP,ru_RU,zh_TW
    python audit_all.py --project <root> --out-dir <dir> --only termdb_check,mech_scan
    python audit_all.py --project <root> --out-dir <dir> --allow-write  # regen whitelist
    python audit_all.py --selftest                      # prove steps can FAIL
    --out-dir 是**必填**（R2 C5）：以前不给就静默写 <cwd>/_audit_out，rc 不变、零警告、
    无落点校验，等于"审计产物在哪没人知道"，还会把上一轮的 SUMMARY.json 当 baseline 自我
    参照。现在缺参数 [MISSING] 退出码 2，落点若在技能目录内 [POLLUTION] 退出码 2，两条都在
    建目录之前拦住（本轮零写盘）。
"""
import argparse
import datetime
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import shutil
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.abspath(os.path.join(HERE, "..", ".."))
PY = sys.executable

# step-id -> (skill-dir, relative path inside that skill)
TOOL_REL = {
    "termdb_init":   ("vn-termdb",            "scripts/termdb_init.py"),
    "gen_whitelist": ("vn-termdb",            "scripts/gen_whitelist.py"),
    "punct_guard":   ("vn-termdb",            "scripts/punct_guard.py"),
    "font_coverage": ("renpy-vn-translation", "scripts/font_coverage.py"),
    "verify_gate":   ("renpy-vn-translation", "scripts/verify_gate.py"),
    "mech_scan":     ("vn-localization-audit", "scripts/mech_scan.py"),
    "mech_lang":     ("vn-localization-audit", "scripts/mech_lang.py"),
    "content_match": ("vn-localization-audit", "scripts/content_match.py"),
    "halluc_latin":  ("vn-localization-audit", "scripts/halluc_latin.py"),
    "script_purity": ("vn-localization-audit", "scripts/script_purity.py"),
    "consistency":   ("vn-localization-audit", "scripts/consistency_check.py"),
    "wiring_check":  ("vn-localization-audit", "scripts/wiring_check.py"),
    "run_regression": ("vn-localization-audit", "tests/run_regression.py"),
}

# Canonical dependency order. `preflight` is the selftest gate that must pass
# before any zero-hit conclusion is trusted.
STEP_ORDER = [
    "preflight", "termdb_check", "lang_coverage", "gen_whitelist", "mech_scan",
    "mech_lang", "punct_guard", "script_purity", "font_coverage", "content_match",
    "halluc_latin",
    "consistency", "wiring_check", "run_regression", "verify_gate",
]

# --only 只能"加步骤"，不能把闸门摘掉（C12）：覆盖判定一旦被收窄排除，未登记语向
# 就又回到"整轮报绿"。要排除只有一条路：显式 --skip <step>，那会留下 SKIP + reason。
UNBYPASSABLE = ("lang_coverage",)

STEP_TITLE = {
    "preflight":     "preflight selftest (mech_lang+punct_guard)",
    "termdb_check":  "termdb data-layer check",
    # C12（R2）：桥表覆盖判定独立成步，且**不受 --allow-write 门控**（只读也能判）。
    "lang_coverage": "tl language coverage (NOT COVERED gate)",
    "gen_whitelist": "gen whitelist (WRITE-gated)",
    "mech_scan":     "mech_scan (S3/S4 strings)",
    "mech_lang":     "mech_lang (S1-S4 + terms + struct)",
    "punct_guard":   "punct_guard scan (volatile codepoints)",
    "script_purity":  "script_purity (unicode block whitelist, report-level)",
    "font_coverage": "font_coverage (glyph cmap)",
    "content_match": "content_match (block reconciliation)",
    "halluc_latin":  "halluc_latin (M23 advisory, th/ko only)",
    "consistency":   "consistency_check (agent profile common blocks)",
    "wiring_check":  "wiring_check (M20 unwired fields)",
    "run_regression": "run_regression (gate matrix)",
    "verify_gate":   "verify_gate (GAME-WRITE-gated)",
}

PASS, FAIL, SKIP = "PASS", "FAIL", "SKIP"
# WARN  = advisory finding: reported + counted, but does NOT drive exit 1.
#         font_coverage is WARN per the 2026-09-03 user ruling ("coverage is a
#         warning, not a hard gate"); numbers/details/counts are all preserved.
# ADJUDICATED = every finding of the step matches the narrow-key adjudicated
#         registry. The wrapped gate STILL scanned and reported the raw finding
#         (the overlay lives only here at the entry layer, coverage unchanged);
#         it is a previously-ruled item, so it does NOT drive exit 1 either.
WARN, ADJUDICATED = "WARN", "ADJUDICATED"


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def tool_path(step_tool):
    rel = TOOL_REL.get(step_tool)
    if not rel:
        return None
    p = os.path.join(SKILLS, rel[0], rel[1].replace("/", os.sep))
    return p if os.path.isfile(p) else None


def sh(cmd, timeout=900):
    """Run a command, capture bytes, decode utf-8 (never trust the console).
    Returns (rc, text). rc=None means the tool could not be executed."""
    # shell=False: cmd 必须是参数列表（固定可执行体 + 逐项参数），不经过 shell
    try:
        r = subprocess.run(cmd, shell=False, capture_output=True, timeout=timeout)
    except Exception as exc:                                    # noqa: BLE001
        return None, "[audit_all] failed to execute: %s\n cmd: %s" % (
            exc, " ".join(str(c) for c in cmd))
    out = r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
    return r.returncode, out


def find_int(pattern, text, default=0, group=1):
    m = re.search(pattern, text)
    return int(m.group(group)) if m else default


def find_all_int(pattern, text, group=1):
    return [int(m.group(group)) for m in re.finditer(pattern, text)]


# --------------------------------------------------------------------------- #
# K4（2026-10-07）消费侧：gen_whitelist 的分流**看标签不看 rc**。
# 它每轮恰好打一行 `EXIT_REASON=<TOKEN>[+TOKEN...]`（纯 ASCII）。判定 fail-closed：
# 整行缺失、多于一条、出现未登记 token、出现 UNMAPPED_RC*，一律"不通过"。
# --------------------------------------------------------------------------- #
GW_KNOWN_REASONS = set([
    "OK", "SCAN_HITS", "MISSING_ARG", "POLLUTION", "NOT_COVERED", "CRASH",
    "USAGE_ERROR", "DB_ARG_MISSING", "DB_MISSING", "DB_FORMAT",
    "LANG_MAP_MISSING", "SCAN_DIR_MISSING", "EMIT_DERIVED", "EMIT_ALREADY",
    "EMIT_CONFLICT", "EMIT_BUILTIN_FALLBACK",
])
# 本步骤（--dry --scan，不带 --out-dir）里**允许**判通过的全部 token：
# MISSING_ARG 是本步骤自己的合法调用形态（--dry 零写盘），SCAN_HITS/OK 是扫描结论。
GW_PASS_REASONS = set(["OK", "SCAN_HITS", "MISSING_ARG"])


def parse_exit_reason(text):
    u"""-> (行数, token 列表)。行数 != 1 本身就是契约破坏，交给调用方判红。"""
    ls = [ln.strip() for ln in (text or "").splitlines()
          if ln.strip().startswith("EXIT_REASON=")]
    if not ls:
        return 0, []
    return len(ls), [t for t in ls[0][len("EXIT_REASON="):].split("+") if t]


# --------------------------------------------------------------------------- #
# K4-R5（2026-10-08）生产侧：本入口自己也要打一行 `EXIT_REASON=<TOKEN>[+附加…]`。
# 以前只有消费侧（上面那组 GW_* 常量），自己被四类病因挤在 rc=2 上零标签（CE-6 §2.3）。
# 枚举与模块 docstring 的 `AA_TOKENS: BEGIN/END` 段**双向**对账（--selftest 断言）。
# --------------------------------------------------------------------------- #
AA_OK = "OK"
AA_STEP_FAIL = "STEP_FAIL"
AA_PREFLIGHT_FAIL = "PREFLIGHT_FAIL"
AA_SELFTEST_PASS = "SELFTEST_PASS"
AA_SELFTEST_FAIL = "SELFTEST_FAIL"
AA_USAGE_ERROR = "USAGE_ERROR"
AA_HELP_ONLY = "HELP_ONLY"
AA_OUTDIR_MISSING = "OUTDIR_MISSING"
AA_OUTDIR_POLLUTION = "OUTDIR_POLLUTION"
AA_PROJECT_MISSING = "PROJECT_MISSING"
AA_GAMEDIR_MISSING = "GAMEDIR_MISSING"
AA_TLDIR_MISSING = "TLDIR_MISSING"
AA_LANGS_NONE = "LANGS_NONE"
AA_CRASH = "CRASH"
# 附加信号：**不参与 rc**，只跟在主病因后面（这类病今天是静默降级的）。
AA_REGISTRY_BAD = "REGISTRY_BAD"

AA_PRIMARY_REASONS = [
    AA_OK, AA_STEP_FAIL, AA_PREFLIGHT_FAIL, AA_SELFTEST_PASS, AA_SELFTEST_FAIL,
    AA_USAGE_ERROR, AA_HELP_ONLY, AA_OUTDIR_MISSING, AA_OUTDIR_POLLUTION,
    AA_PROJECT_MISSING, AA_GAMEDIR_MISSING, AA_TLDIR_MISSING, AA_LANGS_NONE,
    AA_CRASH,
]
AA_EXTRA_REASONS = [AA_REGISTRY_BAD]
AA_KNOWN_REASONS = set(AA_PRIMARY_REASONS) | set(AA_EXTRA_REASONS)
AA_UNMAPPED_PSEUDO = "UNMAPPED_RC<code>"
AA_TOKEN_DOC_ANCHOR = "AA_TOKENS: BEGIN"
AA_TOKEN_DOC_END = "AA_TOKENS: END"
# rc -> 兜底主病因。**故意不含 rc=2**：配了就等于允许"反正都叫 USAGE_ERROR"，那正是本次
# 要闭合的病；漏点名一次就退化成 UNMAPPED_RC2（fail-closed 可见，绝不静默）。
AA_RC_DEFAULT_REASON = {0: AA_OK, 1: AA_STEP_FAIL, 3: AA_PREFLIGHT_FAIL}
AA_STATE = {"primary": None, "extra": [], "printed": 0}


def aa_reset_reasons():
    u"""每轮开跑先清，不许把上一轮的病因带过来。"""
    AA_STATE["primary"] = None
    AA_STATE["extra"] = []


def aa_name_primary(token, force=False):
    u"""主病因先到先得；终局判定用 force=True 覆盖。"""
    if force or AA_STATE["primary"] is None:
        AA_STATE["primary"] = token


def aa_add_extra(token):
    if token not in AA_STATE["extra"]:
        AA_STATE["extra"].append(token)


def aa_classify_config(err):
    u"""resolve_paths 的四类配置病共用 rc=2（CE-6 A4 实测同码）—— 标签把它们拆开。"""
    e = (err or "").strip().lower()
    if e.startswith("project root not found"):
        return AA_PROJECT_MISSING
    if e.startswith("game dir not found"):
        return AA_GAMEDIR_MISSING
    if e.startswith("tl dir not found"):
        return AA_TLDIR_MISSING
    if e.startswith("no languages selected"):
        return AA_LANGS_NONE
    return AA_USAGE_ERROR


def aa_exit_reason(rc):
    u"""主病因在前、附加在后；没命名或名字不在枚举里 -> 兜底可见，绝不静默。"""
    p = AA_STATE["primary"]
    if not p or p not in AA_KNOWN_REASONS:
        p = AA_RC_DEFAULT_REASON.get(rc) or ("UNMAPPED_RC%s" % rc)
    parts = [p]
    for x in AA_STATE["extra"]:
        if x not in parts:
            parts.append(x)
    return "+".join(parts)


def aa_print_exit_reason(rc):
    u"""整轮**恰好一行**，落 stdout 末尾。token 里混进非 ASCII（中文串了进来）也是自身
    缺陷 -> 退化成 UNMAPPED_RC<n>，宁可见不可脏。"""
    line = u"EXIT_REASON=%s" % aa_exit_reason(rc)
    if not all(ord(c) < 128 for c in line):
        line = u"EXIT_REASON=UNMAPPED_RC%s" % rc
    AA_STATE["printed"] += 1
    sys.stdout.write(line + u"\n")


def aa_finish(rc):
    u"""唯一收尾出口：先打标签，再交给单行守卫。"""
    aa_print_exit_reason(rc)
    return aa_guard_single_label(rc)


def aa_guard_single_label(rc):
    u"""契约破坏守卫：标签打了**不止一行** = 本入口自身缺陷 -> 强制非 0（原本非 0 的保持
    原码，所以 rc 语义一个数都没动）。与打印拆成两个函数，是为了让 --selftest 能直接自证
    这条规则而**不真的多打一行**（否则自证本身就会破坏它要证的契约）。"""
    if AA_STATE["printed"] > 1:
        sys.stderr.write(u"[LABEL-BROKEN] EXIT_REASON 本轮打印 %d 行（契约=1），"
                         u"判本入口自身缺陷，退出码强制非 0。\n" % AA_STATE["printed"])
        rc = rc or 1
    return rc


def is_under(base, path):
    u"""path 是否落在 base 之内（含等于 base）。只用 abspath+normcase，不做 relpath——
    跨盘 relpath 会 ValueError（R2 C1 同款坑），这里要的是"别写回技能目录"，不需要相对化。"""
    b = os.path.normcase(os.path.abspath(base))
    p = os.path.normcase(os.path.abspath(path))
    return p == b or p.startswith(b + os.sep)


def actionable_steps(text, tokens=("[FILL]", "[BRIDGE]", "[SAME-COMMAND]", u"补完后复跑")):
    u"""从被调门门的输出里抠出可执行步骤行（C3：链路上不许再硬编码一句走不通的建议）。"""
    keep = [ln.strip() for ln in (text or "").splitlines() if any(t in ln for t in tokens)]
    return " | ".join(keep) if keep else "(gate gave no actionable step -> that is itself a gate bug)"


class Ctx(object):
    """Shared run context: resolved paths, language sets, output dir, trust."""
    def __init__(self, args):
        self.args = args
        self.results = []          # list of step-result dicts
        self.skip_count = 0        # global SKIP counter (req: never silent)
        self.trust = {"mech": None, "punct": None}   # pre-flight selftest verdicts
        self.detail_bytes = 0
        self.out_dir = None
        self.project = None
        self.game = None
        self.tl = None
        self.termdb = None
        self.whitelist = None
        self.block_exempt = None
        self.protected_lines = None   # M10 fact-source (renpy_protected_lines.json)
        self.punct_registry = None    # M20 audited registry (punct_registry.json)
        self.langs_all = []
        self.langs_sel = []
        self.langs_skip = []
        # adjudicated-registry overlay + quality-enhancement state (task24)
        self.adjudicated = {"mech": {}, "font": {}, "halluc": {},
                            "mech_n": 0, "font_n": 0, "halluc_n": 0,
                            "source": "none", "path": None}
        self.adj_hits = []          # matched registry entries (reason/date reporting)
        self.new_findings = 0       # findings NOT in registry (across steps)
        self.crosscheck = []        # [{metric,m1,m2,verdict}] double-path results
        self.coverage = {}          # files/lines/langs/skip self-proof
        self.baseline_digest = None # digest of previous run (for run-to-run diff)
        self.baseline_path = None
        self.diff = None

    def detail(self, name, text):
        """Write a detail file, track its byte size, return its path."""
        path = os.path.join(self.out_dir, name)
        with io.open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text if text.endswith("\n") else text + "\n")
        self.detail_bytes += os.path.getsize(path)
        return path

    def record(self, step, status, counts=None, reason="", detail="", langs_note=""):
        if status == SKIP:
            self.skip_count += 1
        rec = {
            "step": step, "status": status,
            "counts": counts or {}, "reason": reason,
            "detail": detail, "langs_note": langs_note,
        }
        self.results.append(rec)
        return rec


# --------------------------------------------------------------------------- #
# path / language resolution (cross-project, no hardcoded project path)
# --------------------------------------------------------------------------- #
def detect_project(given):
    if given:
        root = os.path.abspath(given)
        return root if os.path.isdir(os.path.join(root, "game")) else None
    cur = os.getcwd()
    for _ in range(8):
        if os.path.isdir(os.path.join(cur, "game", "tl")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return None


def probe_first(candidates):
    for c in candidates:
        if not c:
            continue
        if os.path.isdir(c):
            # A directory is not a fact source. os.path.exists() used to call it "found", so the
            # downstream tool got a folder path, exited, and the step reported a bogus FAIL.
            _hit = None
            try:
                _names = sorted(os.listdir(c))
            except OSError:
                _names = []
            for sub in _names:
                # R3 (2026-10-05 E2E): "registry" made the termdb slot silently hit
                # AGENTS/docs/punct_registry.json, so termdb_check/punct_guard both
                # reported a bogus FAIL with reason "structural errors". A probe that
                # only got a DIRECTORY may now match a file actually NAMED termdb*.
                if sub.endswith((".yaml", ".json")) and sub.startswith("termdb"):
                    _hit = os.path.join(c, sub)
                    break
            if _hit is None:
                continue
            c = _hit
        if os.path.isfile(c):
            return c
    return None


# --------------------------------------------------------------------------- #
# adjudicated-items registry + double-path cross-check + run-to-run diff
#
# NARROW-KEY, SELF-INVALIDATING registry. A finding is suppressed ONLY when its
# precise key matches a registered adjudicated item:
#     mech_scan     : (lang, file-basename, block_id, exact_string)
#     font_coverage : (lang, file-basename, codepoint)
#     halluc_latin  : (lang, file-basename, block_id, token)
# Coarse keys (whole screen / whole file) are FORBIDDEN by design. Because the
# key embeds the block content (exact string / codepoint), editing the block
# makes the key stop matching -> the item resurfaces as a real FAIL finding
# automatically. That is the self-invalidation which keeps exemptions from
# silently accumulating (no periodic manual re-audit needed).
#
# The overlay lives ONLY here at the entry layer. Wrapped gates are untouched
# and still report every raw finding, so running a gate alone shows the full
# unfiltered truth; detection coverage is never reduced.
# --------------------------------------------------------------------------- #
TRANS_RE = re.compile(r'^\s*translate\s+(\S+)\s+(\S+)\s*:')
NEWQ_RE = re.compile(r'^\s*(old|new)\s+"((?:\\.|[^"\\])*)"\s*(?:#.*)?$')
TRIPLE_RE = re.compile(r'^\s*(old|new)\s+"""(.*)$')


def resolve_block(path, lineno):
    """Return (block_id, exact_string) for a finding at 1-based lineno by
    walking up to the enclosing translate header -- mirrors mech_scan's own
    block notion so keys line up. Never raises (returns (None, None))."""
    try:
        with io.open(path, "r", encoding="utf-8-sig") as f:
            lines = f.read().split("\n")
    except Exception:                                            # noqa: BLE001
        return None, None
    block_id = None
    start = min(lineno - 1, len(lines) - 1)   # clamp: a finding lineno past EOF
    for i in range(start, -1, -1):            # (TOCTOU / line-ending edge) must
        m = TRANS_RE.match(lines[i])          # not raise -> honour 'never raises'
        if m:
            block_id = m.group(2)
            break
    exact = None
    if 1 <= lineno <= len(lines):
        raw = lines[lineno - 1]
        mq = NEWQ_RE.match(raw.rstrip("\n"))
        if mq:
            exact = mq.group(2)
        else:
            mt = TRIPLE_RE.match(raw)
            exact = mt.group(2) if mt else raw.strip()
    return block_id, exact


def parse_mech_findings(out):
    """Enumerate mech_scan per-finding lines -> [{lang,relfile,lineno,cat}].
    This is cross-check method M2 (independent of the summary total line)."""
    res = []
    cur_lang = cur_rel = None
    lang_re = re.compile(r'^==\s+(\S+?)\uff1a')
    rel_re = re.compile(r'^\s*\[(.+?)\]\s*$')
    hit_re = re.compile(r'^\s*L(\d+)\s+\[([A-G])-')
    for line in out.split("\n"):
        ml = lang_re.match(line)
        if ml:
            cur_lang = ml.group(1)
            continue
        mr = rel_re.match(line)
        if mr:
            cur_rel = mr.group(1)
            continue
        mh = hit_re.match(line)
        if mh and cur_lang and cur_rel:
            res.append({"lang": cur_lang, "relfile": cur_rel,
                        "lineno": int(mh.group(1)), "cat": mh.group(2)})
    return res


def load_adjudicated(ctx):
    """Load the narrow-key adjudicated registry. Precedence: --adjudicated file,
    else the sibling 'adjudicated' object inside block_exemptions.json
    (ctx.block_exempt). Missing / unreadable / absent key -> EMPTY registry
    (0 adjudicated) reported honestly, never a crash. Cross-project: the path is
    parameterized or auto-probed, no project path hardcoded."""
    path = getattr(ctx.args, "adjudicated", None) or ctx.block_exempt
    doc = None
    bad_why = None
    if path and os.path.isfile(path):
        # K4-R5：这类污染过去**静默降级**成 0 条采纳（CE-6 A5 实测 rc=1、零拒绝语）。
        # rc 一律不改，但必须留可见痕迹：人读一行 [REGISTRY] + 机读附加 token。
        if is_under(SKILLS, path):
            bad_why = u"登记表指进了全机共享技能树（%s）：那是别的项目的残留，不是本项目的金牌" % path
        else:
            try:
                with io.open(path, encoding="utf-8") as f:
                    doc = json.load(f)
            except Exception as exc:                             # noqa: BLE001
                bad_why = u"JSON 读不了：%s" % (exc,)
            if isinstance(doc, dict) and "adjudicated" in doc \
                    and not isinstance(doc.get("adjudicated"), dict):
                bad_why = u"表内 adjudicated 键不是对象（现在是 %s）" % (
                    type(doc.get("adjudicated")).__name__,)
    raw = doc.get("adjudicated") if isinstance(doc, dict) else None
    if not isinstance(raw, dict):
        raw = None
    if bad_why:
        aa_add_extra(AA_REGISTRY_BAD)
        print(u"[REGISTRY] 免死金牌登记表不可用（%s）：本轮按 **0 条采纳** 运行。以前这种污染是"
              u"静默降级的；现在 rc 照旧不改，但 stdout 末尾的 EXIT_REASON 会带 REGISTRY_BAD，"
              u"且这一行会点名它。" % bad_why)
    mech, font, halluc = {}, {}, {}
    if raw is not None:
        for e in (raw.get("mech_scan") or []):
            if isinstance(e, dict):
                mech[(e.get("lang"), os.path.basename(e.get("file", "") or ""),
                      e.get("block_id"), e.get("exact"))] = e
        for e in (raw.get("font_coverage") or []):
            if isinstance(e, dict):
                font[(e.get("lang"), os.path.basename(e.get("file", "") or ""),
                      e.get("codepoint"))] = e
        # halluc_latin: same loader, same registry file -- NO second loader and
        # NO second registry (task32 ruling). The narrow key's 'exact string'
        # role is played by the flagged latin token.
        for e in (raw.get("halluc_latin") or []):
            if isinstance(e, dict):
                halluc[(e.get("lang"), os.path.basename(e.get("file", "") or ""),
                        e.get("block_id"), e.get("token"))] = e
    ctx.adjudicated = {"mech": mech, "font": font, "halluc": halluc,
                       "mech_n": len(mech), "font_n": len(font),
                       "halluc_n": len(halluc),
                       "source": (os.path.basename(path) if (raw is not None and path) else "none"),
                       "path": path}
    return ctx.adjudicated


def crosscheck(ctx, metric, m1, m2):
    """Record a double-path cross-check. Any DIFF marks the metric untrustworthy;
    the owning step is forced to FAIL by its caller (never silently pick one)."""
    verdict = "MATCH" if m1 == m2 else "DIFF"
    ctx.crosscheck.append({"metric": metric, "m1": m1, "m2": m2, "verdict": verdict})
    return verdict


def build_digest(payload):
    """Timestamp-free digest of per-step status + key counts, for run-to-run diff.
    Excludes volatile fields (elapsed/bytes/time) so identical runs compare equal."""
    d = {}
    for rec in payload.get("steps", []):
        c = {}
        for k, v in (rec.get("counts") or {}).items():
            if isinstance(v, (int, str, bool, dict)):
                c[k] = v
        d[rec["step"]] = {"status": rec.get("status"), "counts": c}
    # canonicalise the tally to a fixed 5-key shape so a STORED payload (full
    # tally from render) and an IN-MEMORY digest (sparse tally_pre) compare equal
    # for identical runs -- otherwise 'NO CHANGE' would never fire.
    t = payload.get("tally") or {}
    d["_tally"] = {k: int(t.get(k, 0) or 0)
                   for k in ("PASS", "WARN", "ADJUDICATED", "FAIL", "SKIP")}
    return d


def diff_digest(cur, base):
    """Compare current vs baseline digest -> added/removed/changed step keys.
    base None => first run, reported honestly (nothing to compare)."""
    if base is None:
        return {"baseline": None, "no_change": False,
                "added": [], "removed": [], "changed": [],
                "note": "no baseline (first run)"}
    added = sorted(s for s in cur if s not in base)
    removed = sorted(s for s in base if s not in cur)
    changed = sorted(s for s in cur if s in base and cur[s] != base[s])
    return {"baseline": True, "added": added, "removed": removed,
            "changed": changed, "no_change": not (added or removed or changed)}


# Standard termdb positions. tier "renpy-translation" = the position the vn-termdb
# SKILL.md layout diagram teaches (库建在本地化施工区); tier "docs" = the position
# audit_all has always probed and the shipped projects actually use.
# R3: probe BOTH and record which tier hit, instead of failing on a misplaced probe.
TERMDB_POSITIONS = [("renpy-translation", os.path.join("AGENTS", "renpy-translation", "termdb.yaml")),
                    ("docs", os.path.join("AGENTS", "docs", "termdb.yaml"))]


def find_termdb_elsewhere(project):
    # Any termdb*.yaml under <project>/AGENTS outside the probed positions (used to
    # tell "never built" apart from "built in the wrong place"). Relative posix path.
    root = os.path.join(project, "AGENTS")
    if not os.path.isdir(root):
        return None
    hits = []
    for cur, dirs, files in os.walk(root):
        dirs.sort()
        for fn in sorted(files):
            if fn.startswith("termdb") and fn.endswith(".yaml") and "init" not in fn:
                hits.append(os.path.relpath(os.path.join(cur, fn), project).replace(os.sep, "/"))
    return hits[0] if hits else None


def resolve_termdb(project, explicit):
    # -> (path or None, level, note). level: cli / cli-missing / renpy-translation /
    # docs / directory-scan / misplaced / not-built. Never returns a non-termdb file.
    if explicit:
        p = probe_first([explicit])
        if p:
            return p, "cli", ""
        return None, "cli-missing", "explicit --termdb path not found: %s" % explicit
    for lvl, rel in TERMDB_POSITIONS:
        cand = os.path.join(project, rel)
        if os.path.isfile(cand):
            return cand, lvl, "termdb hit at the %s position: %s" % (lvl, rel.replace(os.sep, "/"))
    for d in (os.path.join(project, "AGENTS", "renpy-translation"),
              os.path.join(project, "AGENTS", "docs")):
        p = probe_first([d])
        if p:
            return p, "directory-scan", "termdb hit via directory scan: %s" % p
    other = find_termdb_elsewhere(project)
    if other:
        return None, "misplaced", other
    return None, "not-built", ""


def resolve_paths(ctx):
    a = ctx.args
    ctx.project = detect_project(a.project)
    if not ctx.project:
        return "project root not found (pass --project <root containing game/>)"
    ctx.game = os.path.abspath(a.game) if a.game else os.path.join(ctx.project, "game")
    if not os.path.isdir(ctx.game):
        return "game dir not found: %s" % ctx.game
    ctx.tl = os.path.abspath(a.tl) if a.tl else os.path.join(ctx.game, "tl")
    if not os.path.isdir(ctx.tl):
        return "tl dir not found: %s" % ctx.tl

    ctx.termdb, ctx.termdb_level, ctx.termdb_note = resolve_termdb(
        ctx.project, getattr(a, "termdb", None))
    if ctx.termdb_note:
        print("[termdb] %s" % ctx.termdb_note)
    _wl_cands = [a.whitelist,
                 os.path.join(ctx.project, "AGENTS", "scripts", "renpy-translation",
                              "tools", "out", "whitelist.json")]
    ctx.whitelist = probe_first(_wl_cands)
    # R4 (2026-10-05 C 项)：探针绝不回退到 vn-termdb/scripts/out/whitelist.json——那是他项目
    # 落在全机共享技能库里的残留，借它跑机械层等于拿别项目词形做豁免。缺档必须**点名**，
    # 不许再退成"没有豁免但也照样绿"的静默态。
    if not ctx.whitelist:
        print("[MISSING] whitelist.json 项目本地不存在（尝试过：%s）。本轮术语豁免与错字形"
              "比对不生效——先跑 gen_whitelist.py --db <库> --out-dir <项目>/AGENTS/scripts/"
              "renpy-translation/tools/out 现生成。" % " | ".join(x for x in _wl_cands if x))
    ctx.block_exempt = probe_first([
        a.block_exempt,
        os.path.join(ctx.project, "AGENTS", "docs", "block_exemptions.json"),
    ])
    # M10: protected-lines fact-source (consumed by mech_lang); M20: registry audited
    # by wiring_check. Both auto-probed under <project>/AGENTS/docs, no abs path.
    ctx.protected_lines = probe_first([
        getattr(a, "protected_lines", None),
        os.path.join(ctx.project, "AGENTS", "docs", "renpy_protected_lines.json"),
    ])
    ctx.punct_registry = probe_first([
        getattr(a, "punct_registry", None),
        os.path.join(ctx.project, "AGENTS", "docs", "punct_registry.json"),
    ])

    detected = sorted(d for d in os.listdir(ctx.tl)
                      if d != "None" and os.path.isdir(os.path.join(ctx.tl, d)))
    ctx.langs_all = detected
    skip_set = set(x.strip() for x in (a.skip_langs or "").split(",") if x.strip())
    if a.langs:
        want = set(x.strip() for x in a.langs.split(",") if x.strip())
        ctx.langs_sel = [d for d in detected if d in want]
    else:
        ctx.langs_sel = [d for d in detected if d not in skip_set]
    ctx.langs_skip = [d for d in detected if d not in ctx.langs_sel]
    if not ctx.langs_sel:
        return "no languages selected (detected: %s)" % (",".join(detected) or "none")
    return None


# --------------------------------------------------------------------------- #
# steps
# --------------------------------------------------------------------------- #
def step_preflight(ctx):
    """Enforce 'prove you can hit before claiming zero-hit' at the entry layer."""
    if not tool_path("mech_lang") or not tool_path("punct_guard"):
        return ctx.record("preflight", SKIP,
                          reason="selftest tool(s) missing; zero-hit NOT self-proven")
    lines = []
    rc_ml, out_ml = sh([PY, tool_path("mech_lang"), "--selftest"])
    lines.append("### mech_lang --selftest (rc=%s)\n%s" % (rc_ml, out_ml))
    rc_pg, out_pg = sh([PY, tool_path("punct_guard"), "--selftest"])
    lines.append("### punct_guard --selftest (rc=%s)\n%s" % (rc_pg, out_pg))
    detail = ctx.detail("detail_preflight.txt", "\n".join(lines))

    ml_ok = (rc_ml == 0 and "FAIL" not in out_ml)
    pg_ok = (rc_pg == 0 and "FAILURES DETECTED" not in out_pg)
    ctx.trust["mech"] = ml_ok
    ctx.trust["punct"] = pg_ok
    counts = {"mech_lang_selftest": "PASS" if ml_ok else "FAIL",
              "punct_guard_selftest": "PASS" if pg_ok else "FAIL"}
    status = PASS if (ml_ok and pg_ok) else FAIL
    reason = "" if status == PASS else "a gate cannot prove it can hit -> zero-hit untrustworthy"
    return ctx.record("preflight", status, counts, reason, detail)


_TL_FLAG_CACHE = {}


def tl_translation_evidence(tl_dir):
    u"""同轮译文证据（R9，CI-终版认证I H-I3）：game/tl 下几个 rpy、几行真译文。

    口径与 gen_whitelist.is_translation_line 一致（注释行／old 源文槽／translate 块头
    都不算），空 new（还没翻）也不构成证据。聚合链路自己数一份，判 WARN 就不依赖下游
    工具认不认 --tl 开关——镜像偏斜最多少一句标签，不会少一盏黄灯。
    """
    n_files = n_lines = 0
    if not tl_dir or not os.path.isdir(tl_dir):
        return 0, 0
    for root, _dirs, files in os.walk(tl_dir):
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
    return n_files, n_lines


def punct_guard_supports_tl(tool):
    u"""能不能把 --tl 透给 punct_guard，以它自己的 --help 为准（不猜版本、不写死路径）。

    镜像偏斜（拿到 R9 之前的 punct_guard）时硬塞未知开关会把一步绿撞成 rc=2 的红；
    探不到就退回旧命令，本步的 WARN 判定仍成立（上面已经自己数了译文证据）。
    """
    key = os.path.normcase(os.path.abspath(tool))
    if key not in _TL_FLAG_CACHE:
        try:
            _rc, _out = sh([PY, tool, "scan", "--help"])
        except Exception:
            _rc, _out = 2, ""
        _TL_FLAG_CACHE[key] = (_rc == 0 and "--tl" in _out)
    return _TL_FLAG_CACHE[key]


def step_termdb_check(ctx):
    g = tool_path("termdb_init")
    if not g:
        return ctx.record("termdb_check", SKIP, reason="termdb_init.py not found")
    if not ctx.termdb:
        # R3: only "neither standard position has the library" may FAIL here, and the
        # reason must name the actual cause: 没建 (not-built / cli-missing) vs
        # 放错位置 (misplaced) vs 内容有问题 (handled below, once a file WAS found).
        detail_dir = ctx.out_dir
        if ctx.termdb_level == "misplaced":
            reason = ("termdb WRONG PLACE: not at either standard position "
                      "(AGENTS/renpy-translation/termdb.yaml or AGENTS/docs/termdb.yaml), "
                      "nearest hit=%s; next: python <SK>/vn-localization-audit/scripts/"
                      "audit_all.py --project %s --termdb %s --out-dir %s"
                      % (ctx.termdb_note, ctx.project,
                         os.path.join(ctx.project, ctx.termdb_note.replace("/", os.sep)),
                         os.path.join(ctx.project, "AGENTS", "artifacts", "audit")))
        else:
            reason = ("termdb NO TERMDB: the library was never built (probed: %s); next: "
                      "python <SK>/vn-termdb/scripts/termdb_init.py init %s"
                      % (" | ".join(rel.replace(os.sep, "/") for _l, rel in TERMDB_POSITIONS),
                         os.path.join(ctx.project, "AGENTS", "renpy-translation", "termdb.yaml")))
        dpath = ctx.detail("detail_termdb_check.txt", reason)
        return ctx.record("termdb_check", FAIL,
                          {"db": "none", "cause": ctx.termdb_level, "probed": len(TERMDB_POSITIONS)},
                          reason, dpath)
    rc, out = sh([PY, g, "check", ctx.termdb])
    detail = ctx.detail("detail_termdb_check.txt", out)
    errs = len(re.findall(r"\[err\]", out))
    warns = len(re.findall(r"\[warn\]", out))
    entries = find_int(r"自检通过：(\d+)\s*条", out, 0)
    if rc != 0 or errs:
        m = re.search(r"自检失败：(\d+)\s*错误\s*/\s*(\d+)\s*警告", out)
        if m:
            errs, warns = int(m.group(1)), int(m.group(2))
        # 内容有问题（文件已在标准位命中，是库本身没过自检），不是"没探到"。
        rel = os.path.relpath(ctx.termdb, ctx.project).replace(os.sep, "/")
        return ctx.record("termdb_check", FAIL,
                          {"db": rel, "level": ctx.termdb_level, "entries": entries,
                           "errors": errs, "warnings": warns},
                          "termdb CONTENT PROBLEM: %s rejected by termdb_init check "
                          "(%d error(s) / %d warning(s)); this is the library itself, not a"
                          " missing path; next: python <SK>/vn-termdb/scripts/termdb_init.py "
                          "check %s" % (rel, errs, warns, ctx.termdb), detail)
    rel = os.path.relpath(ctx.termdb, ctx.project).replace(os.sep, "/")
    _tl_ev = tl_translation_evidence(ctx.tl)
    if entries == 0 and _tl_ev[0]:
        # R9（H-I3）：空骨架 + 同轮有译文 => 这一步其实什么都没验。记 WARN（不 FAIL、
        # 不阻断），SUMMARY 那行给原因与下一步动作。主判据是 entries==0，[EMPTY-DB]
        # 标签只作旁证：旧镜像不打标签，"0 条"这句话本身也够亮黄。
        return ctx.record("termdb_check", WARN,
                          {"db": rel, "level": ctx.termdb_level, "entries": 0,
                           "errors": 0, "warnings": warns,
                           "tl_files": _tl_ev[0], "tl_lines": _tl_ev[1]},
                          "termdb EMPTY-DB: 0 entries while game/tl has %d rpy file(s) / "
                          "%d translation line(s) -> the structure check passing is NOT a "
                          "termdb ruling, nothing was validated here (tool label=%s); "
                          "next: python <SK>/vn-termdb/scripts/termdb_init.py check %s, "
                          "then write the decided entries in, or confirm this project "
                          "really has no termdb"
                          % (_tl_ev[0], _tl_ev[1],
                             "EMPTY-DB" if re.search(r"\[EMPTY-DB\]", out) else "absent(legacy)",
                             ctx.termdb), detail)
    return ctx.record("termdb_check", PASS,
                      {"db": rel, "level": ctx.termdb_level, "entries": entries,
                       "errors": 0, "warnings": warns}, "", detail)


def step_lang_coverage(ctx):
    """C12（R2 实测）：game/tl 下出现桥表里没有的语向目录时，总链路以前毫无反应。

    判定本体一直活在 gen_whitelist 的 --scan 分支（rc=3 NOT COVERED），但 audit_all 调
    gen_whitelist 时不传 --scan，于是闸门是死代码，同一轮还能连打 mech_scan/mech_lang/
    font_coverage PASS。本步骤**恒定执行**：`--dry --scan` 全程零写盘，所以既不需要
    --allow-write，也不接受被写成 SKIP/WARN；判定不成立就 FAIL 并点名语向。
    """
    g = tool_path("gen_whitelist")
    if not g:
        return ctx.record("lang_coverage", FAIL, {"rc": None},
                          "gen_whitelist.py not found -> the NOT COVERED verdict has no "
                          "implementation reachable from here; a gate that cannot run is a "
                          "FAIL, never a silent SKIP",
                          ctx.detail("detail_lang_coverage.txt", "tool not found"))
    if not ctx.termdb:
        return ctx.record("lang_coverage", FAIL, {"db": "none"},
                          "no termdb fact source -> badforms/coverage cannot be decided; "
                          "next: python <SK>/vn-termdb/scripts/termdb_init.py init "
                          "<项目>/AGENTS/renpy-translation/termdb.yaml",
                          ctx.detail("detail_lang_coverage.txt",
                                     "no termdb (level=%s, %s)"
                                     % (ctx.termdb_level, ctx.termdb_note)))
    lm_probe = os.path.join(ctx.project, "AGENTS", "docs", "lang_map.json")
    lm = getattr(ctx.args, "lang_map", None) or probe_first([lm_probe])
    # K7（2026-10-07）：--lang-map 有五个消费者、过去**没有任何生产者**（文档只能写"人手写"）。
    # 现在：写盘档（--allow-write）由本步骤调 gen_whitelist --emit-lang-map 从技能侧派生一份
    # **逐字节只读拷贝**到项目侧落点；只读档一个字节都不写，但把那条生产者命令原样报出来。
    # 派生绝不覆盖：项目侧已有不同内容 -> 被调方以 [CONFLICT] rc=3 拒绝，本步骤跟着 FAIL 点名。
    lm_state = "cli" if getattr(ctx.args, "lang_map", None) else (
        "project" if lm else "skill default")
    emit_log = ""
    if not lm and ctx.args.allow_write:
        rc_e, out_e = sh([PY, g, "--emit-lang-map", lm_probe])
        emit_log = "### gen_whitelist --emit-lang-map %s (rc=%s)\n%s" % (lm_probe, rc_e, out_e)
        if rc_e == 0 and os.path.isfile(lm_probe):
            lm, lm_state = lm_probe, "derived-from-skill"
        else:
            lm_state = "derive-REFUSED(rc=%s)" % rc_e
    cmd = [PY, g, "--db", ctx.termdb, "--dry", "--scan", ctx.tl]
    if lm:
        cmd += ["--lang-map", lm]
    rc, out = sh(cmd)
    detail = ctx.detail("detail_lang_coverage.txt",
                        (emit_log + "\n" if emit_log else "") + out)
    names = []
    if u"NOT COVERED" in out:
        # 行尾 \r 必须一起吃掉：Windows 子进程 stdout 是 \r\n，否则名单恒为空，
        # 闸门就退化成"rc=3 但不点名语向"（任务书要求点名）。
        names = re.findall(r"^[ \t]+-[ \t]+(\S+)[ \t\r]*$",
                           out.split(u"NOT COVERED", 1)[1], re.M)
    n_er, toks = parse_exit_reason(out)
    er_str = "+".join(toks) if toks else "(absent)"
    # fail-closed：一条唯一、全部 token 已登记、且全在 PASS 允许集内，才允许判绿。
    label_ok = (n_er == 1 and toks
                and all(t in GW_KNOWN_REASONS for t in toks)
                and all(t in GW_PASS_REASONS for t in toks))
    counts = {"rc": rc, "uncovered": len(names), "exit_reason": er_str,
              "tl": os.path.relpath(ctx.tl, ctx.project).replace(os.sep, "/"),
              "lang_map": (os.path.relpath(lm, ctx.project).replace(os.sep, "/")
                           if lm else "skill default"),
              "lang_map_state": lm_state}
    if rc == 3 and names:
        return ctx.record("lang_coverage", FAIL, counts,
                          u"NOT COVERED tl dir(s): %s —— 桥表里没有这个语言码，gen_whitelist 对整个"
                          u"目录直接跳过，它报的\"零命中\"不可信（R2 C12：这条判定以前在总链路上是死"
                          u"代码）。next（新人一律走项目侧，不靠改技能源码）：项目侧还没有桥表时，先跑**生产者**"
                          u" python <SK>/vn-termdb/scripts/gen_whitelist.py --emit-lang-map "
                          u"<项目>\\AGENTS\\docs\\lang_map.json（K7：技能侧逐字节派生；"
                          u"本入口加 --allow-write 会自动跑这一步），再把 %s 写进该桥表 "
                          u"<项目>\\AGENTS\\docs\\lang_map.json（形状 {\"langs\": {\"<短码>\": \"<tl 目录名>\"}}）"
                          u"并用 --lang-map 注入（本轮用的是 %s / 状态 %s），同时把该语向补进 termdb forms；"
                          u"仅技能维护者、且确属新增出厂语言时，才动 <SK>/vn-termdb/scripts/lang_map.json。"
                          % (",".join(names), ",".join(names), lm or "技能默认桥表",
                             lm_state),
                          detail, langs_note="uncovered=%s" % ",".join(names))
    if rc == 3:
        return ctx.record("lang_coverage", FAIL, counts,
                          u"gen_whitelist 以前提不成立口径拒绝（rc=3，EXIT_REASON=%s）：覆盖判定根本没"
                          u"跑成，不许当成通过。详见 detail_lang_coverage.txt" % er_str, detail)
    if rc in (None, 4):
        return ctx.record("lang_coverage", FAIL, counts,
                          u"gen_whitelist 崩溃或无法执行（rc=%s）：覆盖判定未得出 -> 本轮不绿；"
                          u"崩后半成功由 PARTIAL.json 标记负责（C1/C2）" % rc, detail)
    if rc not in (0, 1):
        return ctx.record("lang_coverage", FAIL, counts,
                          "gen_whitelist exited %s (unexpected code for the coverage verdict)"
                          % rc, detail)
    hits = find_int(u"命中 (\\d+) 处", out, 0)
    # K4 补掉的既有假绿：术语库顶层非列表 / 库文件不在 / 桥表指不到 / --scan 目录不在，
    # 这四类在 gen_whitelist 里过去是 sys.exit(中文串) -> rc=1，而下面这条老断言
    # rc in (0,1) 不成立才 FAIL —— 于是"库都没读到"的一轮被判成 PASS。标签闸把它们钉回 FAIL。
    if not label_ok:
        return ctx.record("lang_coverage", FAIL, counts,
                          u"K4 机读分流标签不成立（EXIT_REASON 行数=%d，token=%s；已知 token 集见 "
                          u"GW_KNOWN_REASONS）：gen_whitelist 的结论没到「通过覆盖判定」这一步，"
                          u"rc=%s 不足以判绿——分流看标签，不看 rc。详见 detail_lang_coverage.txt"
                          % (n_er, er_str, rc), detail)
    return ctx.record("lang_coverage", PASS, counts,
                      u"tl 语言目录全部在桥表内（rc=%s，EXIT_REASON=%s）；错字命中 %d 处由 "
                      u"mech_lang 负责判红，本步骤只判覆盖，不重复计分%s"
                      % (rc, er_str, hits,
                         u"；桥表本轮由技能侧派生：" if lm_state == "derived-from-skill" else u""),
                      detail, langs_note="bridged via %s (%s)" % (counts["lang_map"], lm_state))


def step_gen_whitelist(ctx):
    g = tool_path("gen_whitelist")
    if not g:
        return ctx.record("gen_whitelist", SKIP, reason="gen_whitelist.py not found")
    if not ctx.args.allow_write:
        wl = ctx.whitelist or "[MISSING] 项目本地无 whitelist.json（跑 gen_whitelist --out-dir 现生成）"
        return ctx.record(
            "gen_whitelist", SKIP,
            reason="WRITE action gated OFF (regenerates whitelist.json/badforms.json); "
                   "pass --allow-write to enable. mech_lang consumes the existing "
                   "whitelist read-only: %s" % wl)
    if not ctx.termdb:
        return ctx.record("gen_whitelist", SKIP,
                          reason="--allow-write set but termdb.yaml not found")
    wl_dir = os.path.join(ctx.project, "AGENTS", "scripts", "renpy-translation",
                          "tools", "out")
    rc, out = sh([PY, g, "--db", ctx.termdb, "--out-dir", wl_dir])
    detail = ctx.detail("detail_gen_whitelist.txt", out)
    entries = find_int(r"术语库条目数：(\d+)", out, 0)
    status = PASS if rc == 0 else FAIL
    if status == PASS and not ctx.whitelist:
        # 生成成功的当轮就让下游吃到：写盘版正落在探针第二个候选位，重探一次即可。
        fresh = probe_first([os.path.join(wl_dir, "whitelist.json")])
        if fresh:
            ctx.whitelist = fresh
            detail = ctx.detail("detail_gen_whitelist.txt",
                                out + "\n[audit_all] whitelist.json generated project-local: %s" % fresh)
    return ctx.record("gen_whitelist", status,
                      {"entries": entries, "rc": rc},
                      "" if rc == 0 else "gen_whitelist exited %s" % rc, detail)


def step_mech_scan(ctx):
    g = tool_path("mech_scan")
    if not g:
        return ctx.record("mech_scan", SKIP, reason="mech_scan.py not found")
    cmd = [PY, g, ctx.tl, "--langs", ",".join(ctx.langs_sel)]
    for s in (ctx.args.exempt_string or []):
        cmd += ["--exempt-string", s]
    if ctx.args.exempt_cjk:
        cmd += ["--exempt-cjk", ctx.args.exempt_cjk]
    rc, out = sh(cmd)
    detail = ctx.detail("detail_mech_scan.txt", out)
    files = find_int(r"扫描文件数：(\d+)", out, 0)
    m = re.search(r"未翻译\s*(\d+)、中文残留\s*(\d+)、括号配对\s*(\d+)、解析异常\s*(\d+)、读取失败\s*(\d+)、重复old\s*(\d+)、插值保真\s*(\d+)", out)
    A = B = C = D = E = F = G = 0
    if m:
        A, B, C, D, E, F, G = (int(m.group(i)) for i in range(1, 8))
    # --- double-path cross-check M1 vs M2 on the raw finding total ---
    total_m1 = A + B + C + D + E + F + G   # M1: summary '总计' line (A-G)
    findings = parse_mech_findings(out)   # M2: enumerate per-finding lines
    total_m2 = len(findings)
    v_total = crosscheck(ctx, "mech_scan.findings_total", total_m1, total_m2)

    # --- adjudicated-registry overlay (entry layer only; raw counts stay honest) ---
    fkeys = []
    for fd in findings:
        fpath = os.path.join(ctx.tl, fd["relfile"].replace("/", os.sep))
        bid, exact = resolve_block(fpath, fd["lineno"])
        fkeys.append((fd, (fd["lang"], os.path.basename(fd["relfile"]), bid, exact)))
    adj_m1 = 0                            # M1: finding-centric (finding -> registry)
    for fd, key in fkeys:
        if key in ctx.adjudicated["mech"]:
            adj_m1 += 1
            ctx.adj_hits.append(ctx.adjudicated["mech"][key])
    adj_m2 = sum(1 for rk in ctx.adjudicated["mech"]   # M2: registry-centric recount
                 for fd, key in fkeys if key == rk)
    v_adj = crosscheck(ctx, "mech_scan.adjudicated", adj_m1, adj_m2)
    new = total_m2 - adj_m1
    ctx.new_findings += new

    counts = {"files": files, "A_untranslated": A, "B_cjk_residue": B,
              "C_bracket": C, "D_parse": D, "E_readfail": E,
              "F_dup_old": F, "G_interp": G,
              "adjudicated": adj_m1, "new": new,
              "crosscheck": "%s/%s" % (v_total, v_adj)}
    trust_note = "" if ctx.trust.get("mech") else " [! mech selftest FAILED: zero-hit untrustworthy]"
    scope = "langs=%d" % len(ctx.langs_sel)

    if v_total == "DIFF" or v_adj == "DIFF":
        return ctx.record("mech_scan", FAIL, counts,
                          "cross-check DIFF -> count UNTRUSTWORTHY (total m1=%d/m2=%d, "
                          "adjudicated m1=%d/m2=%d)" % (total_m1, total_m2, adj_m1, adj_m2)
                          + trust_note, detail, langs_note=scope)
    if total_m2 == 0 and ctx.trust.get("mech") is False:
        return ctx.record("mech_scan", FAIL, counts,
                          "zero findings but selftest not proven" + trust_note, detail, langs_note=scope)
    if new > 0:
        return ctx.record("mech_scan", FAIL, counts,
                          "%d NEW mechanical finding(s) for review (+%d adjudicated)"
                          % (new, adj_m1) + trust_note, detail, langs_note=scope)
    if adj_m1 > 0:
        return ctx.record("mech_scan", ADJUDICATED, counts,
                          "all %d finding(s) match the adjudicated registry (0 new)"
                          % adj_m1 + trust_note, detail, langs_note=scope)
    return ctx.record("mech_scan", PASS, counts, trust_note, detail, langs_note=scope)


def step_mech_lang(ctx):
    g = tool_path("mech_lang")
    if not g:
        return ctx.record("mech_lang", SKIP, reason="mech_lang.py not found")
    json_path = os.path.join(ctx.out_dir, "detail_mech_lang.json")
    cmd = [PY, g, "--tl", ctx.tl, "--lang", ",".join(ctx.langs_sel),
           "--checks", "slots,terms,fingerprint,structure", "--json", json_path]
    if ctx.whitelist:
        cmd += ["--terms-from-whitelist", ctx.whitelist]
    # M10: wire the protected-lines fact-source into its real consumer.
    if ctx.protected_lines:
        cmd += ["--protected-lines", ctx.protected_lines]
    if ctx.args.fingerprints:
        cmd += ["--fingerprints", ctx.args.fingerprints]
    if ctx.args.codepoints:
        cmd += ["--codepoints", ctx.args.codepoints]
    for s in (ctx.args.exempt_string or []):
        cmd += ["--exempt-string", s]
    rc, out = sh(cmd)
    detail = ctx.detail("detail_mech_lang.txt", out)

    langs = files = lines = struct = cjk = 0
    skips = protected_skips = noise_comment = 0   # M11 / M10 / M26
    if os.path.isfile(json_path):
        try:
            with io.open(json_path, encoding="utf-8") as f:
                data = json.load(f)
            langs = len(data)
            for lg, r in data.items():
                files += int(r.get("files", 0))
                lines += int(r.get("lines", 0))
                struct += sum(int(v) for v in (r.get("struct") or {}).values())
                skips += sum(int(v) for v in (r.get("skips") or {}).values())
                protected_skips += sum(int(v) for v in (r.get("protected_skips") or {}).values())
                noise_comment += int((r.get("noise") or {}).get("comment_cjk", 0))
                for slot, cnts in (r.get("slots") or {}).items():
                    cjk += int(cnts.get("\u6c49\u5b57", 0))
        except Exception as exc:                                # noqa: BLE001
            struct = -1
            detail = ctx.detail("detail_mech_lang.txt",
                                out + "\n[audit_all] JSON parse error: %s" % exc)
    counts = {"langs": langs, "files": files, "lines": lines,
              "struct_anomalies": struct, "slot_cjk": cjk,
              "skips": skips, "protected_skips": protected_skips,
              "noise_comment_cjk": noise_comment,
              "whitelist": "yes" if ctx.whitelist else "no[MISSING]"}
    trust_note = "" if ctx.trust.get("mech") else " [! mech selftest FAILED: zero-hit untrustworthy]"
    if rc != 0:
        return ctx.record("mech_lang", FAIL, counts, "mech_lang exited %s" % rc + trust_note, detail)
    if struct > 0:
        return ctx.record("mech_lang", FAIL, counts,
                          "%d structural anomaly(ies) for review" % struct + trust_note, detail,
                          langs_note="langs=%d" % langs)
    if struct == 0 and ctx.trust.get("mech") is False:
        return ctx.record("mech_lang", FAIL, counts,
                          "zero anomalies but selftest not proven" + trust_note, detail)
    return ctx.record("mech_lang", PASS, counts, trust_note, detail,
                      langs_note="langs=%d" % langs)


SLOT_PATHS = (("ellipsis",), ("quotes", "outer"), ("quotes", "inner"), ("dashes",),
              ("spacing", "before_high_punct"), ("spacing", "nbsp_policy"))


def registry_readiness(path, tl_dir):
    r"""登记表本体 -> (语向数, 未拍板槽数, 前 6 个 "语.槽" 点名)。

    语向取**并集**：登记表里有的键 ∪ game/tl 下真实目录名——只查前者会漏掉"整键缺席"
    （缺席＝该语一个槽都没拍板，正是最该报的情形）。空串按数据事故单独点名，绝不当"已拍板"。
    """
    doc = {}
    if path and os.path.isfile(path):
        try:
            doc = json.loads(io.open(path, encoding="utf-8-sig").read())
        except Exception:
            return 0, -1, ["registry 解析失败（数据事故）"]
    langs = set(k for k in doc if not k.startswith("_"))
    if tl_dir and os.path.isdir(tl_dir):
        for d in os.listdir(tl_dir):
            if os.path.isdir(os.path.join(tl_dir, d)):
                langs.add(d)
    undecided, empty = [], []
    for lg in sorted(langs):
        body = doc.get(lg) or {}
        for sp in SLOT_PATHS:
            cur = body
            for key in sp:
                cur = cur.get(key) if isinstance(cur, dict) else None
                if cur is None:
                    break
            if cur is None:
                undecided.append("%s.%s" % (lg, ".".join(sp)))
            elif isinstance(cur, str) and cur == "":
                empty.append("%s.%s(空串=数据事故)" % (lg, ".".join(sp)))
    return len(langs), len(undecided) + len(empty), (undecided + empty)[:6]


def pg_readiness(out):
    r"""punct_guard 输出 -> (未锁定语向数, 缺槽名列表)。

    只认它自己打出来的两行硬事实：`[NOT LOCKED] N 个语向的制式键位/码点类未拍板 … 缺槽=<类>`。
    解析不到就返回 (0, [])——那是"对方没打这句"，不等于"已锁定"，所以调用方在 --require-locked
    档遇到 registry 在场却零 NOT LOCKED 行时仍要能判（本轮只在有行时计入 FAIL，避免把工具版本差异变成红）。
    """
    langs = 0
    slots = []
    for ln in (out or "").splitlines():
        if "[NOT LOCKED]" not in ln:
            continue
        langs += 1
        for m in re.finditer(r"\u7f3a\u69fd=([^\s,\uff0c)\uff09\uff1a:]+)", ln):
            slots.append(m.group(1))
    return langs, sorted(set(slots))


def step_punct_guard(ctx):
    g = tool_path("punct_guard")
    if not g:
        return ctx.record("punct_guard", SKIP, reason="punct_guard.py not found")
    if not ctx.termdb:
        return ctx.record("punct_guard", FAIL, {"db": "none", "cause": ctx.termdb_level},
                          "termdb %s -> punct_guard has no fact source; %s"
                          % (ctx.termdb_level, ctx.termdb_note or "build it first")
                          + "; next: python <SK>/vn-termdb/scripts/termdb_init.py init "
                            "<项目>/AGENTS/renpy-translation/termdb.yaml",
                          ctx.detail("detail_punct_guard.txt",
                                     "no termdb fact source (level=%s, %s)"
                                     % (ctx.termdb_level, ctx.termdb_note)))
    cmd = [PY, g, "scan", "--db", ctx.termdb, "--layer", "termdb"]
    _pg_tl_ev = tl_translation_evidence(ctx.tl)
    if ctx.tl and os.path.isdir(ctx.tl) and punct_guard_supports_tl(g):
        # R9：把同轮译文证据透给对方，让报告里自己打 [WARN][EMPTY-DB]。
        cmd += ["--tl", ctx.tl]
    if ctx.punct_registry:
        # C3（R2）：项目拍板表是 punct_guard 新开的注入口；不接进来，链路仍旧只能报
        # "语向没登记"却拿着自己给不了的解法。探针找不到就留 None（行为同旧，不放宽）。
        cmd += ["--registry", ctx.punct_registry]
    rc, out = sh(cmd)
    detail = ctx.detail("detail_punct_guard.txt", out)
    issues = find_int(r"issues_total:\s*(\d+)", out, -1)
    forms = find_int(r"forms_checked:\s*(\d+)", out, 0)
    scanned = find_int(r"entries_scanned:\s*(\d+)", out, 0)
    skip_susp = find_int(r"entries_skipped_suspended:\s*(\d+)", out, 0)
    counts = {"db": os.path.relpath(ctx.termdb, ctx.project).replace(os.sep, "/"),
              "entries_scanned": scanned, "forms_checked": forms,
              "issues_total": issues, "skipped_suspended": skip_susp,
              "registry": (ctx.punct_registry or "none probed (project rulings absent)")}
    trust_note = "" if ctx.trust.get("punct") else " [! punct selftest FAILED: zero-hit untrustworthy]"
    # 2026-10-09（FA-3／GA-3／GD-1 三轮认证）：就绪度**前置**到所有 return 之前——
    # 空术语库那档会在下面提前 return WARN，原先就绪度写在它后面，等于 --require-locked 静默失效。
    nl_n, nl_slots = pg_readiness(out)
    rp = None
    for _c in (getattr(ctx.args, "punct_registry", None),
               os.path.join(ctx.project, "AGENTS", "docs", "punct_registry.json")):
        if _c and os.path.isfile(_c):
            rp = _c
            break
    reg_langs, reg_und, reg_names = registry_readiness(rp, ctx.tl)
    counts = dict(counts,
                      registry=(os.path.relpath(rp, ctx.project).replace(os.sep, "/") if rp else "absent"),
                      registry_langs=reg_langs, registry_undecided=max(reg_und, 0),
                      not_locked_langs=nl_n, undecided_slots=len(nl_slots),
                      require_locked=bool(getattr(ctx.args, "require_locked", False)))
    rl_hit = bool(getattr(ctx.args, "require_locked", False)) and reg_und != 0
    # rl_hit 只看登记表本体（reg_und 为 -1 表示表在但读不了，同样算命中）；punct_guard 自报的
    # nl_n/nl_slots 只作附注与出数，不参与判定——否则六槽全拍板的表会被工具的类覆盖差异带进红。
    if rc == 4:
        # rc=4 是 punct_guard 的 PARTIAL 判定（有语言的词形从没被校验），不是
        # "施工中途观测到了吗？重跑确认" 的 flaky 语义。
        # C3（R2）：这里以前硬编码 "--langs all"，而真缺口是内置 CANONICAL 缺语向，
        # 原样复跑仍旧 rc=4（自引用循环）。现在透传 punct_guard 自己算出来的 [FILL]/[BRIDGE]/
        # [SAME-COMMAND] 行——链路只留一条真能走通的路，且门给不出步骤时这句话自己会喊。
        return ctx.record("punct_guard", FAIL, counts,
                          "punct_guard PARTIAL (rc=4): some language's word forms were never "
                          "validated on db=%s; actionable next step: %s"
                          % (counts["db"], actionable_steps(out)) + trust_note, detail)
    if rc == 3:
        return ctx.record("punct_guard", FAIL, counts,
                          "punct_guard refused the run (rc=3): the injected --registry / "
                          "--lang-map file is missing or its data cannot be trusted "
                          "(empty value / undecided status / unknown class). See "
                          "detail_punct_guard.txt for the [MISSING]/[REGISTRY] line"
                          + trust_note, detail)
    if rc != 0:
        return ctx.record("punct_guard", FAIL, counts,
                          "punct_guard exited %s (mid-construction observation? re-run to confirm)" % rc
                          + trust_note, detail)
    if issues < 0:
        return ctx.record("punct_guard", FAIL, counts,
                          "could not parse issues_total from output" + trust_note, detail)
    if issues == 0 and ctx.trust.get("punct") is False:
        return ctx.record("punct_guard", FAIL, counts,
                          "zero issues but selftest not proven" + trust_note, detail)
    if rl_hit:
        return ctx.record("punct_guard", FAIL, counts,
                          u"登记表 %s：%d 个语向、%d 枚制式槽未拍板（缺 %s）；punct_guard 自报未锁定 %d 处 %s（仅附注，不参与判定）"
                          u"：--require-locked 已开启，未定形一律不许动笔、也不得读成已校验通过。next: python <SK>/"
                          u"renpy-vn-translation/scripts/punct_registry_init.py decide <语>.<槽>=<形> --basis '逐字出处'"
                          % (counts["registry"], reg_langs, max(reg_und, 0),
                             ",".join(reg_names) or "-", nl_n, ",".join(nl_slots) or "-")
                          + trust_note, detail)

    if rc == 0 and issues == 0 and forms == 0 and _pg_tl_ev[0]:
        # R9（H-I3）第 7 步的静默面：0 个词形进入比对却给 PASS。升 WARN（不 FAIL、不
        # 阻断），只认"forms==0 + 同轮有译文"这个硬事实，所以对方认不认 --tl 都亮黄。
        return ctx.record("punct_guard", WARN,
                          dict(counts, tl_files=_pg_tl_ev[0], tl_lines=_pg_tl_ev[1]),
                          "punct_guard EMPTY-DB: 0 word form(s) compared while game/tl has "
                          "%d rpy file(s) / %d translation line(s) -> issues_total=0 is an "
                          "empty-set truth, not a validation; next: write the decided "
                          "entries via termdb_init.py, or confirm this project has no "
                          "termdb" % (_pg_tl_ev[0], _pg_tl_ev[1]) + trust_note, detail)
    status = PASS if issues == 0 else FAIL
    reason = "" if issues == 0 else "%d volatile-codepoint issue(s)" % issues
    return ctx.record("punct_guard", status, counts, reason + trust_note, detail)


def step_font_coverage(ctx):
    g = tool_path("font_coverage")
    if not g:
        return ctx.record("font_coverage", SKIP, reason="font_coverage.py not found")
    if not os.path.isdir(os.path.join(ctx.game, "tl")):
        return ctx.record("font_coverage", SKIP, reason="game/tl not found")
    per_lang = {}
    all_out = []
    total_missing_m1 = 0     # M1: sum of text '缺字形 N 种'
    total_missing_m2 = 0     # M2: count of --json missing entries
    blocked = []
    err_langs = []
    font_findings = []       # (lang, codepoint, file-basename) per missing occurrence
    scope = "langs=%d skip=%d" % (len(ctx.langs_sel), len(ctx.langs_skip))
    for lg in ctx.langs_sel:
        jpath = os.path.join(ctx.out_dir, "detail_font_%s.json" % lg)
        rc, out = sh([PY, g, ctx.game, "--lang", lg, "--json", jpath])
        all_out.append("==== font_coverage %s (rc=%s) ====\n%s" % (lg, rc, out))
        if rc == 2 or "\u4e0d\u662f\u6709\u6548\u7684 game \u76ee\u5f55" in out:
            per_lang[lg] = "ERR"
            err_langs.append(lg)     # genuine tool/config error, NOT a glyph warning
            continue
        concl = "OTHER"
        m = re.search(r"结论：(PASS|WARN|BLOCKED)", out)
        if m:
            concl = m.group(1)
        miss_m1 = find_int(r">>>\s*缺字形\s*(\d+)\s*种", out, find_int(r"缺字形\s*(\d+)\s*种", out, 0))
        miss_m2 = 0
        if os.path.isfile(jpath):
            try:
                with io.open(jpath, encoding="utf-8") as f:
                    arr = json.load(f)
                for entry in arr:
                    for mi in entry.get("missing", []):
                        cp = mi.get("codepoint")
                        miss_m2 += 1
                        for w in (mi.get("where") or []):
                            frel = w.rsplit(":", 1)[0] if ":" in w else w
                            font_findings.append((lg, cp, os.path.basename(frel.replace("\\", "/"))))
            except Exception:                                        # noqa: BLE001
                miss_m2 = -1
        per_lang[lg] = "%s(miss=%d)" % (concl, miss_m1)
        if concl == "BLOCKED":
            blocked.append(lg)
        total_missing_m1 += miss_m1
        total_missing_m2 += (miss_m2 if miss_m2 > 0 else 0)
    detail = ctx.detail("detail_font_coverage.txt", "\n".join(all_out))
    v_miss = crosscheck(ctx, "font_coverage.missing", total_missing_m1, total_missing_m2)

    # --- adjudicated overlay on (lang, file-basename, codepoint); distinct keys only ---
    seen = set()
    adj_m1 = 0
    for (lg, cp, bn) in font_findings:
        k = (lg, bn, cp)
        if k in seen:
            continue
        seen.add(k)
        if k in ctx.adjudicated["font"]:
            adj_m1 += 1
            ctx.adj_hits.append(ctx.adjudicated["font"][k])
    adj_m2 = sum(1 for rk in ctx.adjudicated["font"] if rk in seen)   # registry-centric
    v_adj = crosscheck(ctx, "font_coverage.adjudicated", adj_m1, adj_m2)
    new = len(seen) - adj_m1
    ctx.new_findings += new

    counts = {"langs": len(ctx.langs_sel), "total_missing_glyphs": total_missing_m1,
              "blocked_langs": len(blocked), "adjudicated": adj_m1, "new": new,
              "crosscheck": "%s/%s" % (v_miss, v_adj), "per_lang": per_lang}

    if err_langs:
        return ctx.record("font_coverage", FAIL, counts,
                          "font_coverage tool/config error on: %s" % ",".join(err_langs),
                          detail, langs_note=scope)
    if v_miss == "DIFF" or v_adj == "DIFF":
        return ctx.record("font_coverage", FAIL, counts,
                          "cross-check DIFF -> count UNTRUSTWORTHY (missing m1=%d/m2=%d, "
                          "adjudicated m1=%d/m2=%d)" % (total_missing_m1, total_missing_m2,
                                                        adj_m1, adj_m2), detail, langs_note=scope)
    # WARNING level per 2026-09-03 ruling: font coverage is an advisory, not a
    # hard gate. Numbers/details/counts all preserved; does NOT drive exit 1.
    if total_missing_m1 > 0:
        reason = ("WARNING-level (2026-09-03 ruling: coverage is a warning, not a gate): "
                  "missing=%d (adjudicated=%d new=%d) blocked=%s"
                  % (total_missing_m1, adj_m1, new, ",".join(blocked) or "none"))
        return ctx.record("font_coverage", WARN, counts, reason, detail, langs_note=scope)
    return ctx.record("font_coverage", PASS, counts, "", detail, langs_note=scope)


def step_content_match(ctx):
    g = tool_path("content_match")
    if not g:
        return ctx.record("content_match", SKIP, reason="content_match.py not found")
    scripts_dir = ctx.args.scripts_dir or "scripts"
    if not os.path.isdir(os.path.join(ctx.game, scripts_dir)):
        return ctx.record("content_match", SKIP,
                          reason="source chapter dir game/%s not found (pass --scripts-dir)" % scripts_dir)
    per_lang = {}
    all_out = []
    tot = {"missing": 0, "ghost": 0, "empty": 0, "overwrite": 0, "contam": 0}
    skipped_noscripts = []
    cm_skip_events = 0     # M27: SKIP events reported BY content_match's auto-probe
    agg_status = PASS
    for lg in ctx.langs_sel:
        lang_root = os.path.join(ctx.tl, lg)
        if not os.path.isdir(lang_root):
            # language dir entirely absent -> SKIP with reason (never silent)
            skipped_noscripts.append(lg)
            per_lang[lg] = "SKIP(no tl/%s/)" % lg
            all_out.append("==== content_match %s : SKIP (no tl/%s/ dir) ====" % (lg, lg))
            continue
        # M27: content_match now auto-probes the chapter-file shape (nested/flat/
        # walk) and reports SKIP+reason itself, so we NO LONGER pre-skip on a
        # missing scripts/ subdir -- that pre-skip was the silent-miss defect
        # (a flat-layout language was skipped whole before the tool ever ran).
        cmd = [PY, g, lg, ctx.game, "--scripts-dir", scripts_dir]
        if ctx.block_exempt:
            cmd += ["--exempt", ctx.block_exempt]
        rc, out = sh(cmd)
        all_out.append("==== content_match %s (rc=%s) ====\n%s" % (lg, rc, out))
        if rc == 2:
            per_lang[lg] = "ERR(rc=2)"
            agg_status = FAIL
            continue
        cm_skip_events += find_int(r"skip_events=(\d+)", out, 0)
        miss = sum(find_all_int(r"\[漏译\]\s+(\d+)", out))
        ghost = sum(find_all_int(r"\[幽灵块\]\s+(\d+)", out))
        empty = sum(find_all_int(r"\[空块\]\s+(\d+)", out))
        over = sum(find_all_int(r"\[增写\]\s+(\d+)", out))
        contam = sum(find_all_int(r"\[疑似注释行污染\]\s+(\d+)", out))
        tot["missing"] += miss
        tot["ghost"] += ghost
        tot["empty"] += empty
        tot["overwrite"] += over
        tot["contam"] += contam
        per_lang[lg] = "miss=%d ghost=%d empty=%d over=%d contam=%d" % (miss, ghost, empty, over, contam)
        if miss or ghost or empty or over or contam:
            agg_status = FAIL
    detail = ctx.detail("detail_content_match.txt", "\n".join(all_out))
    # --- double-path cross-check on the block-reconciliation total ---
    m1_total = (tot["missing"] + tot["ghost"] + tot["empty"] + tot["overwrite"]
               + tot["contam"])  # per-lang accum
    joined = "\n".join(all_out)
    m2_total = (sum(find_all_int(r"\[漏译\]\s+(\d+)", joined))          # single-pass recount
                + sum(find_all_int(r"\[幽灵块\]\s+(\d+)", joined))
                + sum(find_all_int(r"\[空块\]\s+(\d+)", joined))
                + sum(find_all_int(r"\[增写\]\s+(\d+)", joined))
                + sum(find_all_int(r"\[疑似注释行污染\]\s+(\d+)", joined)))
    v_cm = crosscheck(ctx, "content_match.blocks", m1_total, m2_total)
    counts = dict(tot)
    counts["langs"] = len(ctx.langs_sel)
    counts["crosscheck"] = v_cm
    counts["skipped_no_lang_dir"] = skipped_noscripts
    counts["cm_skip_events"] = cm_skip_events
    if skipped_noscripts:
        ctx.skip_count += len(skipped_noscripts)
    ctx.skip_count += cm_skip_events     # M27: content_match's own SKIP events, counted
    note = "langs=%d" % len(ctx.langs_sel)
    if skipped_noscripts:
        note += " skip_nolangdir=%d(%s)" % (len(skipped_noscripts), ",".join(skipped_noscripts))
    if cm_skip_events:
        note += " cm_skip_events=%d(M27 auto-probe)" % cm_skip_events
    if v_cm == "DIFF":
        return ctx.record("content_match", FAIL, counts,
                          "cross-check DIFF -> block reconciliation UNTRUSTWORTHY (m1=%d/m2=%d)"
                          % (m1_total, m2_total), detail, langs_note=note)
    reason = ""
    if agg_status == FAIL:
        reason = "missing=%d ghost=%d empty=%d overwrite=%d contam=%d" % (
            tot["missing"], tot["ghost"], tot["empty"], tot["overwrite"], tot["contam"])
    return ctx.record("content_match", agg_status, counts, reason, detail, langs_note=note)


def step_halluc_latin(ctx):
    """M23 advisory gate: hallucinated-latin tokens, STRICTLY th_TH/ko_KR.
    Prove-it-can-hit first (its own --selftest), then scan; double-path the
    candidate count (text TOTAL vs --json). The GATE still scans and reports
    EVERY raw candidate into detail/JSON (detection never narrowed, judgement
    unchanged, samples preserved line by line); the adjudicated-registry overlay
    lives ONLY here at the entry layer: a candidate whose narrow key (lang,
    file-basename, block_id, token) matches a previously-ruled registry item is
    re-labelled ADJUDICATED (counted, no per-round WARN noise, does not drive
    exit). Unregistered candidates are NEVER auto-exempted -- they stay WARN
    (need human confirmation). Never auto-FAIL."""
    g = tool_path("halluc_latin")
    if not g:
        return ctx.record("halluc_latin", SKIP, reason="halluc_latin.py not found")
    target = [lg for lg in ctx.langs_sel if lg in ("th_TH", "ko_KR")]
    if not target:
        return ctx.record("halluc_latin", SKIP,
                          reason="no th_TH/ko_KR among selected langs (M23 strict scope)")
    rc_st, out_st = sh([PY, g, "--selftest"])
    st_ok = (rc_st == 0 and "FAILED" not in out_st)
    json_path = os.path.join(ctx.out_dir, "detail_halluc_latin.json")
    src = os.path.join(ctx.game, ctx.args.scripts_dir or "scripts")
    cmd = [PY, g, "--tl", ctx.tl, "--langs", ",".join(target), "--json", json_path]
    if os.path.isdir(src):
        cmd += ["--source", src]
    if ctx.whitelist:
        cmd += ["--whitelist", ctx.whitelist]
    rc, out = sh(cmd)
    detail = ctx.detail("detail_halluc_latin.txt",
                        "### halluc_latin --selftest (rc=%s)\n%s\n\n### scan (rc=%s)\n%s"
                        % (rc_st, out_st, rc, out))
    m1 = find_int(r"TOTAL candidates[^:]*:\s*(\d+)\s*distinct", out, -1)   # text
    m2 = -1
    jdoc = None
    if os.path.isfile(json_path):
        try:
            with io.open(json_path, encoding="utf-8") as f:
                jdoc = json.load(f)
            m2 = int(jdoc.get("total_distinct", -1))                        # json
        except Exception:                                                    # noqa: BLE001
            m2 = -1
            jdoc = None
    v = crosscheck(ctx, "halluc_latin.candidates", m1, m2)

    # --- adjudicated-registry overlay (ENTRY LAYER ONLY; the gate above already
    # scanned + reported EVERY raw candidate into detail/JSON, coverage is NOT
    # narrowed here). Reuse the SAME registry loader as mech_scan/font_coverage
    # (load_adjudicated) -- no second loader, no second registry. Narrow key =
    # (lang, file-basename, block_id, token); editing the block so the token or
    # its enclosing translate block changes makes the key stop matching, so the
    # item resurfaces as a NEW candidate automatically (self-invalidation).
    hkeys = []
    if isinstance(jdoc, dict):
        for lg, pl in (jdoc.get("per_lang") or {}).items():
            for smp in (pl.get("samples") or []):
                frel = smp.get("file", "") or ""
                fpath = os.path.join(ctx.tl, frel.replace("/", os.sep).replace("\\", os.sep))
                bid, _ex = resolve_block(fpath, int(smp.get("line", 0) or 0))
                hkeys.append((lg, os.path.basename(frel.replace("\\", "/")),
                              bid, smp.get("token")))
    hkeys = list(dict.fromkeys(hkeys))                # distinct narrow keys
    adj_m1 = 0                                         # M1: finding-centric
    for key in hkeys:
        if key in ctx.adjudicated["halluc"]:
            adj_m1 += 1
            ctx.adj_hits.append(ctx.adjudicated["halluc"][key])
    adj_m2 = sum(1 for rk in ctx.adjudicated["halluc"] if rk in hkeys)   # M2: registry-centric
    v_adj = crosscheck(ctx, "halluc_latin.adjudicated", adj_m1, adj_m2)
    cand_total = m2 if m2 >= 0 else (m1 if m1 >= 0 else 0)
    new = max(0, cand_total - adj_m1)                 # unregistered candidates
    ctx.new_findings += new

    counts = {"langs": len(target), "candidates_distinct": m1,
              "adjudicated": adj_m1, "new": new,
              "selftest": "PASS" if st_ok else "FAIL",
              "crosscheck": "%s/%s" % (v, v_adj)}
    scope = "langs=%s" % ",".join(target)
    if not st_ok:
        return ctx.record("halluc_latin", FAIL, counts,
                          "gate selftest FAILED -> zero-candidate untrustworthy", detail, langs_note=scope)
    if rc != 0:
        return ctx.record("halluc_latin", FAIL, counts, "halluc_latin exited %s" % rc, detail, langs_note=scope)
    if v == "DIFF" or v_adj == "DIFF":
        return ctx.record("halluc_latin", FAIL, counts,
                          "cross-check DIFF -> candidate count UNTRUSTWORTHY (cand m1=%s/m2=%s, "
                          "adjudicated m1=%d/m2=%d)" % (m1, m2, adj_m1, adj_m2),
                          detail, langs_note=scope)
    if new > 0:
        return ctx.record("halluc_latin", WARN, counts,
                          "ADVISORY: %d NEW candidate hallucinated-latin token(s) \u5f85\u4eba\u5de5\u786e\u8ba4 "
                          "(+%d adjudicated; unregistered candidates are NEVER auto-exempted)" % (new, adj_m1),
                          detail, langs_note=scope)
    if adj_m1 > 0:
        return ctx.record("halluc_latin", ADJUDICATED, counts,
                          "all %d candidate(s) match the adjudicated registry (0 new); the gate STILL "
                          "reported every raw candidate in detail (overlay is entry-layer only)" % adj_m1,
                          detail, langs_note=scope)
    return ctx.record("halluc_latin", PASS, counts, "", detail, langs_note=scope)


def step_consistency(ctx):
    """Agent-profile wiring gate (consistency_check.py): the vn-review-*/vn-translate-*
    common blocks must match, and every language the project really ships under
    game/tl must have a profile. langs come from the real tl dirs; the hardcoded table
    is only a fallback and is announced as such ([FALLBACK]). Any drift / missing
    profile / refusal (e.g. no game/tl, no resolvable agents dir) -> FAIL, never a
    silent drop of the step."""
    g = tool_path("consistency")
    if not g:
        return ctx.record("consistency", SKIP, reason="consistency_check.py not found")
    cmd = [PY, g, "--project", ctx.project, "--tl", ctx.tl]
    agents_dir = getattr(ctx.args, "agents", None)
    if agents_dir:
        cmd += ["--agents", agents_dir]
    rc, out = sh(cmd)
    detail = ctx.detail("detail_consistency.txt", out)
    n = find_int(r"drift_or_missing=(\d+)", out, -1)
    k = find_int(r"langs=(\d+)", out, -1)
    m = re.search(r"langs_source=(\S+)", out)
    src = m.group(1) if m else "?"
    counts = {"drift_or_missing": n, "langs": k, "langs_source": src, "rc": rc}
    if rc is None:
        return ctx.record("consistency", FAIL, counts, "consistency_check did not run", detail)
    if rc == 0 and n == 0:
        return ctx.record("consistency", PASS, counts,
                          "langs came from the FALLBACK table" if src == "fallback" else "",
                          detail)
    if rc == 0:
        return ctx.record("consistency", FAIL, counts,
                          "rc=0 yet drift_or_missing=%s -> gate self-report inconsistent" % n,
                          detail)
    tail = [l for l in out.splitlines() if l.strip()]
    return ctx.record("consistency", FAIL, counts,
                      "drift/missing or the gate refused to compare (rc=%s, langs_source=%s); "
                      "last line: %s" % (rc, src, (tail[-1] if tail else "no output")), detail)
def step_wiring_check(ctx):
    """M20 reconciliation: report fact-source fields DEFINED but with NO consumer
    (half-wired registry). Report-only: never deletes/rewrites a field. WARN when
    unwired fields exist (a ruling for the user), PASS when all wired."""
    g = tool_path("wiring_check")
    if not g:
        return ctx.record("wiring_check", SKIP, reason="wiring_check.py not found")
    if not ctx.punct_registry:
        return ctx.record("wiring_check", SKIP,
                          reason="punct_registry.json not found (pass --punct-registry)")
    # consumers = wrapped tools that may read the registry (SKILLS-relative, no abs
    # path). Declared paths are passed through UNFILTERED: a stale entry must be named
    # by wiring_check ([MISSING CONSUMER] + rc=2) instead of vanishing quietly.
    consumer_paths = [
        os.path.join(SKILLS, "renpy-vn-translation", "scripts", "punct_native.py"),
        os.path.join(SKILLS, "vn-localization-audit", "scripts", "punct_normalize.py"),
        os.path.join(SKILLS, "vn-localization-audit", "scripts", "consistency_check.py"),
        tool_path("punct_guard") or "",
    ]
    consumers = ",".join(p for p in consumer_paths if p)
    rc_st, out_st = sh([PY, g, "--selftest"])
    st_ok = (rc_st == 0 and "FAILED" not in out_st)
    json_path = os.path.join(ctx.out_dir, "detail_wiring_check.json")
    rc, out = sh([PY, g, "--registry", ctx.punct_registry,
                  "--consumers", consumers, "--json", json_path])
    detail = ctx.detail("detail_wiring_check.txt",
                        "### wiring_check --selftest (rc=%s)\n%s\n\n### check (rc=%s)\n%s"
                        % (rc_st, out_st, rc, out))
    m1 = find_int(r"unwired_fields=(\d+)", out, -1)          # text summary line
    m2 = -1
    if os.path.isfile(json_path):
        try:
            with io.open(json_path, encoding="utf-8") as f:
                m2 = len(json.load(f).get("unwired", []))     # json list length
        except Exception:                                                    # noqa: BLE001
            m2 = -1
    v = crosscheck(ctx, "wiring_check.unwired", m1, m2)
    missing = re.findall(r"^\[MISSING CONSUMER\].*: (.+)$", out, re.M)
    counts = {"unwired_fields": m1, "selftest": "PASS" if st_ok else "FAIL",
              "crosscheck": v, "missing_consumers": len(missing)}
    if not st_ok:
        return ctx.record("wiring_check", FAIL, counts,
                          "gate selftest FAILED -> reconciliation untrustworthy", detail)
    if missing:
        return ctx.record("wiring_check", FAIL, counts,
                          "consumer table is STALE: %d declared path(s) not readable -> "
                          "wiring verdict unusable: %s"
                          % (len(missing), ", ".join(os.path.basename(x) for x in missing)),
                          detail)
    if rc != 0:
        return ctx.record("wiring_check", FAIL, counts, "wiring_check exited %s" % rc, detail)
    if v == "DIFF":
        return ctx.record("wiring_check", FAIL, counts,
                          "cross-check DIFF -> unwired count UNTRUSTWORTHY (m1=%s/m2=%s)" % (m1, m2), detail)
    if m1 and m1 > 0:
        return ctx.record("wiring_check", WARN, counts,
                          "ADVISORY: %d fact-source field(s) defined but UNWIRED (report-only; "
                          "wire-or-drop is a user ruling, never auto-fixed here)" % m1, detail)
    return ctx.record("wiring_check", PASS, counts, "", detail)


def step_run_regression(ctx):
    g = tool_path("run_regression")
    if not g:
        return ctx.record("run_regression", SKIP, reason="run_regression.py not found")
    rc, out = sh([PY, g], timeout=1200)
    detail = ctx.detail("detail_run_regression.txt", out)
    n_pass = n_gap = n_fail = n_skip = 0
    m = re.search(r"汇总：(.+)", out)
    if m:
        seg = m.group(1)
        n_pass = find_int(r"PASS\s+(\d+)", seg, 0)
        n_gap = find_int(r"GAP-CONFIRMED\s+(\d+)", seg, 0)
        n_fail = find_int(r"FAIL\s+(\d+)", seg, 0)
        n_skip = find_int(r"SKIP\s+(\d+)", seg, 0)
    counts = {"PASS": n_pass, "GAP_CONFIRMED": n_gap, "FAIL": n_fail, "SKIP": n_skip, "rc": rc}
    if rc != 0 or n_fail:
        return ctx.record("run_regression", FAIL, counts,
                          "%d regression case(s) FAILED (a gate may have regressed)" % n_fail, detail)
    if n_pass == 0 and n_gap == 0 and n_skip > 0:
        return ctx.record("run_regression", SKIP, counts,
                          "all cases SKIP: fixtures missing -> run tests/make_fixtures.py "
                          "(a WRITE action) to regenerate, then re-run", detail)
    return ctx.record("run_regression", PASS, counts, "", detail)


def step_verify_gate(ctx):
    g = tool_path("verify_gate")
    if not g:
        return ctx.record("verify_gate", SKIP, reason="verify_gate.py not found")
    if not ctx.args.allow_game_write:
        return ctx.record(
            "verify_gate", SKIP,
            reason="GAME-WRITE gated OFF by default: verify_gate DELETES .rpyc, "
                   "RECOMPILES into game/ and LAUNCHES the game. Pass "
                   "--allow-game-write to enable (writing to game/ must be explicit).")
    rc, out = sh([PY, g, "--project", ctx.project,
                  "--langs", ",".join(ctx.langs_sel)], timeout=1200)
    detail = ctx.detail("detail_verify_gate.txt", out)
    ok = (rc == 0 and "GATE PASS" in out)
    counts = {"rc": rc}
    warn = "!! GAME WRITE ENABLED: .rpyc regenerated under game/, game was launched !!"
    return ctx.record("verify_gate", PASS if ok else FAIL, counts,
                      ("" if ok else "verify_gate did not pass") + " | " + warn, detail)


def step_script_purity(ctx):
    """X4 unicode block whitelist, 14 langs, report-level (never auto-blocked).
    Canary poison-pill selftest first: 2 known leaks MUST be caught, else the
    round is void. Unconfigured langs are counted and reported, never silent."""
    g = tool_path("script_purity")
    if not g:
        return ctx.record("script_purity", SKIP, reason="script_purity.py not found")
    if not ctx.tl or not os.path.isdir(ctx.tl):
        return ctx.record("script_purity", SKIP, reason="tl dir not found")
    rc_st, out_st = sh([PY, g, "--selftest"])
    st_ok = (rc_st == 0 and "FAILED" not in out_st)
    json_path = os.path.join(ctx.out_dir, "detail_script_purity.json")
    cmd = [PY, g, "--tl", ctx.tl, "--json", json_path]
    if ctx.langs_sel:
        cmd += ["--langs", ",".join(ctx.langs_sel)]
    if ctx.whitelist:
        cmd += ["--terms", ctx.whitelist]
    rc, out = sh(cmd)
    detail = ctx.detail("detail_script_purity.txt",
                        "### script_purity --selftest (rc=%s)\n%s\n\n### scan (rc=%s)\n%s"
                        % (rc_st, out_st, rc, out))
    counts = {"selftest": "PASS" if st_ok else "FAIL", "rc": rc}
    if not st_ok:
        return ctx.record("script_purity", FAIL, counts,
                          "canary selftest FAILED -> zero-violation untrustworthy",
                          detail)
    jdoc = None
    if os.path.isfile(json_path):
        try:
            with io.open(json_path, encoding="utf-8") as f:
                jdoc = json.load(f)
        except Exception:                                        # noqa: BLE001
            jdoc = None
    if not isinstance(jdoc, dict) or not jdoc.get("ok"):
        return ctx.record("script_purity", FAIL, counts,
                          "could not parse script_purity JSON output", detail)
    c = jdoc.get("counts") or {}
    counts.update({"langs": c.get("langs_scanned"),
                   "violations": c.get("violations"),
                   "unconfigured": c.get("langs_unconfigured"),
                   "files": c.get("files"), "translations": c.get("translations"),
                   "terms_source": jdoc.get("terms_source")})
    unconf = [p.get("lang") for p in (jdoc.get("per_lang") or [])
              if not p.get("configured")]
    note = ("; unconfigured langs (counted, never silent): %s" % ",".join(unconf)
            if unconf else "")
    viol = c.get("violations") or 0
    # X4 ruling: block violations are REPORT-level -> WARN (does not drive exit).
    # Zero violations still carries the canary-proven conclusion, never silent.
    status = WARN if viol else PASS
    reason = ("%d block-violation char(s) (report-level; NOT auto-blocked)%s"
              % (viol, note) if viol
              else "0 block violations (canary selftest proven)%s" % note)
    return ctx.record("script_purity", status, counts, reason, detail)


STEP_FN = {
    "preflight": step_preflight,
    "termdb_check": step_termdb_check,
    "lang_coverage": step_lang_coverage,
    "gen_whitelist": step_gen_whitelist,
    "mech_scan": step_mech_scan,
    "mech_lang": step_mech_lang,
    "punct_guard": step_punct_guard,
    "script_purity": step_script_purity,
    "font_coverage": step_font_coverage,
    "content_match": step_content_match,
    "halluc_latin": step_halluc_latin,
    "consistency": step_consistency,
    "wiring_check": step_wiring_check,
    "run_regression": step_run_regression,
    "verify_gate": step_verify_gate,
}


# --------------------------------------------------------------------------- #
# summary rendering (ASCII-safe, compact)
# --------------------------------------------------------------------------- #
def fmt_counts(counts):
    parts = []
    for k, v in counts.items():
        if k == "per_lang":
            continue
        if isinstance(v, list):
            v = ",".join(str(x) for x in v) if v else "-"
        parts.append("%s=%s" % (k, v))
    return " ".join(parts)


def render_summary(ctx, elapsed_ms):
    a = ctx.args
    L = []
    L.append("UNIFIED LOCALIZATION AUDIT (read-only entry)  audit_all.py")
    L.append("time      : %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    L.append("project   : %s" % ctx.project)
    L.append("mode      : %s" % ("READ-ONLY (writes gated OFF)"
             if not (a.allow_write or a.allow_game_write) else "WRITE-ENABLED"))
    if a.allow_game_write:
        L.append("!! WARNING : --allow-game-write is ON -> verify_gate writes .rpyc "
                 "into game/ and LAUNCHES the game !!")
    if a.allow_write:
        L.append("!! WARNING : --allow-write is ON -> whitelist.json/badforms.json regenerated !!")
    L.append("langs sel : %s" % (",".join(ctx.langs_sel) or "-"))
    L.append("langs skip: %s" % (",".join(ctx.langs_skip) or "-")
             + ("  (suspended / filtered)" if ctx.langs_skip else ""))
    tml = ctx.trust.get("mech")
    tpg = ctx.trust.get("punct")
    vmap = {True: "PASS", False: "FAIL", None: "N/A"}
    L.append("selftest  : mech_lang=%s punct_guard=%s  (zero-hit %s)" % (
        vmap[tml], vmap[tpg], "trustworthy" if (tml and tpg) else "NOT-proven"))
    L.append("")
    L.append("%-3s %-14s %-11s %s" % ("#", "STEP", "STATUS", "KEY COUNTS / REASON"))
    n_pass = n_fail = n_skip = n_warn = n_adj = 0
    idx = 0
    for rec in ctx.results:
        idx += 1
        st = rec["status"]
        if st == PASS:
            n_pass += 1
        elif st == FAIL:
            n_fail += 1
        elif st == WARN:
            n_warn += 1
        elif st == ADJUDICATED:
            n_adj += 1
        else:
            n_skip += 1
        L.append("%-3d %-14s %-11s %s" % (idx, rec["step"], st, fmt_counts(rec["counts"])))
        if rec["reason"]:
            L.append("    reason: %s" % rec["reason"])
        if rec["langs_note"]:
            L.append("    scope : %s" % rec["langs_note"])
    L.append("")
    # --- adjudicated / new overlay (two lines, per task requirement) ---
    reg = ctx.adjudicated
    dates = sorted(set(h.get("ruled_at", "?") for h in ctx.adj_hits if isinstance(h, dict)))
    reasons = []
    for h in ctx.adj_hits:
        if isinstance(h, dict):
            r = (h.get("reason") or "").strip()
            if r and r not in reasons:
                reasons.append(r)
    short_reason = "-"
    if reasons:
        r0 = reasons[0]
        short_reason = (r0[:40] + "...") if len(r0) > 40 else r0
    L.append("adjudicated: %d finding(s) matched registry [src=%s entries mech=%d font=%d halluc=%d]  ruled=%s"
             % (len(ctx.adj_hits), reg.get("source", "none"), reg.get("mech_n", 0),
                reg.get("font_n", 0), reg.get("halluc_n", 0), ",".join(dates) or "-"))
    L.append("             reason: %s" % short_reason)
    L.append("new        : %d finding(s) NOT in registry (mech new -> FAIL; font/halluc new -> WARN)"
             % ctx.new_findings)
    # --- coverage self-proof (never "all green because nothing was scanned") ---
    cov = ctx.coverage or {}
    L.append("coverage   : files=%s lines=%s langs_sel=%d langs_skip=%d skip-events=%d"
             % (cov.get("files", "?"), cov.get("lines", "?"), len(ctx.langs_sel),
                len(ctx.langs_skip), ctx.skip_count))
    if cov.get("skip_reasons"):
        L.append("             skipped: %s" % cov["skip_reasons"])
    # --- double-path cross-check summary ---
    diffs = [c for c in ctx.crosscheck if c["verdict"] == "DIFF"]
    L.append("crosscheck : %d metric(s) dual-computed  %s"
             % (len(ctx.crosscheck),
                "ALL MATCH" if not diffs else "DIFF=%d -> UNTRUSTWORTHY (step forced FAIL)" % len(diffs)))
    for c in diffs:   # per-metric detail only on DIFF (full list lives in SUMMARY.json)
        L.append("             %-26s m1=%-4s m2=%-4s %s" % (c["metric"], c["m1"], c["m2"], c["verdict"]))
    # --- run-to-run diff vs previous SUMMARY.json ---
    d = ctx.diff or {}
    if d.get("baseline") is None:
        L.append("diff       : no baseline (first run) -> nothing to compare")
    elif d.get("no_change"):
        L.append("diff       : NO CHANGE vs baseline")
    else:
        L.append("diff       : added=%s removed=%s changed=%s"
                 % (",".join(d.get("added", [])) or "-",
                    ",".join(d.get("removed", [])) or "-",
                    ",".join(d.get("changed", [])) or "-"))
    L.append("")
    executed = len([r for r in ctx.results if r["status"] != SKIP]) or 1
    L.append("TOTAL     : steps=%d PASS=%d WARN=%d ADJUDICATED=%d FAIL=%d SKIP=%d  (skip-events=%d)"
             % (len(ctx.results), n_pass, n_warn, n_adj, n_fail, n_skip, ctx.skip_count))
    L.append("elapsed   : %d ms total" % elapsed_ms)
    L.append("output    : summary=0 bytes  details=%d bytes  (agent reads summary only)"
             % ctx.detail_bytes)
    L.append("roundtrip : 1 Bash + 1 read  (vs ~%d Bash + ~%d reads if run separately)"
             % (executed, executed))
    L.append("details   : %s" % ctx.out_dir)
    return "\n".join(L), (n_pass, n_fail, n_skip, n_warn, n_adj)


def compute_exit(ctx, n_fail):
    if ctx.trust.get("mech") is False or ctx.trust.get("punct") is False:
        return 3
    if n_fail:
        return 1
    return 0


# --------------------------------------------------------------------------- #
# selftest: craft a bad fixture and prove the chain can actually FAIL
# --------------------------------------------------------------------------- #
BAD_TERMDB = u"""- id: bad-entry
  zh: \u793a\u4f8b
  type: NOT_A_VALID_TYPE
  status: pending
  forms:
    fr: [borne d'arcade]
"""

# NOTE: mech_scan only covers strings-block old/new (S3/S4); dialogue-line (S1)
# defects are mech_lang's job. The fixture therefore carries BOTH an S1 defect
# (CJK residue + unbalanced bracket in a dialogue line) and an S3/S4 defect (an
# empty `new` and a CJK-residue `new` inside a strings block) so that mech_scan
# and mech_lang each light up on the layer they actually own.
BAD_TL = u"""translate xx_XX day01_bad_1:
    # e "Hello there"
    e "\u4f60\u597d\u4e16\u754c"

translate xx_XX day01_bad_2:
    # e "Second line"
    e "unclosed [bracket"

translate xx_XX strings:
    old "Start"
    new ""

    old "Continue"
    new "\u7ee7\u7eed [unclosed"
"""

BAD_SRC = u"""label day01:
    e "Hello there"
    e "Second line"
    e "Third line never translated"
    return
"""


def build_nodb_fixture(root):
    # R3b sentinel fixture: same broken tl, but NO termdb at either standard position
    # and no termdb-like file anywhere under AGENTS -> termdb_check must FAIL with the
    # 'NO TERMDB' cause (never a bogus 'structural errors' message, never a silent skip).
    game = os.path.join(root, "game")
    os.makedirs(os.path.join(game, "scripts"))
    os.makedirs(os.path.join(game, "tl", "xx_XX", "scripts"))
    with io.open(os.path.join(game, "scripts", "day01.rpy"), "w", encoding="utf-8", newline="\n") as f:
        f.write(BAD_SRC)
    with io.open(os.path.join(game, "tl", "xx_XX", "scripts", "day01.rpy"), "w", encoding="utf-8", newline="\n") as f:
        f.write(BAD_TL)
    os.makedirs(os.path.join(root, "AGENTS", "docs"))
    return root


def build_bad_fixture(root):
    game = os.path.join(root, "game")
    os.makedirs(os.path.join(game, "scripts"))
    os.makedirs(os.path.join(game, "tl", "xx_XX", "scripts"))
    with io.open(os.path.join(game, "scripts", "day01.rpy"), "w", encoding="utf-8", newline="\n") as f:
        f.write(BAD_SRC)
    with io.open(os.path.join(game, "tl", "xx_XX", "scripts", "day01.rpy"), "w", encoding="utf-8", newline="\n") as f:
        f.write(BAD_TL)
    dbdir = os.path.join(root, "AGENTS", "docs")
    os.makedirs(dbdir)
    with io.open(os.path.join(dbdir, "termdb.yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(BAD_TERMDB)
    return root


def run_selftest(args):
    """Prove the entry can report FAIL. Builds a deliberately broken mini
    project and asserts the data-layer + mechanical + block steps light up."""
    aa_reset_reasons()
    tmp = args.selftest_dir or tempfile.mkdtemp(prefix="audit_all_selftest_")
    if args.selftest_dir:
        os.makedirs(tmp, exist_ok=True)
    proj = os.path.join(tmp, "badproj")
    if os.path.isdir(proj):
        shutil.rmtree(proj)
    build_bad_fixture(proj)
    out_dir = os.path.join(tmp, "selftest_out")
    os.makedirs(out_dir, exist_ok=True)

    print("[selftest] bad fixture at: %s" % proj)
    print("[selftest] output at     : %s" % out_dir)
    sa = argparse.Namespace(**vars(args))
    sa.project = proj
    sa.out_dir = out_dir
    sa.langs = "xx_XX"
    sa.skip_langs = ""
    # gen_whitelist / halluc_latin legitimately SKIP with a reason; run them so the
    # "every SKIP carries a reason" invariant is actually exercised. Before, --only
    # excluded them, so SKIP-with-reason stayed NONE and the assertion was decorative
    # (CS-adversarial-tools.md 三.3). They do not touch expect_fail below.
    sa.only = ("preflight,termdb_check,lang_coverage,mech_scan,mech_lang,content_match,"
               "gen_whitelist,halluc_latin")
    sa.skip = ""
    sa.fail_fast = False
    sa.allow_write = False
    sa.allow_game_write = False
    sa.termdb = os.path.join(proj, "AGENTS", "docs", "termdb.yaml")
    sa.whitelist = None
    sa.block_exempt = None
    rc = run_audit(sa)

    summary_path = os.path.join(out_dir, "SUMMARY.txt")
    txt = io.open(summary_path, encoding="utf-8").read() if os.path.isfile(summary_path) else ""
    # C12（R2）：bad 夹具的 game/tl/xx_XX 不在桥表里，覆盖闸门必须亮红并点名它。
    expect_fail = ["termdb_check", "mech_scan", "content_match", "lang_coverage"]
    proved = []
    for step in expect_fail:
        m = re.search(r"\d+\s+%-14s\s+(\w+)" % re.escape(step), txt)
        if m and m.group(1) == FAIL:
            proved.append(step)
    print("[selftest] entry exit code : %s" % rc)
    print("[selftest] steps that correctly reported FAIL: %s" % (",".join(proved) or "NONE"))
    # 2026-10-09（GD-1 指出：39/39 断言从不设 require_locked=True ⇒ 就绪度 FAIL 分支零回归覆盖）。
    # 正向：加旗必须让 punct_guard 变红；反向对照：把六槽全拍板后再加旗，不得因就绪度变红。
    def _pg_status(dirname):
        """返回 (状态, reason 片段) —— 只比状态会把别的红当成就绪度红（GD-1 同类教训）。"""
        sp = os.path.join(dirname, "SUMMARY.txt")
        if not os.path.isfile(sp):
            return "NO-SUMMARY", ""
        t = io.open(sp, encoding="utf-8").read()
        m = re.search(r"\d+\s+punct_guard\s+(\w+)([^\n]*(?:\n\s+reason:[^\n]*)?)", t)
        return (m.group(1), m.group(0)) if m else ("NO-ROW", "")

    od_rl = os.path.join(tmp, "selftest_out_rl")
    os.makedirs(od_rl, exist_ok=True)
    sa_rl = argparse.Namespace(**vars(sa))
    sa_rl.only = "punct_guard"
    sa_rl.require_locked = True
    sa_rl.out_dir = od_rl
    run_audit(sa_rl)
    st_rl, rs_rl = _pg_status(od_rl)
    # 就绪度红必须"是就绪度造成的"：reason 里要点名未拍板槽，否则算别的红冒充。
    rl_named = u"\u672a\u62cd\u677f" in rs_rl

    od_ok = os.path.join(tmp, "selftest_out_ok")
    os.makedirs(od_ok, exist_ok=True)
    # 反向夹具必须能走到就绪度判定之后的出口：bad 夹具的 termdb 有错会让 punct_guard 提前 rc=3 早退，
    # 于是 ok_clean 恒真、这条控制空转（GD-2 实测）。给它一份"合法但空"的骨架库（init 产物、注释-only）。
    td_empty = os.path.join(proj, "AGENTS", "docs", "termdb_empty.yaml")
    io.open(td_empty, "w", encoding="utf-8", newline="\n").write("# 合法空骨架（注释-only）：仅供就绪度反向对照\n")
    reg_ok = os.path.join(proj, "AGENTS", "docs", "punct_registry_full.json")
    # 手搓的全拍板表会被 punct_guard 判非法值（rc=3 早退），走不到就绪度分支 ⇒ 反向断言空转
    # （GD-2 与同目录变异双证）。所以这份表一律由**工具自己**生成：init 建骨架 + decide 逐槽拍板。
    pri = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                       "renpy-vn-translation", "scripts", "punct_registry_init.py")
    if not os.path.isfile(pri):
        print("[selftest] WARN punct_registry_init not found at %s (reverse control would be vacuous)" % pri)
    tl_root = os.path.join(proj, "game", "tl")
    rl_built = False
    if os.path.isfile(pri):
        rc_i, _o_i = sh([PY, pri, "init", "--tl", tl_root, "--out", reg_ok])
        decided = 0
        for spec in ("xx_XX.ellipsis=U+2026",
                     "xx_XX.quotes.outer=U+201C,U+201D",
                     "xx_XX.quotes.inner=U+2018,U+2019",
                     "xx_XX.dashes=U+2014",
                     "xx_XX.spacing.before_high_punct=U+00A0",
                     "xx_XX.spacing.nbsp_policy=keep_nbsp"):
            rc_d, _o_d = sh([PY, pri, "decide", "--registry", reg_ok, "--tl", tl_root,
                             "--decide", spec, "--basis", "selftest fixture"])
            decided += 1 if rc_d == 0 else 0
        rl_built = rc_i == 0 and decided == 6 and os.path.isfile(reg_ok)
    print("[selftest] readiness reverse fixture built by the tool itself: %s" % rl_built)

    sa_ok = argparse.Namespace(**vars(sa))
    sa_ok.only = "punct_guard"
    sa_ok.require_locked = True
    sa_ok.punct_registry = reg_ok
    sa_ok.termdb = td_empty
    sa_ok.out_dir = od_ok
    run_audit(sa_ok)
    st_ok, rs_ok = _pg_status(od_ok)
    # 反向对照：全拍板夹具加旗时，红**不得**来自就绪度（别的原因照旧允许红）。
    ok_clean = rl_built and u"\u672a\u62cd\u677f" not in rs_ok
    print("[selftest] readiness gate: half-empty+%s -> punct_guard=%s 点名未拍板=%s | "
          "full+%s -> punct_guard=%s 就绪度未参与=%s"
          % ("--require-locked", st_rl, rl_named, "--require-locked", st_ok, ok_clean))
    if st_rl != FAIL or not rl_named:
        print("[selftest] RESULT: FAIL (readiness gate never fires, or fires without naming slots)")
        return 1
    if not rl_built:
        print("[selftest] RESULT: FAIL (reverse fixture NOT buildable -> readiness control unproven, "
              "refusing to count a vacuous check as coverage)")
        return 1
    if not ok_clean:
        print("[selftest] RESULT: FAIL (readiness gate fires on a fully-decided registry)")
        return 1

    # R3b: a second fixture WITHOUT any termdb must FAIL termdb_check and name the
    # cause (没建), so the probe fix can never degrade into a silent green run.
    proj2 = os.path.join(tmp, "nodbproj")
    if os.path.isdir(proj2):
        shutil.rmtree(proj2)
    os.makedirs(proj2)
    build_nodb_fixture(proj2)
    sb = argparse.Namespace(**vars(sa))
    sb.project = proj2
    sb.termdb = None
    sb.only = "termdb_check"
    sb.out_dir = os.path.join(tmp, "selftest_out_nodb")
    os.makedirs(sb.out_dir, exist_ok=True)
    rc2 = run_audit(sb)
    t2p = os.path.join(sb.out_dir, "SUMMARY.txt")
    t2 = io.open(t2p, encoding="utf-8").read() if os.path.isfile(t2p) else ""
    nodb_ok = (rc2 != 0 and "NO TERMDB" in t2 and "termdb_init.py init" in t2)
    print("[selftest] no-termdb fixture : rc=%s, cause 'NO TERMDB' + init command named: %s"
          % (rc2, "YES" if nodb_ok else "NO"))
    # R4：无项目本地白名单必须被点名，不许静默容忍。
    wl_missing = "no[MISSING]" in txt
    print("[selftest] absent whitelist named in SUMMARY (no[MISSING]): %s"
          % ("YES" if wl_missing else "NO"))
    # "SKIP 必带理由" is now a FORCED assertion: each expected SKIP step must render
    # a SKIP row immediately followed by a non-empty reason: line, and this gates ok
    # (rc 1 otherwise). A dropped SKIP reason can no longer pass silently.
    expected_skip = ("gen_whitelist", "halluc_latin")
    skip_kept = []
    for step in expected_skip:
        m = re.search(r"\d+\s+%-14s\s+SKIP[^\n]*\n\s*reason:\s*\S" % re.escape(step), txt)
        if m:
            skip_kept.append(step)
    skip_ok = len(skip_kept) == len(expected_skip)
    print("[selftest] SKIP-with-reason kept: %s (%d/%d required)"
          % (",".join(skip_kept) or "NONE", len(skip_kept), len(expected_skip)))
    # ---- T1 施工批：R2 C12（闸门真跑到 + 能点名）与 C5（缺参数就非 0、零写盘）----
    import contextlib
    _t1 = []

    def _say(name, cond, note=""):
        print("[selftest] [%s] %-48s %s" % ("PASS" if cond else "FAIL", name, note[:96]))
        return bool(cond)

    _m = re.search(r"\d+\s+lang_coverage\s+FAIL[^\n]*\n\s*reason:\s*(.*)", txt)
    _t1.append(_say("c12_coverage_gate_runs_in_chain_and_names_the_dir",
                    _m is not None and "xx_XX" in (_m.group(1) if _m else ""),
                    (_m.group(1)[:70] if _m else "lang_coverage 没有亮红")))
    # 卡点 10（CE-2 终态实测）：next 首条建议把新人指向 <SK>/vn-termdb/scripts/lang_map.json
    # （技能源码），与文档"一切产物都在项目侧"直接对冲。这里把优先级钉死：
    # 项目侧桥表必须先出现，技能树路径只允许出现在"仅技能维护者"条款之后。
    _r9 = _m.group(1) if _m else ""
    _ip9 = _r9.find(u"AGENTS")
    _is9 = _r9.find(u"<SK>/vn-termdb/scripts/lang_map.json")
    _ig9 = _r9.find(u"仅技能维护者")
    _t1.append(_say("c9_next_advice_leads_with_the_project_side_bridge_table",
                    _ip9 >= 0 and (_is9 < 0 or _ip9 < _is9),
                    "proj@%s skill@%s" % (_ip9, _is9)))
    _t1.append(_say("c9_skill_tree_path_is_gated_behind_a_maintainer_clause",
                    _is9 >= 0 and _ig9 >= 0 and _ig9 < _is9,
                    "maintainer@%s skill@%s" % (_ig9, _is9)))
    # 假对照：改写不得把可执行信息改没——点名语向、--lang-map、forms 三件事缺一即 FAIL
    # （若有人把整段 next 缩成一句空话，这条会监着）。
    _t1.append(_say("c9_neg_control_advice_still_names_dir_flag_and_forms",
                    _r9.count(u"xx_XX") >= 1 and u"--lang-map" in _r9 and u"forms" in _r9,
                    _r9[:70]))
    # 假对照一：全桥表的夹具必须让这一步转绿（闸门不是无脑红）
    proj3 = os.path.join(tmp, "goodtl")
    if os.path.isdir(proj3):
        shutil.rmtree(proj3)
    os.makedirs(os.path.join(proj3, "game", "scripts"))
    os.makedirs(os.path.join(proj3, "game", "tl", "en_US", "scripts"))
    with io.open(os.path.join(proj3, "game", "scripts", "day01.rpy"), "w",
                 encoding="utf-8", newline="\n") as f:
        f.write(BAD_SRC)
    with io.open(os.path.join(proj3, "game", "tl", "en_US", "scripts", "day01.rpy"), "w",
                 encoding="utf-8", newline="\n") as f:
        f.write(BAD_TL)
    dbdir3 = os.path.join(proj3, "AGENTS", "docs")
    os.makedirs(dbdir3)
    with io.open(os.path.join(dbdir3, "termdb.yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write(BAD_TERMDB)
    sc = argparse.Namespace(**vars(sa))
    sc.project = proj3
    sc.termdb = os.path.join(dbdir3, "termdb.yaml")
    sc.langs = "en_US"
    sc.only = "lang_coverage"
    sc.skip = ""
    sc.out_dir = os.path.join(tmp, "selftest_out_goodtl")
    os.makedirs(sc.out_dir, exist_ok=True)
    rc_good = run_audit(sc)
    g3 = os.path.join(sc.out_dir, "SUMMARY.txt")
    _tg = io.open(g3, encoding="utf-8").read() if os.path.isfile(g3) else ""
    _t1.append(_say("c12_neg_control_bridged_fixture_turns_the_gate_green",
                    rc_good == 0 and re.search(r"\d+\s+lang_coverage\s+PASS", _tg) is not None,
                    "rc=%s" % rc_good))
    # C5：缺 --out-dir -> [MISSING] rc=2，且 cwd 里不许冒出 _audit_out
    _old_cwd = os.getcwd()
    probe_cwd = os.path.join(tmp, "cwd_probe")
    os.makedirs(probe_cwd, exist_ok=True)
    sm = argparse.Namespace(**vars(sa))
    sm.out_dir = None
    _buf = io.StringIO()
    try:
        os.chdir(probe_cwd)
        with contextlib.redirect_stdout(_buf):
            rc_missing = run_audit(sm)
    finally:
        os.chdir(_old_cwd)
    _cap_m = _buf.getvalue()
    _t1.append(_say("c5_missing_outdir_is_named_rc2",
                    rc_missing == 2 and "[MISSING]" in _cap_m, "rc=%s" % rc_missing))
    _t1.append(_say("c5_neg_control_no_silent_audit_out_dir_written",
                    not os.path.isdir(os.path.join(probe_cwd, "_audit_out")),
                    "cwd=%s" % probe_cwd))
    sp = argparse.Namespace(**vars(sa))
    sp.out_dir = os.path.join(SKILLS, "vn-localization-audit", "scripts", "_leak_probe")
    _buf2 = io.StringIO()
    with contextlib.redirect_stdout(_buf2):
        rc_pol = run_audit(sp)
    _cap_p = _buf2.getvalue()
    _t1.append(_say("c5_outdir_inside_skill_tree_is_pollution_rc2",
                    rc_pol == 2 and "[POLLUTION]" in _cap_p, "rc=%s" % rc_pol))
    _t1.append(_say("c5_neg_control_pollution_target_stay_uncreated",
                    not os.path.isdir(sp.out_dir), sp.out_dir))
    # 假对照二：显式给 --out-dir 的正常链路照旧落盘（上面 bad 夹具那轮就是）
    _t1.append(_say("c5_neg_control_explicit_outdir_writes_summary",
                    os.path.isfile(summary_path), summary_path))
    # C12 补刀：把 --only 收到只剩 termdb_check，覆盖闸门仍必须在 SUMMARY 里亮红点名。
    so = argparse.Namespace(**vars(sa))
    so.only = "termdb_check"
    so.out_dir = os.path.join(tmp, "selftest_out_narrow")
    os.makedirs(so.out_dir, exist_ok=True)
    rc_narrow = run_audit(so)
    nop = os.path.join(so.out_dir, "SUMMARY.txt")
    t_narrow = io.open(nop, encoding="utf-8").read() if os.path.isfile(nop) else ""
    _t1.append(_say("c12_only_narrowing_cannot_bypass_the_coverage_gate",
                    rc_narrow != 0 and re.search(
                        r"\d+\s+lang_coverage\s+FAIL[^\n]*\n\s*reason:.*xx_XX", t_narrow) is not None,
                    "rc=%s only=termdb_check" % rc_narrow))
    # 假对照：显式 --skip 是唯一出口，且必须留下 SKIP + reason（不许静默消失）。
    sq = argparse.Namespace(**vars(so))
    sq.skip = "lang_coverage"
    sq.out_dir = os.path.join(tmp, "selftest_out_skipped")
    os.makedirs(sq.out_dir, exist_ok=True)
    run_audit(sq)
    sqp = os.path.join(sq.out_dir, "SUMMARY.txt")
    t_skip = io.open(sqp, encoding="utf-8").read() if os.path.isfile(sqp) else ""
    _t1.append(_say("c12_explicit_skip_leaves_a_reasoned_row",
                    re.search(r"\d+\s+lang_coverage\s+SKIP[^\n]*\n\s*reason:\s*\S",
                              t_skip) is not None, "only=termdb_check --skip=lang_coverage"))
    # ---- K4/K7 施工批（2026-10-07）：标签分流 + 桥表生产者 ----
    # PASS 行必须自带机读标签（否则等于没接上分流通道）
    _t1.append(_say("k4_pass_row_carries_the_machine_label",
                    re.search(r"lang_coverage\s+PASS[^\n]*exit_reason=(OK|SCAN_HITS"
                              r"|MISSING_ARG)", _tg) is not None,
                    (_tg.splitlines() or [""])[0][:60]))
    # K4 真绿里的假绿：术语库顶层不是列表 -> 被调方过去发 rc=1，老断言 rc in (0,1) 判 PASS。
    projd = os.path.join(tmp, "dictdb")
    if os.path.isdir(projd):
        shutil.rmtree(projd)
    os.makedirs(os.path.join(projd, "game", "scripts"))
    os.makedirs(os.path.join(projd, "game", "tl", "en_US"))
    ddb = os.path.join(projd, "AGENTS", "docs")
    os.makedirs(ddb)
    io.open(os.path.join(ddb, "termdb.yaml"), "w", encoding="utf-8",
            newline="\n").write(u"foo: bar\n")
    sd = argparse.Namespace(**vars(sa))
    sd.project = projd
    sd.termdb = os.path.join(ddb, "termdb.yaml")
    sd.langs = "en_US"
    sd.only = "lang_coverage"
    sd.skip = ""
    sd.allow_write = False
    sd.out_dir = os.path.join(tmp, "selftest_out_dictdb")
    os.makedirs(sd.out_dir, exist_ok=True)
    rc_dict = run_audit(sd)
    _dd = os.path.join(sd.out_dir, "SUMMARY.txt")
    t_dict = io.open(_dd, encoding="utf-8").read() if os.path.isfile(_dd) else ""
    _t1.append(_say("k4_unreadable_db_can_no_longer_pass_the_coverage_step",
                    rc_dict == 1 and re.search(r"\d+\s+lang_coverage\s+FAIL", t_dict) is not None
                    and "DB_FORMAT" in t_dict, "rc=%s" % rc_dict))
    # 假对照：同一形状的夹具换成**合法库**必须转绿（证明标签闸不是无条件红）
    io.open(os.path.join(ddb, "termdb.yaml"), "w", encoding="utf-8",
            newline="\n").write(BAD_TERMDB)
    rc_dn = run_audit(sd)
    _ddn = os.path.join(sd.out_dir, "SUMMARY.txt")
    t_dn = io.open(_ddn, encoding="utf-8").read() if os.path.isfile(_ddn) else ""
    _t1.append(_say("k4_neg_control_identical_shape_with_a_valid_db_passes",
                    rc_dn == 0 and re.search(
                        r"\d+\s+lang_coverage\s+PASS[^\n]*exit_reason=MISSING_ARG", t_dn) is not None,
                    "rc=%s" % rc_dn))
    # K7 假对照（先测只读档不写盘）：goodtl 夹具此刻**没有**项目侧桥表
    lm_dst = os.path.join(proj3, "AGENTS", "docs", "lang_map.json")
    sk_lm = os.path.join(SKILLS, "vn-termdb", "scripts", "lang_map.json")
    _t1.append(_say("k7_readonly_run_never_writes_the_bridge_table",
                    not os.path.isfile(lm_dst), lm_dst))
    sw = argparse.Namespace(**vars(sc))
    sw.allow_write = True
    sw.out_dir = os.path.join(tmp, "selftest_out_derive")
    os.makedirs(sw.out_dir, exist_ok=True)
    rc_w = run_audit(sw)
    _wd = os.path.join(sw.out_dir, "SUMMARY.txt")
    t_w = io.open(_wd, encoding="utf-8").read() if os.path.isfile(_wd) else ""
    ident = (os.path.isfile(lm_dst) and os.path.isfile(sk_lm)
             and io.open(lm_dst, "rb").read() == io.open(sk_lm, "rb").read())
    _t1.append(_say("k7_allow_write_derives_the_bridge_table_byte_identical",
                    rc_w == 0 and ident and "derived-from-skill" in t_w,
                    "rc=%s identical=%s" % (rc_w, ident)))
    # 派生件必须**被消费**：下一轮只读跑法应命中项目侧落点（而不是继续 skill default）
    sv = argparse.Namespace(**vars(sc))
    sv.out_dir = os.path.join(tmp, "selftest_out_consumed")
    os.makedirs(sv.out_dir, exist_ok=True)
    rc_v = run_audit(sv)
    _vd = os.path.join(sv.out_dir, "SUMMARY.txt")
    t_v = io.open(_vd, encoding="utf-8").read() if os.path.isfile(_vd) else ""
    _t1.append(_say("k7_derived_copy_is_consumed_by_the_next_readonly_run",
                    rc_v == 0 and re.search(
                        r"lang_coverage\s+PASS[^\n]*lang_map=AGENTS/docs/lang_map\.json", t_v) is not None,
                    "rc=%s" % rc_v))
    # 项目侧已有桥表（哪怕内容与技能侧不同）时：本入口**只用它、不派生也不覆盖**（K7 只补生产者，
    # 不拿出厂口径去顶掉项目口径）。这里把"不覆盖 + 不 attempted"钉住：字节不变、state=project。
    io.open(lm_dst, "w", encoding="utf-8").write(u'{"langs": {"xx": "xx_XX"}}')
    sz = argparse.Namespace(**vars(sc))
    sz.allow_write = True
    sz.out_dir = os.path.join(tmp, "selftest_out_projectwins")
    os.makedirs(sz.out_dir, exist_ok=True)
    rc_z = run_audit(sz)
    _zp = os.path.join(sz.out_dir, "SUMMARY.txt")
    t_z = io.open(_zp, encoding="utf-8").read() if os.path.isfile(_zp) else ""
    _t1.append(_say("k7_existing_project_table_is_used_verbatim_and_never_overwritten",
                    rc_z == 1 and "lang_map_state=project" in t_z
                    and io.open(lm_dst, encoding="utf-8").read() == u'{"langs": {"xx": "xx_XX"}}',
                    "rc=%s" % rc_z))
    os.remove(lm_dst)   # 还原，免得后面的夹具被我的派生件影响

    # ---- K4-R5（2026-10-08）：本入口自己的标签通道自证 ----
    # subprocess 现跑本文件制造病因（**不动 rc**，只看 stdout 末尾那一行）；夹具全在临时区。
    r5tmp = tempfile.mkdtemp(prefix="aa_k4r5_")
    me5 = os.path.abspath(__file__)

    def _r5env():
        e = dict(os.environ)
        e["PYTHONIOENCODING"] = "utf-8"          # 子进程输出一律 utf-8，别靠控制台代码页
        return e

    def _r5(argv, timeout=600):
        try:
            r = subprocess.run([PY, me5] + list(argv), shell=False,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               env=_r5env(), timeout=timeout)
        except Exception as exc:                                    # noqa: BLE001
            return None, 0, [], "[audit_all] failed to run: %s" % (exc,)
        out = r.stdout.decode("utf-8", "replace")
        n, toks = parse_exit_reason(out)
        return r.returncode, n, toks, out

    _good_argv = ["--project", proj3, "--termdb", os.path.join(dbdir3, "termdb.yaml"),
                  "--langs", "en_US", "--only", "lang_coverage",
                  "--out-dir", os.path.join(r5tmp, "o_good")]
    _r5_cases = [
        ("usage_error_unknown_flag", ["--no-such-flag"], AA_USAGE_ERROR),
        ("outdir_missing", ["--project", r5tmp], AA_OUTDIR_MISSING),
        ("project_root_absent", ["--project", os.path.join(r5tmp, "no_such_root"),
                                 "--out-dir", os.path.join(r5tmp, "o1")], AA_PROJECT_MISSING),
        ("langs_none", ["--project", proj3, "--langs", "de_DE",
                        "--out-dir", os.path.join(r5tmp, "o2")], AA_LANGS_NONE),
        ("outdir_pollution_into_skills_tree", ["--project", proj3, "--out-dir", SKILLS],
         AA_OUTDIR_POLLUTION),
    ]
    _r5_seen = {}
    for _nm, _argv, _tok_exp in _r5_cases:
        _rc, _n, _toks, _out = _r5(_argv)
        _r5_seen[_nm] = (_rc, _n, _toks)
        _t1.append(_say("aa_r5_%s" % _nm,
                        _rc == 2 and _n == 1 and _toks == [_tok_exp],
                        "rc=%s lines=%s token=%s want=%s" % (
                            _rc, _n, "+".join(_toks) or "NONE", _tok_exp)))
    # 假对照（核心）：上面五条**全是 rc=2**（CE-6 实测同码），标签必须给出五个**互不相同**的
    # 病因名。同码不同病 -> 不同 token，这才叫分流；谁把 token 退化成 rc 的复读，这条立刻红。
    _r5_toks = sorted(set(v[2][0] for v in _r5_seen.values() if v[0] == 2 and v[2]))
    _t1.append(_say("aa_r5_five_causes_same_rc2_five_different_tokens",
                    len(_r5_toks) == len(_r5_cases) == len(_r5_seen),
                    ",".join(_r5_toks)))
    _t1.append(_say("aa_r5_exactly_one_label_line_per_round",
                    all(v[1] == 1 for v in _r5_seen.values()) and len(_r5_seen) == len(_r5_cases),
                    "lines=%s" % sorted(set(v[1] for v in _r5_seen.values()))))
    # 绿档假对照：真跑完的一轮必须点名 OK，不许拿错误 token 冒充绿、也不许多打第二行。
    _rcg, _ng, _toksg, _outg = _r5(_good_argv)
    _t1.append(_say("aa_r5_a_full_round_still_names_its_verdict_ok",
                    _rcg == 0 and _ng == 1 and _toksg == [AA_OK],
                    "rc=%s lines=%s token=%s" % (_rcg, _ng, "+".join(_toksg) or "NONE")))
    # REGISTRY_BAD：同一副好夹具只加一个坏登记表 -> rc 不变、token 里多一枚**附加**信号，
    # 且主病因仍在前（附加不参与 rc，所以不可能把真错误挤成静默）。
    _bad_reg = os.path.join(r5tmp, "adjudicated_bad.json")
    io.open(_bad_reg, "w", encoding="utf-8", newline="\n").write(u'{"adjudicated": [1, 2]}')
    _rcb, _nb, _toksb, _outb = _r5(_good_argv + ["--adjudicated", _bad_reg])
    _t1.append(_say("aa_r5_registry_bad_is_a_visible_extra_token",
                    _nb == 1 and _rcb == _rcg and AA_REGISTRY_BAD in _toksb
                    and _toksb[0] != AA_REGISTRY_BAD and u"[REGISTRY]" in _outb,
                    "rc=%s/%s tokens=%s" % (_rcb, _rcg, "+".join(_toksb) or "NONE")))
    _t1.append(_say("aa_r5_clean_registry_carries_no_extra_token",
                    AA_REGISTRY_BAD not in _toksg, "+".join(_toksg) or "NONE"))
    # 枚举双向对账：docstring 的 AA_TOKENS 段必须与代码里的枚举一字不差地互相覆盖。
    _src5 = io.open(me5, encoding="utf-8").read()
    _a5 = _src5.find(AA_TOKEN_DOC_ANCHOR)
    _b5 = _src5.find(AA_TOKEN_DOC_END)
    _doc_toks = set()
    if _a5 >= 0 and _b5 > _a5:
        for _ln in _src5[_a5:_b5].splitlines():
            _m5 = re.match(r"^\s+([A-Z][A-Z_0-9]{1,})\s", _ln)
            if _m5:
                _doc_toks.add(_m5.group(1))
    _code_toks = set(AA_KNOWN_REASONS)
    _t1.append(_say("aa_r5_token_enum_matches_docstring_both_ways",
                    _a5 >= 0 and _b5 > _a5 and _doc_toks == _code_toks
                    and AA_UNMAPPED_PSEUDO in _src5[_a5:_b5],
                    "doc=%d code=%d diff=%s" % (len(_doc_toks), len(_code_toks),
                                                ",".join(sorted(_doc_toks ^ _code_toks)) or "-")))
    # rc=2 不许有兜底名；没点名的 rc=2 必须以 UNMAPPED_RC2 自曝（自身缺陷可见）。
    _saved5 = (AA_STATE["primary"], list(AA_STATE["extra"]))
    aa_reset_reasons()
    _unmapped2 = aa_exit_reason(2)
    _named1 = aa_exit_reason(1)
    AA_STATE["primary"], AA_STATE["extra"] = _saved5[0], _saved5[1]
    _t1.append(_say("aa_r5_unnamed_rc2_is_visible_self_defect",
                    2 not in AA_RC_DEFAULT_REASON and _unmapped2 == "UNMAPPED_RC2"
                    and _named1 == AA_STEP_FAIL,
                    "rc2=%s rc1=%s" % (_unmapped2, _named1)))
    # 契约守卫自证：多打一行（printed=2）必须把本来为 0 的一轮判成非 0，而本来非 0 的保持原码。
    # 只走拆出来的纯函数——不在本轮输出里真的多印一行（否则自证本身会破坏它要证的契约）。
    _p_save = AA_STATE["printed"]
    AA_STATE["printed"] = 2
    _dbl0 = aa_guard_single_label(0)
    _dbl2 = aa_guard_single_label(2)
    AA_STATE["printed"] = _p_save
    _t1.append(_say("aa_r5_extra_label_line_forces_nonzero",
                    _dbl0 != 0 and _dbl2 == 2, "rc(0->%s) rc(2->%s)" % (_dbl0, _dbl2)))
    shutil.rmtree(r5tmp, ignore_errors=True)

    # ---- R9（CI-终版认证I H-I3）：空骨架 + 同轮译文 -> 两处黄灯，且都不 FAIL ----
    print("  --- R9 empty-skeleton escalation (WARN only, never a new FAIL) ---")
    _r9res = {}
    for _tag, _mk_tl in (("with_tl", True), ("no_tl", False)):
        for _kind in ("empty", "filled"):
            _p = os.path.join(tmp, "r9_%s_%s" % (_tag, _kind))
            _td = os.path.join(_p, "AGENTS", "renpy-translation")
            _od = os.path.join(_p, "out")
            _tle = os.path.join(_p, "game", "tl", "en_US")
            for _d in (_td, _od, _tle):
                if not os.path.isdir(_d):
                    os.makedirs(_d)
            io.open(os.path.join(_td, "termdb.yaml"), "w", encoding="utf-8",
                    newline="\n").write(
                u"# 空骨架：注释 only，无条目\n" if _kind == "empty" else
                u"- id: aria\n  zh: 艾丽娅\n  type: character\n  status: locked\n"
                u"  forms:\n    en:\n      - text: Aria\n  log:\n    - 2026-01-01 建库\n")
            io.open(os.path.join(_tle, "script.rpy"), "w", encoding="utf-8",
                    newline="\n").write(
                u'translate english ch01:\n    old "你好，很高兴见到你。"\n'
                u'    new "Hello, nice to meet you."\n' if _mk_tl else
                u'# 只有源注释，没有译文\n')
            _c = Ctx(argparse.Namespace())
            _c.project, _c.out_dir, _c.game = _p, _od, os.path.join(_p, "game")
            _c.tl = os.path.join(_p, "game", "tl")
            _c.termdb = os.path.join(_td, "termdb.yaml")
            _c.termdb_level, _c.termdb_note = "standard", ""
            _c.punct_registry = None
            _c.trust = {"mech": True, "punct": True}
            _r9res[(_tag, _kind)] = (step_termdb_check(_c), step_punct_guard(_c), _c)

    def _r9st(_k, _i):
        return _r9res[_k][_i]["status"]

    _t1.append(_say("r9_empty_db_with_tl_marks_termdb_check_warn",
                    _r9st(("with_tl", "empty"), 0) == WARN,
                    str(_r9st(("with_tl", "empty"), 0))))
    _t1.append(_say("r9_empty_db_with_tl_marks_punct_guard_warn",
                    _r9st(("with_tl", "empty"), 1) == WARN,
                    str(_r9st(("with_tl", "empty"), 1))))
    _t1.append(_say("r9_empty_db_without_tl_stays_pass__neg_control",
                    _r9st(("no_tl", "empty"), 0) == PASS
                    and _r9st(("no_tl", "empty"), 1) == PASS,
                    "%s/%s" % (_r9st(("no_tl", "empty"), 0), _r9st(("no_tl", "empty"), 1))))
    _t1.append(_say("r9_filled_db_with_tl_stays_pass__neg_control",
                    _r9st(("with_tl", "filled"), 0) == PASS
                    and _r9st(("with_tl", "filled"), 1) == PASS,
                    "%s/%s" % (_r9st(("with_tl", "filled"), 0),
                               _r9st(("with_tl", "filled"), 1))))
    _t1.append(_say("r9_escalation_never_adds_a_fail",
                    all(r["status"] != FAIL for _k in _r9res for r in _r9res[_k][2].results),
                    "四处升级只出黄灯：EMPTY 场景 0 个 FAIL"))
    _t1.append(_say("r9_warn_rows_carry_the_next_step",
                    all(u"termdb_init" in (_r9res[_k][0]["reason"]
                                           + _r9res[_k][1]["reason"])
                        or _r9res[_k][0]["status"] != WARN
                        or _r9res[_k][1]["status"] != WARN for _k in _r9res),
                    "SUMMARY 的 WARN 行都点名 termdb_init 录入／确认无术语库"))
    _t1.append(_say("r9_tl_evidence_proves_it_can_hit_here_too",
                    tl_translation_evidence(os.path.join(tmp, "r9_no_tl_empty",
                                                         "game", "tl")) == (0, 0)
                    and tl_translation_evidence(os.path.join(tmp, "r9_with_tl_empty",
                                                             "game", "tl")) == (1, 1),
                    "只有源注释=(0,0)／有真译文=(1,1)"))

    extra_ok = all(_t1)
    ok = (len(proved) == len(expect_fail) and nodb_ok and wl_missing and skip_ok
          and extra_ok)
    print("[selftest] RESULT: %s (%d/%d expected-fail steps proved, T1+C12/C5+K4/K7/K4-R5 "
          "assertions %d/%d)"
          % ("PASS" if ok else "FAIL", len(proved), len(expect_fail),
             sum(1 for x in _t1 if x), len(_t1)))
    aa_name_primary(AA_SELFTEST_PASS if ok else AA_SELFTEST_FAIL, force=True)
    if not args.selftest_dir and os.path.isdir(tmp):
        shutil.rmtree(tmp, ignore_errors=True)
    return 0 if ok else 1


# --------------------------------------------------------------------------- #
# orchestration
# --------------------------------------------------------------------------- #
def run_audit(args):
    aa_reset_reasons()
    ctx = Ctx(args)
    # C5（R2 实测）：缺 --out-dir 时旧代码静默落 <cwd>/_audit_out，rc 不变、零警告、
    # 无落点校验。这里在**建目录之前**拦住：一个文件都不许落，报错点名缺的参数。
    if not getattr(args, "out_dir", None):
        print("[MISSING] audit_all 必须显式给 --out-dir（本轮零写盘，什么都没建）。")
        print("          例：python audit_all.py --project <项目根> "
              "--out-dir <项目根>/AGENTS/artifacts/audit")
        print("          旧行为（已废除）：静默写 %s 且 rc 不变、无落点校验（R2 C5）。退出码 2。"
              % os.path.abspath(os.path.join(os.getcwd(), "_audit_out")))
        aa_name_primary(AA_OUTDIR_MISSING)
        return 2
    ctx.out_dir = os.path.abspath(args.out_dir)
    if is_under(SKILLS, ctx.out_dir):
        print("[POLLUTION] --out-dir 落在技能目录树内：%s" % ctx.out_dir)
        print("          审计产物属于项目（惯例 <项目根>/AGENTS/artifacts/audit），绝不写回 %s。"
              "退出码 2。" % SKILLS)
        aa_name_primary(AA_OUTDIR_POLLUTION)
        return 2
    os.makedirs(ctx.out_dir, exist_ok=True)

    err = resolve_paths(ctx)
    if err:
        msg = "[audit_all] CONFIG ERROR: %s" % err
        print(msg)
        aa_name_primary(aa_classify_config(err))
        ctx.detail("detail_config_error.txt", msg)
        return 2

    # load the adjudicated registry (never crashes if absent -> 0 adjudicated)
    load_adjudicated(ctx)
    # read the previous run's SUMMARY.json for the run-to-run diff (before we
    # overwrite it). --baseline overrides; default = existing SUMMARY.json in out_dir.
    base_path = getattr(args, "baseline", None) or os.path.join(ctx.out_dir, "SUMMARY.json")
    if base_path and os.path.isfile(base_path):
        try:
            with io.open(base_path, encoding="utf-8") as f:
                ctx.baseline_digest = build_digest(json.load(f))
            ctx.baseline_path = base_path
        except Exception:                                        # noqa: BLE001
            ctx.baseline_digest = None

    only = set(x.strip() for x in (args.only or "").split(",") if x.strip())
    skip = set(x.strip() for x in (args.skip or "").split(",") if x.strip())

    started = time.time()
    for step in STEP_ORDER:
        if only and step not in only:
            if step in UNBYPASSABLE:
                print("[audit_all] %s runs anyway: it is an UNBYPASSABLE gate "
                      "(--only narrows the report, it does not remove the gate). "
                      "To exclude it on purpose: --skip %s (that leaves an honest "
                      "SKIP row)." % (step, step))
            else:
                continue
        if step in skip:
            ctx.record(step, SKIP, reason="excluded by --skip")
            continue
        fn = STEP_FN[step]
        try:
            rec = fn(ctx)
        except Exception as exc:                                # noqa: BLE001
            rec = ctx.record(step, FAIL, {}, "step raised: %s" % exc)
        if args.fail_fast and rec and rec["status"] == FAIL:
            remaining = STEP_ORDER[STEP_ORDER.index(step) + 1:]
            for r in remaining:
                if only and r not in only:
                    continue
                ctx.record(r, SKIP, reason="not run: --fail-fast tripped at %s" % step)
            break

    elapsed_ms = int((time.time() - started) * 1000)

    # --- coverage self-proof: aggregate the deepest scan's file/line counts ---
    cov = {"files": 0, "lines": 0}
    skip_reasons = []
    for rec in ctx.results:
        c = rec.get("counts") or {}
        if rec["step"] == "mech_lang":
            cov["files"] = c.get("files", 0) or cov["files"]
            cov["lines"] = c.get("lines", 0) or cov["lines"]
        if rec["status"] == SKIP and rec.get("reason"):
            skip_reasons.append("%s:%s" % (rec["step"], rec["reason"][:36]))
    cov["skip_reasons"] = "; ".join(skip_reasons)
    ctx.coverage = cov

    # --- run-to-run diff (digest computed independently of render's tally) ---
    tally_pre = {}
    for rec in ctx.results:
        tally_pre[rec["status"]] = tally_pre.get(rec["status"], 0) + 1
    cur_digest = build_digest({"steps": ctx.results, "tally": tally_pre})
    ctx.diff = diff_digest(cur_digest, ctx.baseline_digest)

    summary, (n_pass, n_fail, n_skip, n_warn, n_adj) = render_summary(ctx, elapsed_ms)
    summary_path = os.path.join(ctx.out_dir, "SUMMARY.txt")
    with io.open(summary_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(summary + "\n")
    sb = os.path.getsize(summary_path)
    summary = summary.replace("summary=0 bytes", "summary=%d bytes" % sb)
    with io.open(summary_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(summary + "\n")

    payload = {
        "project": ctx.project, "langs_sel": ctx.langs_sel, "langs_skip": ctx.langs_skip,
        "elapsed_ms": elapsed_ms, "summary_bytes": sb, "detail_bytes": ctx.detail_bytes,
        "skip_events": ctx.skip_count, "trust": ctx.trust,
        "adjudicated_registry": {
            "source": ctx.adjudicated.get("source"), "path": ctx.adjudicated.get("path"),
            "mech_entries": ctx.adjudicated.get("mech_n"), "font_entries": ctx.adjudicated.get("font_n"),
            "matched_findings": len(ctx.adj_hits), "new_findings": ctx.new_findings,
        },
        "crosscheck": ctx.crosscheck,
        "coverage": ctx.coverage,
        "diff_vs_baseline": ctx.diff,
        "baseline_path": ctx.baseline_path,
        "steps": ctx.results,
        "tally": {"PASS": n_pass, "WARN": n_warn, "ADJUDICATED": n_adj,
                  "FAIL": n_fail, "SKIP": n_skip},
    }
    with io.open(os.path.join(ctx.out_dir, "SUMMARY.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)

    if not args.quiet:
        sys.stdout.write(summary + "\n")
    else:
        sys.stdout.write(summary_path + "\n")
    rc = compute_exit(ctx, n_fail)
    # 终局判定覆盖式命名：rc 一个数都不改，只是给它一个能分流的名字。
    aa_name_primary({3: AA_PREFLIGHT_FAIL, 1: AA_STEP_FAIL}.get(rc, AA_OK), force=True)
    return rc


def build_argparser():
    ap = argparse.ArgumentParser(
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Unified read-only localization-audit entry (one call, one summary).",
        epilog=("标点制式归一（写动作）不走本只读审计链。正确第一条命令：\n"
                "  普通行本族省略号形归一  -> renpy-vn-translation/scripts/punct_native.py --tl <game>/tl --lang all --dry --registry <项目>/AGENTS/docs/punct_registry.json\n"
                "  沉默行节拍映射/引号配对 -> vn-localization-audit/scripts/punct_normalize.py --tl <game>/tl --lang <语> --mode ellipsis|quotes [--registry <json> --apply]\n"
                "两者分工不同、不可混用；punct_normalize 无 --registry 或未登记语言的 --apply 一律拒绝落盘（非 0 退出）。"))
    ap.add_argument("--project", help="project root containing game/ (auto-detected from cwd if omitted)")
    ap.add_argument("--game", help="game dir (default <project>/game)")
    ap.add_argument("--tl", help="tl dir (default <game>/tl)")
    ap.add_argument("--agents", help="profile review-identities dir forwarded to consistency_check "
                                     "(default: auto-probe the portable profile; register-root stubs are skipped)")
    ap.add_argument("--termdb", help="termdb.yaml or dir (auto-probed under <project>/AGENTS/docs)")
    ap.add_argument("--whitelist", help="existing whitelist.json for mech_lang terms "
                                             "(auto-probed project-locally only; no skill-dir "
                                             "fallback, absence is reported as [MISSING])")
    ap.add_argument("--block-exempt", dest="block_exempt", help="block_exemptions.json for content_match (auto-probed)")
    ap.add_argument("--adjudicated", help="adjudicated-items registry json (default: the 'adjudicated' key inside block_exemptions.json; absent -> 0 adjudicated, never crashes)")
    ap.add_argument("--baseline", help="previous SUMMARY.json to diff against (default: existing SUMMARY.json in --out-dir; first run -> no baseline)")
    ap.add_argument("--fingerprints", help="fingerprints json for mech_lang (optional)")
    ap.add_argument("--codepoints", help="extra codepoints for mech_lang, e.g. U+FF1F,U+00A0,U+202F")
    ap.add_argument("--protected-lines", dest="protected_lines",
                    help="renpy_protected_lines.json (M10 fact-source; auto-probed under <project>/AGENTS/docs). Its real consumer is mech_lang --protected-lines.")
    ap.add_argument("--punct-registry", dest="punct_registry",
                    help="punct_registry.json (M20 wiring_check audited registry; auto-probed under <project>/AGENTS/docs)")
    ap.add_argument("--exempt-string", dest="exempt_string", action="append", default=[],
                    help="exact string to exempt (repeatable; passthrough to mech_scan/mech_lang)")
    ap.add_argument("--require-locked", dest="require_locked", action="store_true",
                    help="turn the punct_registry readiness verdict into a hard FAIL: every "
                         "[NOT LOCKED] slot (制式未拍板) fails the punct_guard step instead of "
                         "only being counted in SUMMARY. Default OFF (未拍板是常态，不是事故)。")
    ap.add_argument("--exempt-cjk", dest="exempt_cjk", help="langs exempt from CJK-residue check (passthrough)")
    ap.add_argument("--langs", help="only these languages (comma-separated)")
    ap.add_argument("--skip-langs", dest="skip_langs", help="exclude these languages (e.g. suspended)")
    ap.add_argument("--scripts-dir", dest="scripts_dir", default="scripts",
                    help="source chapter dir name for content_match (default scripts)")
    ap.add_argument("--out-dir", dest="out_dir", required=False,
                    help="REQUIRED in effect: where SUMMARY + detail files go. There is no "
                         "default on purpose (R2 C5) -- omitting it prints [MISSING] and exits 2 "
                         "instead of silently writing <cwd>/_audit_out.")
    ap.add_argument("--lang-map", dest="lang_map",
                    help="project-side short-code -> game/tl dir bridge json, forwarded to "
                         "gen_whitelist by the lang_coverage step (else auto-probed at "
                         "<project>/AGENTS/docs/lang_map.json, then the skill's own table). "
                         "That project-side file now HAS a producer (K7): with --allow-write "
                         "the lang_coverage step derives it byte-for-byte via "
                         "gen_whitelist.py --emit-lang-map; read-only runs print that exact "
                         "command instead of writing it.")
    ap.add_argument("--only", help="only run these step ids (comma-separated)")
    ap.add_argument("--skip", help="skip these step ids (comma-separated)")
    ap.add_argument("--fail-fast", dest="fail_fast", action="store_true", help="stop at first FAIL")
    ap.add_argument("--allow-write", dest="allow_write", action="store_true",
                    help="enable WRITE-gated step: regenerate whitelist.json/badforms.json")
    ap.add_argument("--allow-game-write", dest="allow_game_write", action="store_true",
                    help="enable GAME-WRITE step verify_gate (deletes/recompiles .rpyc, launches game)")
    ap.add_argument("--selftest", action="store_true", help="prove the chain can FAIL on a crafted bad fixture")
    ap.add_argument("--selftest-dir", dest="selftest_dir", help="where to build the selftest fixture (default system temp)")
    ap.add_argument("--quiet", action="store_true", help="print only the summary file path")
    return ap


def main():
    u"""K4-R5：CLI 唯一出口。三条路径（正常返回 / argparse SystemExit / 崩溃）一律过
    aa_finish()，所以"整轮恰好一行 EXIT_REASON"是**结构保证**，不是约定。
    rc 语义一个数都没动：SystemExit 原码透出、崩溃仍 rc=1、正常仍 compute_exit 的值。"""
    aa_reset_reasons()
    try:
        try:
            ap = build_argparser()
            args = ap.parse_args()
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 2)
            aa_name_primary(AA_HELP_ONLY if code == 0 else AA_USAGE_ERROR)
            return aa_finish(code)
        if args.selftest:
            return aa_finish(run_selftest(args))
        return aa_finish(run_audit(args))
    except SystemExit as exc:                                    # 链路里有人直接 sys.exit()
        code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
        return aa_finish(code)
    except BaseException:                                        # noqa: BLE001
        traceback.print_exc()
        sys.stdout.write(u"[CRASH] audit_all 本轮未捕获异常 -> rc=1"
                         u"（与改动前一致，标签只多"
                         u"不减）。\n")
        aa_name_primary(AA_CRASH, force=True)
        return aa_finish(1)


if __name__ == "__main__":
    sys.exit(main())
