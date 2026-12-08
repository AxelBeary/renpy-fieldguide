#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
gen_whitelist.py —— 从 YAML 术语库生成扫描白名单与错字警报名单（vn-termdb 技能）

产出（真写盘必须显式 --out-dir 落**项目本地**，每次全量覆盖，不存在陈旧名单）：
  1. whitelist.json  豁免名单：全部合法词形（forms + inflections），按语言分组，
                     每条带 status；pending 条目仅"豁免扫描"，不得作为修正依据。
  2. badforms.json   错字警报名单：已拍板错字，配合 --scan 做防回退扫描。

用法：
  python gen_whitelist.py --db <termdb.yaml|目录> --out-dir <项目>/AGENTS/scripts/renpy-translation/tools/out
  python gen_whitelist.py --db <...> --out-dir <...> --scan <译文目录>   生成后顺手防回退
  python gen_whitelist.py --db <...> --dry --scan <译文目录>            只要结论，零写盘
  python gen_whitelist.py --emit-lang-map <项目>/AGENTS/docs/lang_map.json   派生桥表（K7 生产者）
  python gen_whitelist.py --selftest                                    坏样本自检（能报错才算数）

落盘纪律（2026-10-05 C 项）：whitelist.json/badforms.json 属**项目本地**产物。真写盘必须显式
--out-dir：漏了即 [MISSING] rc=3，指向技能目录（全机共享）即 [POLLUTION] rc=3——以前默认写
scripts/out/，别项目的 128 KB 名单就是这么留在全机技能库里并被 audit_all 回退读到的。
只读档：加 --dry（别名 --scan-only）——名单只留在内存做统计与命中报告，
不落盘任何文件（连输出目录都不创建），可安全并发跑。

退出码分流（2026-10-05 T1 施工批 / R2 卡点 C1·C2：以前"崩溃"与"扫出命中"同为 rc=1，
新人无法用 rc 分流，且崩在写盘之后不留任何 [PARTIAL] 痕迹）：
  0  名单产出完整、--scan 真跑完且零命中、tl 语言目录全部被桥表覆盖。
  1  --scan **真跑完了**且有错字命中（内容问题，产物完整）。
  2  argparse 用法错误（未知选项 / 选项缺值）。本工具**自己**不再发 2：缺 --db 走 rc=3 +
     DB_ARG_MISSING（K4 前它靠 argparse 的 2，与未知选项同码无从区分）。
  3  前提不成立：--out-dir 缺失（[MISSING]）/ 指向技能目录（[POLLUTION]）/ 有未覆盖的 tl 语言
     目录（NOT COVERED）/ 术语库读不到或顶层非列表 / 桥表文件不在 / --scan 目录不在。
     后四类是 2026-10-07 K4 **归位**：它们过去用 sys.exit(中文串) 退出，实际 rc=1，与新人
     「真命中 1 处」同号，上游（audit_all.step_lang_coverage 判 rc in {0,1} -> PASS）就这么把
     「库都没读到」放成了绿。归位只增不减：rc=1 从此**只**表示 --scan 真跑完且有错字命中。
  4  工具中途异常中止（[CRASH] + [PARTIAL]）：打印**已完成 / 未完成清单**，并在 --out-dir
     落 PARTIAL.json 标记（下一轮跑完整自删）。4 与 1 严格分开，崩溃绝不再冒充"命中"。
命中行路径一律**相对 --scan 根**（报告头打印扫描根绝对路径），不再对 cwd 做
os.path.relpath(path)——那正是 cwd 与目标不同盘时 ValueError 崩溃的根因。

卡点 K4（2026-10-07）——**分流看标签，不看 rc**（选方案 b，理由三条，都在下面）：
  每次运行都**恰好打一行**纯 ASCII 机读标签（含拒绝执行与崩溃两轮）：

      EXIT_REASON=<TOKEN>[+<TOKEN>...]

  token 全集：OK / SCAN_HITS / MISSING_ARG / POLLUTION / NOT_COVERED / CRASH / USAGE_ERROR /
  DB_ARG_MISSING / DB_MISSING / DB_FORMAT / LANG_MAP_MISSING / SCAN_DIR_MISSING /
  EMIT_DERIVED / EMIT_ALREADY / EMIT_CONFLICT / EMIT_BUILTIN_FALLBACK；
  以及 UNMAPPED_RC<code>（走到了没人登记出口的码值 -> 本身就是告警）。
  为什么**不**选方案 a（给「缺参数」发一个新 rc 值）：
    1. audit_all.step_lang_coverage 正是以 --dry --scan **不带 --out-dir** 调用本工具的，它的
       断言链是 rc in {0,1} -> PASS、rc==3 -> FAIL、rc in {None,4} -> FAIL、其余 -> unexpected
       code -> FAIL。新发一个 rc 只有两条路：让这条合法调用恒红（误伤），或让消费方加
       「2 不算错」白名单（＝放宽判定，硬约束禁止）。而 --dry 全程零写盘，用退出码惩罚一个
       合法用法本身就不对。
    2. rc 是唯一粗粒度通道，动它必然牵动所有消费方；标签是**附加**通道，加它不改动任何既有
       判定，结构上不可能把真错误挤成静默——同批还把四类冒充 rc=1 的真错误归位到 rc=3+token。
    3. 标签能 fail-closed：未知 token、UNMAPPED_RC*、整行缺失一律按「不通过」处理；rc 分流做
       不到默认拒绝（任何新码对老消费方都是 unexpected，只能靠白名单放过）。
  消费方读法（first-run.md 3 同步）：grep ^EXIT_REASON= 取那一行按 token 分流，**不要**按 rc。
"""

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARTIAL_MARK = u"PARTIAL.json"

# --------------------------------------------------------------------------- #
# K4（2026-10-07）机读分流标签。EXIT_REASON=<TOKEN>[+TOKEN...]：整轮**恰好一行**、
# 纯 ASCII、打在输出末尾。rc 继续表示"粗粒度成败"，token 表示"到底是哪一类"。
# --------------------------------------------------------------------------- #
REASON_OK = u"OK"
REASON_SCAN_HITS = u"SCAN_HITS"
REASON_MISSING_ARG = u"MISSING_ARG"
REASON_POLLUTION = u"POLLUTION"
REASON_NOT_COVERED = u"NOT_COVERED"
REASON_CRASH = u"CRASH"
REASON_USAGE_ERROR = u"USAGE_ERROR"
REASON_DB_ARG_MISSING = u"DB_ARG_MISSING"
REASON_DB_MISSING = u"DB_MISSING"
REASON_DB_FORMAT = u"DB_FORMAT"
REASON_LANG_MAP_MISSING = u"LANG_MAP_MISSING"
REASON_SCAN_DIR_MISSING = u"SCAN_DIR_MISSING"
REASON_EMIT_DERIVED = u"EMIT_DERIVED"
REASON_EMIT_ALREADY = u"EMIT_ALREADY"
REASON_EMIT_CONFLICT = u"EMIT_CONFLICT"
REASON_EMIT_BUILTIN = u"EMIT_BUILTIN_FALLBACK"

# rc -> 兜底 token（仅在没有任何代码点名 token 时用）。rc=3 故意**不配**兜底：3 的七种含义必须
# 由代码点名，漏点名一次就退化成 UNMAPPED_RC3（fail-closed 告警），而不是有个含糊的名字。
RC_DEFAULT_REASON = {0: REASON_OK, 1: REASON_SCAN_HITS, 2: REASON_USAGE_ERROR,
                     4: REASON_CRASH}

REASONS = []


def add_reason(token):
    u"""登记一条机读分流 token（去重、保序）。"""
    if token and token not in REASONS:
        REASONS.append(token)


def exit_reason(rc):
    u"""本轮 token 串。一个都没登记 -> 用 rc 兜底；兜底也没有 -> UNMAPPED_RC<code>。"""
    toks = list(REASONS)
    if not toks:
        d = RC_DEFAULT_REASON.get(rc)
        return d if d else u"UNMAPPED_RC%s" % rc
    if rc == 4 and REASON_CRASH not in toks:
        toks.append(REASON_CRASH)
    return u"+".join(toks)


# K4-R5（2026-10-08）只读档的"绿而不落地"自报行。--dry 缺 --out-dir 时 rc=0 是**设计**
# （只读档不占 rc，audit_all.lang_coverage 正靠这条契约调用它，改成非 0 会打断既有调用），
# 但对新人来说 rc=0 长得和"产物已生成"一模一样。故 rc 一个数都不改，只在结尾强制自报一句。
DRY_NOTICE = u"NOTICE: 本轮为 --dry，零写盘，产物未生成"
DRY_MODE = [False]


def print_exit_reason(rc):
    r"""打结尾行：--dry 档先自报"零写盘" NOTICE，再打机读标签（EXIT_REASON 仍是**最后一行**、
    仍整轮唯一，消费方按 ^EXIT_REASON=(\S+)$ 取，故必须纯 ASCII）。"""
    if DRY_MODE[0]:
        print(DRY_NOTICE)
    line = u"EXIT_REASON=%s" % exit_reason(rc)
    if not all(ord(c) < 128 for c in line):
        line = u"EXIT_REASON=%s" % (REASON_CRASH,)
    print(line)


def inside_skill_dir(path):
    u"""落点是否落在技能目录（全机共享）之内。只用 abspath+normcase，不做 relpath——
    跨盘 relpath 会 ValueError，而这里要的只是"别写回技能库"。"""
    p = os.path.normcase(os.path.abspath(path))
    s = os.path.normcase(SKILL_DIR)
    return p == s or p.startswith(s + os.sep)


def die(reason, rc, *lines):
    u"""前提不成立出口：先打点名行（人读），再登记 token（机读），再以 rc 退出。
    取代以前的 sys.exit(u"中文")——那会把真错误发成 rc=1，与"真命中"同号。"""
    for ln in lines:
        print(ln)
    add_reason(reason)
    sys.exit(rc)


class Progress(object):
    u"""本轮计划阶段 vs 已完成阶段。C2 的病根是"名单落地了、扫描根本没跑"却零痕迹，
    所以崩溃时必须点得出**哪一步真做完了、哪一步没跑到**，并把标记落盘。"""

    def __init__(self):
        self.plan = []
        self.done = []
        self.outdir = None

    def add(self, name):
        if name not in self.plan:
            self.plan.append(name)

    def finish(self, name):
        self.add(name)
        if name not in self.done:
            self.done.append(name)

    def pending(self):
        return [p for p in self.plan if p not in self.done]

    def report_partial(self, exc=None):
        print(u"[PARTIAL] 本轮没跑完：上面已产出的东西**不等于**全部结论。")
        for d in self.done:
            print(u"  已完成：%s" % d)
        for p in self.pending():
            print(u"  未完成：%s" % p)
        if exc is not None:
            print(u"  中止原因：%s: %s" % (type(exc).__name__, exc))

    def mark_partial(self, exc=None):
        self.report_partial(exc)
        if not self.outdir:
            return
        path = os.path.join(self.outdir, PARTIAL_MARK)
        try:
            if not os.path.isdir(self.outdir):
                os.makedirs(self.outdir)
            payload = {u"completed": self.done, u"incomplete": self.pending(),
                       u"error": None if exc is None
                       else u"%s: %s" % (type(exc).__name__, exc),
                       u"hint": u"此标记存在=上一轮 gen_whitelist 没跑完（名单虽已落地，"
                                u"防回退扫描/未覆盖判定可能压根没跑）；跑完整的一轮后自动删除。"}
            with io.open(path, "w", encoding="utf-8", newline="\n") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            print(u"  [PARTIAL] 未完成标记已落盘：%s" % path)
        except Exception as exc2:                                   # noqa: BLE001
            print(u"  [PARTIAL] 标记写盘失败（不改变崩溃结论）：%s" % exc2)

    def clear_partial_mark(self):
        if not self.outdir:
            return
        path = os.path.join(self.outdir, PARTIAL_MARK)
        if os.path.isfile(path):
            try:
                os.remove(path)
                print(u"  [PARTIAL] 上一轮的未完成标记已清除：%s" % path)
            except OSError as exc:                                  # noqa: BLE001
                print(u"  [PARTIAL] 标记清除失败（本轮已跑完，仅提示）：%s" % exc)


PROG = Progress()


def resolve_out_dir(arg, dry):
    """生成物必须落项目本地。技能目录是全机共享的，写进去就是跨项目污染：2026-10-02 那份
    source 指向另一个项目的 whitelist.json（128 KB）就是这么留在 scripts/out/ 的，而当时
    audit_all 的探针还会回退去读它，于是新项目拿着别项目的词形跑机械层、SUMMARY 照报
    whitelist=yes。真写盘一律显式 --out-dir；--dry 全程零写盘，故不要求。"""
    d = os.path.abspath(arg) if arg else None
    if d and inside_skill_dir(d):
        die(REASON_POLLUTION, 3,
            u"[POLLUTION] 拒绝把生成物写回技能目录（全机共享，跨项目互相污染）：%s" % d)
    if dry:
        if not d:
            # 卡点 9（CE-2 终态实测）：缺 --out-dir 在 --dry 档过去**一句不提**，而 rc=1 与
            # "真命中 1 处"同号——新人照 §3 分流表读就成了"命中里没有漏参这一说"。这里给显式
            # [MISSING] 标签（可 grep、可分流），并把 rc 语义写在紧邻的 [DRY] 行里。
            # 为什么**不动 rc**：audit_all.step_lang_coverage 正是以 `--dry --scan` 不带 --out-dir
            # 调本工具的，它只认 rc∈{0,1,3,4}，新增或改动退出码会把这一步判成 unexpected code；
            # 何况 --dry 确实零写盘，用退出码惩罚一个合法用法本身就是错的。标签化是既分流
            # 又不放宽任何判定的那一刀。
            print(u"[MISSING] 未指定 --out-dir（本轮 --dry 全程零写盘，所以只点名、不阻断）。")
            print(u"[DRY]     本档 rc 与缺参无关，只有两种含义：0=扫完无命中，1=有真命中"
                  u"（看「命中 N 处」与 badforms 计数）。去掉 --dry 真写盘时，缺 --out-dir 才是"
                  u" rc=3；命中再多也不会把 rc 抬到 3。")
            # K4：缺参数是**独立信号**——登记 token，不动 rc（理由见 docstring K4 段 ①②③）。
            # audit_all.step_lang_coverage 就长这样调，rc 一改它就得白名单化新码（=放宽判定）。
            add_reason(REASON_MISSING_ARG)
        return None
    if not d:
        die(REASON_MISSING_ARG, 3,
            u"[MISSING] 未指定 --out-dir：whitelist.json/badforms.json 是项目本地产物，"
            u"本工具不再默认写进技能目录。",
            u"  用法：python gen_whitelist.py --db <termdb.yaml> --out-dir %s"
            % u"<项目>/AGENTS/scripts/renpy-translation/tools/out")
    return d

# 拉丁/西里尔词形用词边界匹配（防 BSMA 误撞 BSMR 这类前缀包含）；
# 无空格文字（泰/日/中等）退化为子串匹配。
LATIN_CYRILLIC = re.compile(u"^[A-Za-z\u00c0-\u024f\u0400-\u04ff\u02bc\u2019'\"\u00ab\u00bb\u00a1\\- ]+$")


def load_yaml(path):
    import yaml
    with io.open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_db(db_path):
    entries = []
    if os.path.isdir(db_path):
        names = sorted(n for n in os.listdir(db_path)
                       if (n == "termdb.yaml" or n.startswith("termdb-"))
                       and n.endswith(".yaml"))
        if not names:
            die(REASON_DB_MISSING, 3,
                u"[MISSING] 目录里没有 termdb.yaml / termdb-*.yaml：%s" % db_path)
        for n in names:
            data = load_yaml(os.path.join(db_path, n))
            if data is None:
                continue  # 注释-only / 空骨架分片（termdb_init init 产物）：0 条，合法
            if not isinstance(data, list):
                die(REASON_DB_FORMAT, 3,
                    u"[MISSING] 术语库 %s 格式异常：顶层应为条目列表（读到 %s，名单无从生成）"
                    % (n, type(data).__name__))
            entries.extend(data)
    else:
        if not os.path.isfile(db_path):
            # K4 归位：库读不到是**前提不成立**，不是"命中"。过去 sys.exit(u"中文") -> rc=1，
            # 上游 rc∈{0,1}→PASS 就这样放过了一个根本没读到库的轮次。
            die(REASON_DB_MISSING, 3,
                u"[MISSING] 术语库不存在：%s" % db_path)
        data = load_yaml(db_path)
        if data is None:
            return []  # termdb_init init 的注释-only 空骨架：合法空库（与 check/punct_guard 同判）
        if not isinstance(data, list):
            die(REASON_DB_FORMAT, 3,
                u"[MISSING] 术语库格式异常：顶层应为条目列表（读到了 %s，名单无从生成）"
                % type(data).__name__)
        entries = data
    return entries


def build_lists(entries, langs_filter):
    langs = set()
    for e in entries:
        langs.update((e.get("forms") or {}).keys())
        langs.update((e.get("inflections") or {}).keys())
    if langs_filter:
        langs = set(langs_filter)
    langs = sorted(langs)
    whitelist = {lang: [] for lang in langs}
    badforms = {lang: [] for lang in langs}

    # Phase 1: collect active forms (non-deprecated) for whitelist
    # and build a set of (lang, text) for safe-to-flag check
    active_forms_set = set()  # (lang, text) pairs from non-deprecated entries
    deprecated_forms = []     # [(lang, text, eid, note)]

    for e in entries:
        eid, status = e.get("id"), e.get("status")
        # M5: skip deprecated entries from whitelist
        if status == "deprecated":
            for src in ("forms", "inflections"):
                for lang, fs in (e.get(src) or {}).items():
                    if lang not in langs:
                        continue
                    for f in fs:
                        text = f["text"] if isinstance(f, dict) else f
                        if text:
                            deprecated_forms.append((lang, text, eid,
                                                     e.get("note", "")))
            continue

        for src in ("forms", "inflections"):
            for lang, fs in (e.get(src) or {}).items():
                if lang not in langs:
                    continue
                for f in fs:
                    text = f["text"] if isinstance(f, dict) else f
                    if text:
                        active_forms_set.add((lang, text))
                    whitelist[lang].append({
                        "text": text,
                        "id": eid,
                        "status": status,
                        "kind": "inflection" if src == "inflections" else "form",
                        "scope": f.get("scope") if isinstance(f, dict) else None,
                    })
        for b in e.get("bad_forms") or []:
            lang = b.get("lang")
            if lang in langs and b.get("text"):
                badforms[lang].append({
                    "text": b["text"], "id": eid, "note": b.get("note"),
                })

    # Phase 2: deprecated forms -> badforms (only if safe)
    # Safety rule: a deprecated form is safe to flag as bad ONLY if the same
    # text does NOT appear in any active entry for that language.
    # Example: ko "honkaku" is safe (active ko uses Hangul);
    #          en "honkaku" is NOT safe (active en entry has same text).
    for lang, text, eid, note in deprecated_forms:
        if (lang, text) not in active_forms_set:
            badforms[lang].append({
                "text": text,
                "id": eid,
                "note": "deprecated form auto-flagged (not in active entries)",
            })

    return langs, whitelist, badforms


def write_json(name, payload, outdir):
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, name)
    with io.open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return path


# 术语库语言码 → Ren'Py tl 目录名。2026-09-18 收口批新增：
# 此前 scan_dir 把每个语言的坏形拿去扫**全部** tl 目录，拉丁/西里尔坏形靠字形差异侥幸不撞，
# 但一旦登记 CJK 坏形就必然跨语假阳性（`ja` 的坏形命中 zh_TW 文件，反之亦然）。
LANG_MAP_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lang_map.json")
# 2026-10-05 P2-4：桥表本体搬到 lang_map.json（24 码；2026-10-21 扩语批补 pl/uk/tr/cs/hu/fil/ptpt/nl/sv/fi）。
# 这里只留同内容的内置兜底；匹配一律**精确整名**，不再有任何前缀猜测。
LANG_DIR_BUILTIN = {
    "en": "en_US", "ru": "ru_RU", "th": "th_TH", "fr": "fr_FR",
    "es": "es_ES", "ko": "ko_KR", "pt": "pt_BR",
    "zhtw": "zh_TW", "ja": "ja_JP", "de": "de_DE",
    "it": "it_IT", "vi": "vi_VN", "id": "id_ID", "es419": "es_419",
    "pl": "pl_PL", "uk": "uk_UA", "tr": "tr_TR", "cs": "cs_CZ",
    "hu": "hu_HU", "fil": "fil_PH", "ptpt": "pt_PT", "nl": "nl_NL",
    "sv": "sv_SE", "fi": "fi_FI",
}


def load_lang_map(path=None):
    u"""短码 -> Ren'Py tl 目录名（locale 形）。缺省读技能自带 lang_map.json，可 --lang-map 注入。"""
    if path and not os.path.isfile(path):
        # K4 归位 + K7：桥表指不到是前提不成立（rc=3），并当场给出生产者命令。
        die(REASON_LANG_MAP_MISSING, 3,
            u"[MISSING] 语言码桥表不存在：%s" % path,
            u"  生产者（K7，从技能侧逐字节派生一份到项目侧落点）：python gen_whitelist.py "
            u"--emit-lang-map \"%s\"" % path)
    p = path or LANG_MAP_PATH
    if os.path.isfile(p):
        with io.open(p, encoding="utf-8") as f:
            mp = (json.load(f) or {}).get("langs")
        if isinstance(mp, dict) and mp:
            return mp
    return dict(LANG_DIR_BUILTIN)


LANG_DIR = load_lang_map()


def lang_of(relpath):
    """从相对 target 的路径推出该文件属哪个术语库语言码；推不出返回 None。"""
    head = relpath.replace("\\", "/").split("/")[0]
    for code, d in LANG_DIR.items():
        if head == d:
            return code
    return None


def is_translation_line(line):
    """只扫译文行。必须排除：
       ① `#` 源注释行——里面存的是**中文简体源文**，任何 CJK 坏形都必然命中；
       ② `old "..."` 行——同理，是源文槽；
       ③ `translate <lang> <bid>:` 块头——无文本。
       2026-09-18 收口批修正：此前不排除，首次登记 CJK 坏形即产生每语每块一条假阳性。"""
    s = line.strip()
    if not s:
        return False
    if s.startswith("#"):
        return False
    if s.startswith("translate "):
        return False
    if s.startswith("old "):
        return False
    return True


def tl_translation_evidence(target):
    u"""同轮译文证据（R9，CI-终版认证I H-I3）：target 下几个 rpy、几行真译文。

    口径与 is_translation_line 完全一致（注释行／old 源文槽／translate 块头都不算），
    再加一条：引号里为空（new ""）还没翻，不构成"译文在跑"的证据。所以这个数永远不会
    比扫描器自己更乐观——它只用来把"0 条却宣布已验证"升成可见警示，不参与任何判定。
    """
    n_files = n_lines = 0
    if not target or not os.path.isdir(target):
        return 0, 0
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
                        if not is_translation_line(line):
                            continue
                        _q = line.split(u'"')
                        if len(_q) < 3 or not _q[1].strip():
                            continue
                        _hit += 1
            except (IOError, OSError):
                continue
            if _hit:
                n_files += 1
                n_lines += _hit
    return n_files, n_lines


def scan_dir(target, badforms):
    hits, rpy_files = [], []
    skipped_nolang = []
    for root, _dirs, files in os.walk(target):
        if os.sep + "cache" in root or root.endswith(os.sep + "cache"):
            continue  # 跳过生成物
        for name in files:
            if name.endswith(".rpy"):
                rpy_files.append(os.path.join(root, name))
    for path in sorted(rpy_files):
        rel = os.path.relpath(path, target)
        lang = lang_of(rel)
        if lang is None:
            skipped_nolang.append(rel)
            continue                      # 不属任何已登记语言（如 tl/None/），跳过
        items = badforms.get(lang) or []
        if not items:
            continue
        with io.open(path, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        for item in items:
            text = item["text"]
            if LATIN_CYRILLIC.match(text):
                esc = re.escape(text).replace(r"\ ", r"\s+")
                # 词边界只加在词字符一侧：避免以标点收尾的词形漏检
                lead = r"\b" if re.match(r"\w", text[0]) else ""
                trail = r"\b" if re.match(r"\w", text[-1]) else ""
                pat = re.compile(lead + esc + trail)
            else:
                pat = re.compile(re.escape(text))
            for i, line in enumerate(lines, 1):
                if not is_translation_line(line):
                    continue
                if pat.search(line):
                    # C1：这里原来是 os.path.relpath(path)（相对 **cwd**），cwd 与目标不同盘
                    # 即 ValueError: path is on mount ... 崩溃。rel 在循环头已由
                    # os.path.relpath(path, target) 算出，同根恒可算，坐标也不再随 cwd 漂移。
                    hits.append((rel, i, lang, text, item["id"]))
    if skipped_nolang:
        print(u"  （跳过 %d 个不属任何已登记语言的文件，如 %s）"
              % (len(skipped_nolang), u", ".join(skipped_nolang[:3])))
    return hits, len(rpy_files)


def list_uncovered_dirs(target):
    """枚举 target 下真实存在、却不在 LANG_DIR 桥表里的 tl 语言目录。

    scan_dir 用 lang_of() 判定语言，推不出即整目录跳过；过去 --scan 对这类
    目录（如 pt_PT/it_IT/vi_VN/id_ID/es_419）静默返回"零命中"（静默假绿，
    与 punct_guard 同源）。本函数点名被整目录跳过的语言，供 --scan 非 0 告警。
    仅统计目录内确有 *.rpy 者，避免误报空/资源目录。
    """
    covered = set(LANG_DIR.values())
    ignore = {"None", "cache"}
    uncovered = []
    for name in sorted(os.listdir(target)):
        sub = os.path.join(target, name)
        if not os.path.isdir(sub):
            continue
        if name in covered or name in ignore:
            continue
        if name.startswith(".") or name.startswith("_"):
            continue
        if any(f.endswith(".rpy") for _r, _d, fs in os.walk(sub) for f in fs):
            uncovered.append(name)
    return uncovered

def emit_lang_map(dst):
    u"""K7 生产者：把技能侧 lang_map.json **逐字节**派生一份到项目侧落点。

    以前 --lang-map 有消费者（gen_whitelist/punct_guard/mech_lang/audit_all/
    punct_registry_init 五个入口）却没有任何一步生产它，文档只能写"人手写"。本函数把
    "人手"换成"一条命令"，并守住三条：① 只读拷贝，内容一律不加工；② 项目侧已有**不同**
    内容 -> [CONFLICT] rc=3 拒绝覆盖（项目口径优先，派生不许当部署）；③ 落点指进技能目录
    -> [POLLUTION] rc=3 且目标不创建。同内容重跑 -> [ALREADY] rc=0，一字节都不改（幂等）。
    """
    d = os.path.abspath(dst)
    if inside_skill_dir(d):
        die(REASON_POLLUTION, 3,
            u"[POLLUTION] --emit-lang-map 落点指进技能目录（全机共享）：%s" % d,
            u"  桥表本体就住在技能侧，派生副本属**项目本地**产物，写回技能库等于拿项目口径"
            u"覆盖出厂口径。落点改指 <项目>/AGENTS/docs/lang_map.json。")
    src = LANG_MAP_PATH
    if os.path.isfile(src):
        payload = io.open(src, "rb").read()
        src_note = u"逐字节拷贝技能侧桥表：%s" % src
    else:
        # 出厂件丢失也要能派生（否则新机器上手第一步就死），但必须**点名**源是内置表。
        payload = json.dumps({u"langs": LANG_DIR_BUILTIN}, ensure_ascii=False,
                             indent=2).encode("utf-8") + b"\n"
        src_note = u"技能侧 lang_map.json 缺失，本轮用**内置兜底**合成（24 码）：%s" % src
        add_reason(REASON_EMIT_BUILTIN)
        print(u"[!] 出厂桥表文件不在（%s）：这是技能安装残缺，请一并修，本轮先用内置表派生。"
              % src)
    if os.path.isfile(d):
        cur = io.open(d, "rb").read()
        if cur == payload:
            add_reason(REASON_EMIT_ALREADY)
            print(u"[ALREADY] 项目侧桥表已与技能侧一致，未改一字节：%s" % d)
            return 0
        die(REASON_EMIT_CONFLICT, 3,
            u"[CONFLICT] 项目侧桥表已存在且内容**与技能侧不同**，派生不覆盖：%s" % d,
            u"  技能侧：%d B  |  项目侧：%d B" % (len(payload), len(cur)),
            u"  要么项目侧确有自定义口径（那就保持现状，别派生），要么它脏了（人工核对后删掉"
            u"再跑同一条命令）。")
    parent = os.path.dirname(d)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent)
    with io.open(d, "wb") as f:
        f.write(payload)
    add_reason(REASON_EMIT_DERIVED)
    print(u"[DERIVED] %s" % src_note)
    print(u"[DERIVED] 项目侧桥表已落地：%s（%d B，只读拷贝，不做任何加工）" % (d, len(payload)))
    return 0


def main():
    ap = argparse.ArgumentParser(description=u"从术语库生成扫描白名单与错字警报名单")
    ap.add_argument("--db", help=u"termdb.yaml 路径或拆库目录（--emit-lang-map 单跑时不需要）")
    ap.add_argument("--out-dir", dest="out_dir",
                    help=u"生成物输出目录（项目本地；真写盘必填，指向技能目录一律拒绝）")
    ap.add_argument("--langs", help=u"限定语言码，逗号分隔（默认收录库内全部语言）")
    ap.add_argument("--scan", metavar="DIR", help=u"生成后用错字名单扫描该目录的 *.rpy")
    ap.add_argument("--dry", "--scan-only", dest="dry", action="store_true",
                    help=u"只读档：只做名单统计与命中报告，不写盘任何文件")
    ap.add_argument("--lang-map", dest="lang_map",
                    help=u"短码->tl 目录名桥表 JSON（缺省读技能内 lang_map.json；项目侧可注入覆盖）")
    ap.add_argument("--emit-lang-map", dest="emit_lang_map", metavar="DST",
                    help=u"K7 生产者：把技能侧 lang_map.json 逐字节派生到该路径后退出"
                         u"（不读 --db/--lang-map/--scan；同内容重跑不改动）")
    args = ap.parse_args()
    # K4-R5：只要走 --dry 只读档，结尾就必须自报"零写盘"（rc 一律不改）。
    # --emit-lang-map 是写档（它自己落盘桥表），不许被 --dry 冒充成零写盘。
    DRY_MODE[0] = bool(args.dry) and not args.emit_lang_map

    if args.emit_lang_map:
        return emit_lang_map(args.emit_lang_map)
    if not args.db:
        # K4：--db 也走"点名 + token"，不再让 argparse 的 rc=2 与未知选项混在一起。
        die(REASON_DB_ARG_MISSING, 3,
            u"[MISSING] 未指定 --db：白名单与错字名单都从术语库来，没库无从生成。",
            u"  用法：python gen_whitelist.py --db <termdb.yaml|拆库目录> "
            u"--out-dir <项目>/AGENTS/scripts/renpy-translation/tools/out")

    global LANG_DIR
    LANG_DIR = load_lang_map(args.lang_map)
    outdir = resolve_out_dir(args.out_dir, args.dry)
    if not args.dry:
        PROG.outdir = outdir
    p_db = u"读取术语库：%s" % os.path.abspath(args.db)
    PROG.add(p_db)
    p_wl = None
    if not args.dry:
        p_wl = u"写出 whitelist.json/badforms.json 到：%s" % outdir
        PROG.add(p_wl)
    p_scan = p_cov = None
    if args.scan:
        p_scan = u"防回退扫描 --scan：%s" % os.path.abspath(args.scan)
        p_cov = u"未覆盖语言目录判定（NOT COVERED 闸门）"
        PROG.add(p_scan)
        PROG.add(p_cov)
    entries = resolve_db(args.db)
    PROG.finish(p_db)
    langs_filter = [x.strip() for x in args.langs.split(",")] if args.langs else None
    langs, whitelist, badforms = build_lists(entries, langs_filter)

    if args.dry:
        p1 = p2 = None
    else:
        p1 = write_json("whitelist.json", {"source": os.path.abspath(args.db),
                                           "whitelist": whitelist}, outdir)
        p2 = write_json("badforms.json", {"source": os.path.abspath(args.db),
                                          "badforms": badforms}, outdir)
        PROG.finish(p_wl)

    print(u"术语库条目数：%d" % len(entries))
    if not entries:
        # R9（H-I3）：库是空的，后面所有"零命中"都是空集真。这里只加话：不新增
        # EXIT_REASON token（消费方按 token 分流，未知 token 会被 fail-closed 的
        # 聚合链路认成红），也不动 rc，调用方契约保持原样。
        print(u"[EMPTY-DB] 术语库 0 条 ⇒ 无白名单可校，本项未验证"
              u"（随后的\"零命中\"只是空集真，不是拍板结论）")
    for lang in langs:
        n_wl = len(whitelist[lang])
        n_pending = sum(1 for x in whitelist[lang] if x["status"] == "pending")
        n_bf = len(badforms[lang])
        print(u"  %-5s 豁免 %3d 条（其中未拍板仅豁免 %d）  错字报警 %2d 条"
              % (lang, n_wl, n_pending, n_bf))
    if args.dry:
        print(u"［--dry 只读档］未写盘任何文件（名单仅做统计与命中报告）。")
    else:
        print(u"已写出：%s" % p1)
        print(u"已写出：%s" % p2)

    if args.scan:
        if not os.path.isdir(args.scan):
            # K4 归位：目录不在 -> 扫描根本没跑，与"零命中"和"有命中"都必须分开。
            die(REASON_SCAN_DIR_MISSING, 3,
                u"[MISSING] 扫描目录不存在：%s（--scan 根本没跑成，这不等于零命中）"
                % args.scan)
        hits, n_files = scan_dir(args.scan, badforms)
        PROG.finish(p_scan)
        print(u"\n防回退扫描：%d 个 rpy 文件，命中 %d 处" % (n_files, len(hits)))
        print(u"  扫描根：%s（下列命中行路径一律相对此根，与 cwd 无关）"
              % os.path.abspath(args.scan))
        for rel, ln, lang, text, eid in hits:
            print(u"  [%s] %s:%d  错字 %r（条目 %s）" % (lang, rel, ln, text, eid))
        if not hits:
            if entries:
                print(u"  零命中——所有已拍板错字均未回退。")
            else:
                # R9（H-I3）：0 条时"未回退"这句话没有事实支撑，禁用结论句。
                print(u"  本项未验证：术语库 0 条 ⇒ 无拍板依据可校，谈不上回退与否。")
                _ev = tl_translation_evidence(args.scan)
                if _ev[0]:
                    print(u"  [WARN][EMPTY-DB] 同轮 %s 下有 %d 个 rpy / %d 行译文，"
                          u"术语库却 0 条 ⇒ 译文在跑而没有词形依据；下一步："
                          u"termdb_init 录入拍板条目，或确认本项目确实无术语库。"
                          % (os.path.abspath(args.scan), _ev[0], _ev[1]))
        uncovered = list_uncovered_dirs(args.scan)
        PROG.finish(p_cov)
        PROG.clear_partial_mark()
        if uncovered:
            print(u"\n[!] NOT COVERED: 本次 --scan 未覆盖以下 tl 目录"
                  u"（不在 LANG_DIR 桥表，整目录被跳过）：")
            for d in uncovered:
                print(u"    - %s" % d)
            print(u"  [!] 未覆盖目录里的\"零命中\"不可信：请把这些语言码登记进 "
                  u"LANG_DIR，或以 --langs 明确纳入。退出码 3。")
            print(u"  [K7] 项目侧桥表若还不存在，先派生再补码：python gen_whitelist.py "
                  u"--emit-lang-map <项目>/AGENTS/docs/lang_map.json")
            add_reason(REASON_NOT_COVERED)
            return 3
        add_reason(REASON_SCAN_HITS if hits else REASON_OK)
        return 1 if hits else 0
    PROG.clear_partial_mark()


SELFTEST_DB = ("- id: gw_selftest_name\n"
               "  status: locked\n"
               "  forms:\n"
               "    en:\n"
               "      - text: Aria\n"
               "  bad_forms:\n"
               "    - lang: en\n"
               "      text: Arila\n")


PY = sys.executable


def _run(args, cwd=None, env=None):
    e = dict(os.environ)
    e["PYTHONIOENCODING"] = "utf-8"
    if env:
        e.update(env)
    r = subprocess.run(args, shell=False, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, cwd=cwd, env=e)
    return r.returncode, r.stdout.decode("utf-8", "replace")


# 扫描夹具：it 语已登记且带一条 badform；zz_ZZ 目录**不在桥表**（C12 判定本体）。
SELFTEST_SCAN_DB = (u"- id: gw-calle\n"
                    u"  status: locked\n"
                    u"  forms:\n"
                    u"    it:\n"
                    u"      - text: vicolo\n"
                    u"    es:\n"
                    u"      - text: calle\n"
                    u"  bad_forms:\n"
                    u"    - lang: it\n"
                    u'      text: calle\n')
SELFTEST_TL = (u"translate it_IT demo_1:\n"
               u'    # e "A street"\n'
               u'    e "la calle era buia"\n')
SELFTEST_ZZ = (u"translate zz_ZZ demo_1:\n"
               u'    # e "Hello"\n'
               u'    e "Saluton"\n')
# 崩溃注入器：只让夹具译文文件读失败，其余照常 -> 走真实代码路径，不是空转断言。
INJECT_CRASH = u"""import io
import os
import sys

sys.path.insert(0, os.environ["GW_SCRIPTS"])
import gen_whitelist as gw

_real_open = io.open
_bad = os.path.normcase(os.path.abspath(os.environ["GW_BADFILE"]))


def _fake_open(path, *a, **k):
    if os.path.normcase(os.path.abspath(path)) == _bad:
        raise IOError("injected: simulated read failure")
    return _real_open(path, *a, **k)


gw.io.open = _fake_open
sys.argv = ["gen_whitelist.py", "--db", os.environ["GW_DB"], "--out-dir",
            os.environ["GW_OUT"], "--scan", os.environ["GW_TL"]]
sys.exit(gw.run_cli())
"""


def _hit_lines(out):
    u"""只取命中行（形如 `[it] it_IT\\demo_it.rpy:3  错字 'calle'（条目 …）`）。
    必须排除统计行的"错字报警 N 条"——它同样含"错字"二字，混进来会让 C1b/C1c 假红。"""
    return [ln.strip() for ln in out.splitlines()
            if u" 错字 " in ln and u"错字报警" not in ln]


def _crashed(out):
    return ("Traceback" in out) or ("ValueError" in out)


def _has_partial(out):
    return u"[PARTIAL]" in out


def _exit_reason(out):
    u"""取 EXIT_REASON= 行。返回 (行数, token 串)。行数 != 1 本身就是契约破坏。"""
    ls = [ln.strip() for ln in (out or "").splitlines()
          if ln.strip().startswith(u"EXIT_REASON=")]
    return len(ls), (ls[0][len(u"EXIT_REASON="):] if ls else u"")


def selftest():
    """坏样本必须真能红：漏 --out-dir、写回技能目录、跨盘崩溃、崩后静默半成功、未覆盖
    语言目录，都得非 0 且点名；另含**假对照**（明知会失败的输入必须红 + 良性输入必须不报），
    证明断言不是空转。"""
    bad = 0
    n_assert = 0

    def check(name, cond, note=""):
        nonlocal bad, n_assert
        n_assert += 1
        print(("  [PASS] " if cond else "  [FAIL] ") + name + ("  " + note if note else ""))
        if not cond:
            bad += 1

    tmp = tempfile.mkdtemp(prefix="gw_selftest_")
    db = os.path.join(tmp, "termdb.yaml")
    io.open(db, "w", encoding="utf-8").write(SELFTEST_DB)
    me = os.path.abspath(__file__)
    stale = os.path.join(SKILL_DIR, "scripts", "out", "whitelist.json")
    # --- 扫描夹具：tl 树（it_IT 已覆盖 / zz_ZZ 未覆盖）+ 带 badform 的库 ---
    scanroot = os.path.join(tmp, "scan")
    tl = os.path.join(scanroot, "tl")
    os.makedirs(os.path.join(tl, "it_IT"))
    os.makedirs(os.path.join(tl, "zz_ZZ"))
    it_rpy = os.path.join(tl, "it_IT", "demo_it.rpy")
    io.open(it_rpy, "w", encoding="utf-8", newline="\n").write(SELFTEST_TL)
    io.open(os.path.join(tl, "zz_ZZ", "demo_zz.rpy"), "w", encoding="utf-8",
            newline="\n").write(SELFTEST_ZZ)
    db2 = os.path.join(tmp, "termdb_scan.yaml")
    io.open(db2, "w", encoding="utf-8").write(SELFTEST_SCAN_DB)
    other_cwd = os.environ.get("SystemRoot", "C:\\\\")   # 几乎必然与夹具不同盘 -> C1 触发条件
    try:
        rc, out = _run([PY, me, "--db", db])
        check("missing --out-dir -> [MISSING] rc=3", rc == 3 and "[MISSING]" in out, "rc=%s" % rc)
        rc, out = _run([PY, me, "--db", db, "--out-dir", os.path.join(SKILL_DIR, "scripts", "out")])
        check("out-dir inside skill dir -> [POLLUTION] rc=3", rc == 3 and "[POLLUTION]" in out, "rc=%s" % rc)
        check("the guarded path really stayed unwritten", not os.path.isfile(stale))
        rc, out = _run([PY, me, "--db", db, "--out-dir", tmp, "--langs", "en"])
        wl = os.path.join(tmp, "whitelist.json")
        ok = rc == 0 and os.path.isfile(wl) and os.path.isfile(os.path.join(tmp, "badforms.json"))
        if ok:
            data = json.load(io.open(wl, encoding="utf-8"))
            ok = (os.path.normcase(os.path.abspath(data["source"]))
                  == os.path.normcase(os.path.abspath(db))
                  and "Aria" in [x["text"] for x in data["whitelist"].get("en", [])])
        check("explicit project out-dir -> both files land there with right source", ok, "rc=%s" % rc)
        rc, out = _run([PY, me, "--db", db, "--dry"])
        check("--dry needs no out-dir and writes nothing", rc == 0 and u"未写盘" in out, "rc=%s" % rc)
        # 卡点 9：缺 --out-dir 在 --dry 档必须**独立可识别**——不能靠 rc（rc 与内容发现同号）。
        # 夹具必须"语向全覆盖 + 真有命中"：混进未覆盖的 zz_ZZ 时 rc=3 是 NOT COVERED，
        # 会与 [MISSING] 互相冒充，证明不了"缺参独立可识别"。
        _hitroot = os.path.join(tmp, "scan_hit")
        os.makedirs(os.path.join(_hitroot, "it_IT"))
        io.open(os.path.join(_hitroot, "it_IT", "demo_it.rpy"), "w", encoding="utf-8",
                newline="\n").write(SELFTEST_TL)
        rc, out = _run([PY, me, "--db", db2, "--scan", _hitroot, "--dry"])
        check("c8_dry_without_outdir_is_named_not_swallowed",
              rc == 1 and u"[MISSING]" in out and u"[DRY]" in out
              and u"NOT COVERED" not in out and u"命中 1 处" in out,
              "rc=%s（真命中把 rc 定在 1，缺参另立标签）" % rc)
        rc, out = _run([PY, me, "--db", db2, "--scan", _hitroot, "--dry", "--out-dir", tmp])
        check("c8_neg_control_dry_with_outdir_prints_no_missing_tag",
              rc == 1 and u"[MISSING]" not in out and u"[DRY]" not in out, "rc=%s" % rc)
        _clean = os.path.join(tmp, "scan_clean")
        os.makedirs(os.path.join(_clean, "it_IT"))
        io.open(os.path.join(_clean, "it_IT", "ok.rpy"), "w", encoding="utf-8",
                newline="\n").write(u'translate it_IT day01_x:\n    new "zzqqwargh"\n')
        rc, out = _run([PY, me, "--db", db2, "--scan", _clean, "--dry"])
        check("c8_neg_control_missing_tag_is_not_a_hit_counter",
              rc == 0 and u"[MISSING]" in out and u"命中 0 处" in out, "rc=%s" % rc)
        rc, out = _run([PY, me, "--db", db2, "--scan", _hitroot])
        check("c8_neg_control_real_write_without_outdir_is_still_rc3",
              rc == 3 and u"[MISSING]" in out and u"[DRY]" not in out
              and u"NOT COVERED" not in out, "rc=%s" % rc)

        print()
        print("  --- C1/C2：跨盘坐标与崩溃自证（T1 施工批）---")
        # C1-a 跨盘 cwd 不得再崩（R2 C1：ValueError: path is on mount 'g:', start on mount 'E:'）
        rc_x, out_x = _run([PY, me, "--db", db2, "--dry", "--scan", tl], cwd=other_cwd)
        check("C1a cross-drive cwd -> scan completes without ValueError crash",
              rc_x in (0, 1, 3) and not _crashed(out_x), "rc=%s cwd=%s" % (rc_x, other_cwd))
        # C1-b 同命令换 cwd 两次，命中行的坐标必须一字不差（以前一次崩、一次长相对路径）
        rc_y, out_y = _run([PY, me, "--db", db2, "--dry", "--scan", tl], cwd=scanroot)
        hx, hy = _hit_lines(out_x), _hit_lines(out_y)
        check("C1b hit coordinates identical across different cwd",
              len(hx) == 1 and hx == hy,
              "cwd1=%s cwd2=%s hits=%d/%d" % (other_cwd, scanroot, len(hx), len(hy)))
        check("C1c hit path is relative to the scan root (not to cwd)",
              bool(hx) and hx[0].startswith(u"[it] it_IT") and u"demo_it.rpy:3" in hx[0],
              hx[0] if hx else "(no hit line)")
        # C12 判定本体（总链路靠它，见 audit_all.step_gen_whitelist）
        check("C12 uncovered tl dir -> rc=3 NOT COVERED names zz_ZZ",
              rc_x == 3 and u"NOT COVERED" in out_x and u"zz_ZZ" in out_x, "rc=%s" % rc_x)
        # 假对照一（良性输入必须不报）：把 zz 登记进桥表，同一夹具必须从 3 转成只剩命中的 1
        lm = os.path.join(tmp, "lang_map_ok.json")
        io.open(lm, "w", encoding="utf-8").write(
            u'{"langs": {"it": "it_IT", "zz": "zz_ZZ"}}')
        rc_n, out_n = _run([PY, me, "--db", db2, "--dry", "--scan", tl, "--lang-map", lm],
                           cwd=other_cwd)
        check("neg-control NOT COVERED cleared once the code is bridged (gate is not unconditionally red)",
              rc_n == 1 and u"NOT COVERED" not in out_n, "rc=%s" % rc_n)
        check("neg-control benign output does not look like a crash/partial",
              not _crashed(out_n) and not _has_partial(out_n))

        print()
        print("  --- C2：崩在写盘之后必须 rc=4 + [PARTIAL] + 已完成/未完成清单 ---")
        inj = os.path.join(tmp, "inject_crash.py")
        io.open(inj, "w", encoding="utf-8", newline="\n").write(INJECT_CRASH)
        outdir2 = os.path.join(tmp, "out_partial")
        env = {"GW_SCRIPTS": os.path.dirname(me), "GW_DB": db2, "GW_OUT": outdir2,
               "GW_TL": tl, "GW_BADFILE": it_rpy}
        rc_c, out_c = _run([PY, inj], cwd=other_cwd, env=env)
        mark = os.path.join(outdir2, PARTIAL_MARK)
        check("C2a crash after write -> rc=4 (never the rc=1 that 'hits' use)",
              rc_c == 4, "rc=%s" % rc_c)
        check("C2b crash output carries [PARTIAL] and [CRASH]",
              _has_partial(out_c) and u"[CRASH]" in out_c)
        check("C2c crash names the finished phase (whitelist already landed)",
              u"已完成" in out_c and u"whitelist.json" in out_c)
        check("C2d crash names the unfinished phases (scan + NOT COVERED verdict)",
              u"未完成" in out_c and u"--scan" in out_c and u"NOT COVERED" in out_c)
        check("C2e PARTIAL.json marker written next to the produced lists",
              os.path.isfile(mark))
        # 假对照二：正常跑完同一批产物，标记必须被清掉（不是贴上就撕不下来）
        rc_k, out_k = _run([PY, me, "--db", db2, "--out-dir", outdir2], cwd=other_cwd)
        check("neg-control a later complete run clears PARTIAL.json",
              rc_k == 0 and not os.path.isfile(mark), "rc=%s" % rc_k)

        print()
        print("  --- K4：EXIT_REASON 机读分流（2026-10-07，卡点 K4）---")
        dbdict = os.path.join(tmp, "termdb_dict.yaml")
        io.open(dbdict, "w", encoding="utf-8", newline="\n").write(u"foo: bar\n")
        forms = [
            ("dry_no_outdir", [PY, me, "--db", db, "--dry"]),
            ("write_no_outdir", [PY, me, "--db", db]),
            ("normal_write", [PY, me, "--db", db, "--out-dir", tmp, "--langs", "en"]),
            ("dry_scan_hit", [PY, me, "--db", db2, "--dry", "--out-dir", tmp,
                              "--scan", _hitroot]),
            ("not_covered", [PY, me, "--db", db2, "--dry", "--out-dir", tmp, "--scan", tl]),
            ("scan_dir_absent", [PY, me, "--db", db, "--dry", "--out-dir", tmp,
                                 "--scan", os.path.join(tmp, "no_such_tl")]),
            ("langmap_absent", [PY, me, "--db", db, "--dry", "--out-dir", tmp,
                                "--lang-map", os.path.join(tmp, "no_map.json")]),
            ("db_absent", [PY, me, "--dry", "--out-dir", tmp]),
            ("db_missing_file", [PY, me, "--db", os.path.join(tmp, "no_such_db.yaml"),
                                 "--dry", "--out-dir", tmp]),
            ("db_not_a_list", [PY, me, "--db", dbdict, "--dry", "--out-dir", tmp]),
            ("unknown_option", [PY, me, "--db", db, "--bogus-flag"]),
        ]
        seen = {}
        outs = {}
        uniq = True
        for key, argv in forms:
            rcx, outx = _run(argv, cwd=other_cwd)
            nline, tok = _exit_reason(outx)
            seen[key] = (rcx, tok)
            outs[key] = outx
            if nline != 1:
                uniq = False
                print("    (!) %s 的 EXIT_REASON 行数=%d" % (key, nline))
        check("K4a every invocation prints EXACTLY one EXIT_REASON line", uniq,
              "; ".join("%s=rc%s/%s" % (k, v[0], v[1]) for k, v in sorted(seen.items()))[:130])
        check("K4b dry without --out-dir: MISSING_ARG token, rc untouched (0)",
              seen["dry_no_outdir"] == (0, u"MISSING_ARG"), str(seen["dry_no_outdir"]))
        check("K4c real write without --out-dir: rc=3 MISSING_ARG",
              seen["write_no_outdir"] == (3, u"MISSING_ARG"), str(seen["write_no_outdir"]))
        check("K4d rc=1 只在真命中时出现，且带 SCAN_HITS（缺参另立 token，不再同号）",
              seen["dry_scan_hit"] == (1, u"SCAN_HITS"), str(seen["dry_scan_hit"]))
        check("K4e NOT COVERED keeps rc=3 + token",
              seen["not_covered"] == (3, u"NOT_COVERED"), str(seen["not_covered"]))
        check("K4f absent --scan dir -> rc=3 SCAN_DIR_MISSING（K4 前是 rc=1，被上游判通过）",
              seen["scan_dir_absent"] == (3, u"SCAN_DIR_MISSING"), str(seen["scan_dir_absent"]))
        check("K4g absent --lang-map file -> rc=3 LANG_MAP_MISSING（K4 前是 rc=1）",
              seen["langmap_absent"] == (3, u"LANG_MAP_MISSING"), str(seen["langmap_absent"]))
        check("K4h absent --db file -> rc=3 DB_MISSING；顶层非列表 -> rc=3 DB_FORMAT",
              seen["db_missing_file"] == (3, u"DB_MISSING")
              and seen["db_not_a_list"] == (3, u"DB_FORMAT"),
              "%s / %s" % (seen["db_missing_file"], seen["db_not_a_list"]))
        check("K4i missing --db option -> rc=3 DB_ARG_MISSING（不再混进 argparse 的 2）",
              seen["db_absent"] == (3, u"DB_ARG_MISSING"), str(seen["db_absent"]))
        check("K4j unknown option stays rc=2 and is tagged USAGE_ERROR",
              seen["unknown_option"] == (2, u"USAGE_ERROR"), str(seen["unknown_option"]))
        # 假对照（证明标签不是 rc 的复读、断言不是空转）：三个同为 rc=3 的失败必须
        # 各自点出**不同**的 token；若有人把 die 退化成统一口号，这条立刻红。
        trio = [seen["scan_dir_absent"][1], seen["langmap_absent"][1],
                seen["db_missing_file"][1], seen["db_not_a_list"][1],
                seen["db_absent"][1]]
        check("K4k neg-control: same rc=3, five DIFFERENT machine-readable causes",
              len(set(trio)) == len(trio), ",".join(trio))
        check("K4l neg-control: a healthy run says OK and carries no failure token",
              seen["normal_write"] == (0, u"OK")
              and not any(t in seen["normal_write"][1]
                          for t in (u"MISSING_ARG", u"POLLUTION", u"CRASH", u"SCAN_HITS")),
              str(seen["normal_write"]))
        # ---- K4-R5（2026-10-08）：--dry 零写盘必须自己说清楚（rc=0 不等于产物已生成）----
        _dry_keys = [k for k, _a in forms if "--dry" in _a]
        _nd_bad = [k for k in _dry_keys if outs[k].count(DRY_NOTICE) != 1]
        _pos_bad = [k for k in _dry_keys
                    if DRY_NOTICE not in outs[k] or _exit_reason(outs[k])[0] != 1
                    or outs[k].index(DRY_NOTICE) > outs[k].rindex(u"EXIT_REASON=")]
        check("K4m 每个 --dry 调用结尾恰好一行零写盘 NOTICE（且在 EXIT_REASON 之前）",
              len(_dry_keys) >= 4 and not _nd_bad and not _pos_bad,
              "keys=%d missing=%s misplaced=%s" % (len(_dry_keys), _nd_bad or "-", _pos_bad or "-"))
        check("K4n 零写盘 NOTICE 不改 rc、不改 token（dry 缺 --out-dir 仍 rc=0/MISSING_ARG）",
              seen["dry_no_outdir"] == (0, u"MISSING_ARG")
              and DRY_NOTICE in outs["dry_no_outdir"], str(seen["dry_no_outdir"]))
        _w_keys = [k for k, _a in forms if "--dry" not in _a]
        check("K4o 真写盘/非 dry 档（%d 个）一个都不许多出零写盘 NOTICE" % len(_w_keys),
              all(DRY_NOTICE not in outs[k] for k in _w_keys),
              ",".join(k for k in _w_keys if DRY_NOTICE in outs[k]) or "-")
        check("K4p 假对照：--dry 给了 --out-dir 也是零写盘，照样自报（rc 照旧由内容定）",
              DRY_NOTICE in outs["dry_scan_hit"]
              and outs["dry_scan_hit"].count(DRY_NOTICE) == 1
              and seen["dry_scan_hit"][0] in (0, 1), str(seen["dry_scan_hit"]))

        print()
        print("  --- K7：--emit-lang-map 生产者（桥表不再无人生产）---")
        dst = os.path.join(tmp, "projK7", "AGENTS", "docs", "lang_map.json")
        rc_e, out_e = _run([PY, me, "--emit-lang-map", dst], cwd=other_cwd)
        same = (os.path.isfile(dst)
                and io.open(dst, "rb").read() == io.open(LANG_MAP_PATH, "rb").read())
        check("K7a --emit-lang-map derives the project-side table BYTE-IDENTICAL to the skill side",
              rc_e == 0 and same and u"[DERIVED]" in out_e
              and _exit_reason(out_e) == (1, u"EMIT_DERIVED"), "rc=%s" % rc_e)
        rc_e2, out_e2 = _run([PY, me, "--emit-lang-map", dst], cwd=other_cwd)
        check("K7b re-running is idempotent: [ALREADY] rc=0, no token drift",
              rc_e2 == 0 and u"[ALREADY]" in out_e2
              and _exit_reason(out_e2) == (1, u"EMIT_ALREADY"), "rc=%s" % rc_e2)
        io.open(dst, "w", encoding="utf-8").write(u'{"langs": {"xx": "xx_XX"}}')
        rc_e3, out_e3 = _run([PY, me, "--emit-lang-map", dst], cwd=other_cwd)
        check("K7c different project-side content is NEVER overwritten (rc=3 CONFLICT)",
              rc_e3 == 3 and u"[CONFLICT]" in out_e3
              and io.open(dst, encoding="utf-8").read() == u'{"langs": {"xx": "xx_XX"}}',
              "rc=%s" % rc_e3)
        leak = os.path.join(SKILL_DIR, "scripts", "out", "lang_map_leak_k7.json")
        rc_e4, out_e4 = _run([PY, me, "--emit-lang-map", leak], cwd=other_cwd)
        check("K7d emit into the skills tree -> [POLLUTION] rc=3 and target stays unwritten",
              rc_e4 == 3 and u"[POLLUTION]" in out_e4 and not os.path.isfile(leak),
              "rc=%s" % rc_e4)
        # 派生副本必须**能用**：拿它回喂 --lang-map，覆盖结论与技能侧默认一致（zz_ZZ 仍未覆盖）。
        dst2 = os.path.join(tmp, "projK7b", "AGENTS", "docs", "lang_map.json")
        _run([PY, me, "--emit-lang-map", dst2], cwd=other_cwd)
        rc_r1, out_r1 = _run([PY, me, "--db", db2, "--dry", "--out-dir", tmp,
                              "--scan", tl], cwd=other_cwd)
        rc_r2, out_r2 = _run([PY, me, "--db", db2, "--dry", "--out-dir", tmp,
                             "--scan", tl, "--lang-map", dst2], cwd=other_cwd)
        check("K7e the derived copy is a working bridge table (same verdict as the skill side)",
              os.path.isfile(dst2) and rc_r1 == rc_r2 == 3
              and u"zz_ZZ" in out_r2 and _exit_reason(out_r2)[1] == u"NOT_COVERED",
              "rc=%s/%s" % (rc_r1, rc_r2))
        print()
        print("  --- R9（CI-终版认证I H-I3）：0 条不许宣布\"已验证\" ---")
        _r9db = os.path.join(tmp, "termdb_r9empty.yaml")
        io.open(_r9db, "w", encoding="utf-8",
                newline="\n").write(u"# 空骨架：注释 only，无条目\n")
        _r9tl = os.path.join(tmp, "r9_scan_tl")
        os.makedirs(os.path.join(_r9tl, "en_US"))
        io.open(os.path.join(_r9tl, "en_US", "script.rpy"), "w", encoding="utf-8",
                newline="\n").write(u'translate english ch01:\n'
                                    u'    old "你好，很高兴见到你。"\n'
                                    u'    new "Hello, nice to meet you."\n')
        _rc9a, _o9a = _run([PY, me, "--db", _r9db, "--dry", "--out-dir", tmp,
                                  "--scan", _r9tl])
        check("R9a 空骨架+有译文 -> [EMPTY-DB] 升 [WARN]，结论句闭嘴（rc 不升）",
              _rc9a == 0 and u"[EMPTY-DB]" in _o9a and u"[WARN][EMPTY-DB]" in _o9a
              and u"所有已拍板错字均未回退" not in _o9a and u"本项未验证" in _o9a,
              "rc=%s" % _rc9a)
        _r9nt = os.path.join(tmp, "r9_scan_notext")
        os.makedirs(os.path.join(_r9nt, "en_US"))
        io.open(os.path.join(_r9nt, "en_US", "script.rpy"), "w", encoding="utf-8",
                newline="\n").write(u'translate english ch01:\n'
                                    u'    old "你好"\n    new ""\n')
        _rc9b, _o9b = _run([PY, me, "--db", _r9db, "--dry", "--out-dir", tmp,
                                  "--scan", _r9nt])
        check("R9b 假对照：空骨架但同轮无译文 -> 只给未验证标签，不升 WARN",
              _rc9b == 0 and u"[EMPTY-DB]" in _o9b and u"[WARN][EMPTY-DB]" not in _o9b,
              "rc=%s" % _rc9b)
        _rc9c, _o9c = _run([PY, me, "--db", db2, "--dry", "--out-dir", tmp,
                                  "--scan", _r9tl])
        check("R9c 假对照：非空库 0 命中照旧说结论句，一个 [EMPTY-DB] 都不许冒出来",
              _rc9c == 0 and u"所有已拍板错字均未回退" in _o9c
              and u"[EMPTY-DB]" not in _o9c, "rc=%s" % _rc9c)
        _ev1 = tl_translation_evidence(_r9tl)
        _ev0 = tl_translation_evidence(_r9nt)
        check("R9d 零命中前先自证能命中：译文证据 1 行／0 行（old 与空 new 都不算）",
              _ev1 == (1, 1) and _ev0 == (0, 0), "%s vs %s" % (_ev1, _ev0))
        check("R9e 调用方契约未动：空骨架轮次仍恰好一行 EXIT_REASON=OK",
              _exit_reason(_o9a) == (1, u"OK"), str(_exit_reason(_o9a)))

    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("selftest: %d 项 %s" % (
        n_assert, ("ALL PASS -- 污染根因、跨盘崩溃与崩后半成功放行均已被拦死" if bad == 0
                   else "%d FAILED" % bad)))
    return 0 if bad == 0 else 1


def run_cli():
    u"""CLI 入口护栏（C1/C2）：未预期异常一律 rc=4 并打印已完成/未完成清单。

    以前异常直接穿透成 rc=1，与"--scan 扫出错字命中"的 1 完全同码（R2 C1）；而
    SystemExit（[MISSING]/[POLLUTION]/NOT COVERED 这些自报口径）必须原样透出，故单独放行。

    K4（2026-10-07）：三条出口（正常返回 / SystemExit / 崩溃）在退出前**各打且只打一行**
    EXIT_REASON=，rc 保持原语义不动；「放行 SystemExit」改成「原码放行 + 先补标签」。
    """
    try:
        rc = main()
    except SystemExit as exc:
        code = exc.code
        if isinstance(code, str):
            # 兜底：任何遗留的 sys.exit("中文") 都是**真错误**，一律归 rc=3 并留 UNMAPPED
            # 痕迹（宁可 fail-closed 告警，也绝不再冒充 rc=1 的"命中"）。
            sys.stderr.write(code.rstrip() + u"\n")
            code = 3
        code = 0 if code is None else int(code)
        print_exit_reason(code)
        raise SystemExit(code)
    except BaseException as exc:                                    # noqa: BLE001
        import traceback
        traceback.print_exc()
        PROG.mark_partial(exc)
        print(u"[CRASH] gen_whitelist 本轮未跑完 -> 退出码 4（区别于 rc=1 所表示的有命中）。")
        add_reason(REASON_CRASH)
        print_exit_reason(4)
        return 4
    rc = 0 if rc is None else rc
    print_exit_reason(rc)
    return rc


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    sys.exit(run_cli())
