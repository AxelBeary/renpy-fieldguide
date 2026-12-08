# -*- coding: utf-8 -*-
"""外部报告前置拒收门禁（三道机判；默认只出报告，-Apply 才出剔除后清单＋挂起队列）。

E1 实测教训（2026-10-16，14 份真实交付件）：关键词匹配做主判据 14/14 全误杀、
0 真阳性——本门禁判定一律落到**实质 diff**，关键词最多当"提示级"信号。

三道机判：
  ① 未登记标点/制式改动：条目建议 diff 的变更字符集 ⊆ {标点、空白} 且目标不在
    项目登记表 → 拒收；带否定语境豁免（"不建议/禁止/勿/不得/混用才报/一律不"等
    语境的行放行——豁免是放行侧的过滤器，不是主判据）。
  ② 全量归一建议：diff 变更面覆盖正文文字（非仅标点/空白）且无登记表支撑 → 拒收。
  ③ 方向争议（指控既有判据"写反了"）：只标 SHADOW ＋ 生成 A/B 对句请求，
    不判对错、不改判据。

登记表缺失降级口径：找不到登记表（或表空/不可解析）时，①②类发现一律降为
挂起（HOLD）不拒收，并在报告里明写"登记表缺失"（对齐公共块
"未定形＝原样保留落挂起"）。登记表在场且含内容时：目标已登记 → 放行（有登记
表支撑）；目标未登记 → 拒收（REJECT）。

stdout JSON 契约：结果走 stdout、日志走 stderr；顶层 "ok"；参数错误输出
{"ok": false, "error": ...} 退出码 1。退出码 0 = 扫描完成（发现项为报告级）。

用法：
  python report_gate.py <报告.md> [-Registry <登记表.json>] [-Apply] [--out <报告.json>]
  python report_gate.py --selftest
"""
import io
import json
import os
import re
import sys
import unicodedata

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

NEGATION_RE = re.compile(
    r"不建议|不必|禁止|不得|勿|一律不|不要|不应|不许|不可|混用才报|不统一|别.*归一")
ARROW_RE = re.compile(r"\s*(?:→|->|⇒|=>)\s*")
SPAN_RE = re.compile(r"[「『\"“'’][^」』\"”'’]*[」』\"”'’]")
_WRAP_OPEN = {"「": "」", "『": "』", "“": "”", "‘": "’", "（": "）", "(": ")"}
SUGGEST_VERB_RE = re.compile(r"改|统一|替换|归一|换|规范|应作|改用")
DIRECTION_RE = re.compile(r"写反|方向反|反了|相反|判据有误|判据错|判据说.*是错")
SHADOW_AB_REQUEST = (
    "SHADOW: direction dispute — do NOT rule, do NOT edit the criterion. "
    "Generate an A/B pair of sentences (A = current criterion applied, "
    "B = disputed alternative applied) and request a blind adjudication.")


def _char_kind(ch):
    if ch.isspace():
        return "ws"
    cat = unicodedata.category(ch)
    if cat.startswith("P") or cat.startswith("S"):
        return "punct"
    return "text"


def classify_pair(frm, to):
    """返回 'NONE' | 'PUNCT' | 'TEXT'：变更字符集（对称差）的定性。"""
    changed = set(frm) ^ set(to)
    if not changed:
        return "NONE"
    kinds = {_char_kind(c) for c in changed}
    if kinds <= {"punct", "ws"}:
        return "PUNCT"
    return "TEXT"


def extract_pairs(line):
    """从一行里抽 (frm, to) 对：按箭头切分，两侧各抽引号/括号内 token，
    抽不到就取该侧最后一个非标点 token。抽不出实质两侧的箭头不计。"""
    parts = ARROW_RE.split(line)
    pairs = []
    for a, b in zip(parts, parts[1:]):
        fa = _side_token(a)
        fb = _side_token(b)
        if fa and fb and fa != fb:
            pairs.append((fa, fb))
    return pairs


def _unwrap1(tok):
    """只剥一层外包裹引号/括号，不碰内层字符（内层引号本身可能是内容）。"""
    tok = tok.strip()
    if len(tok) >= 2 and (_WRAP_OPEN.get(tok[0]) == tok[-1] or tok[0] == tok[-1]):
        return tok[1:-1].strip()
    return tok


def _side_token(part):
    part = part.strip()
    spans = list(SPAN_RE.finditer(part))
    if spans:
        return _unwrap1(spans[-1].group(0))
    toks = [t for t in re.split(r"[\s，、：;；|]+", part) if t]
    if not toks:
        return ""
    return _unwrap1(toks[-1].strip("。．，,：:；;、|-*·"))


def load_registry(path):
    """返回 (status, values)；status in ('ok','missing','empty','unparseable')。"""
    if not path:
        return "missing", set()
    if not os.path.isfile(path):
        return "missing", set()
    try:
        doc = json.load(io.open(path, encoding="utf-8-sig"))
    except Exception:
        return "unparseable", set()
    values = set()

    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str) and o.strip():
            values.add(o.strip())
    walk(doc)
    return ("ok" if values else "empty"), values


def gate_report(lines, registry_values, registry_status):
    entries = []
    n_pairs_total = 0
    exempt_with_pairs = 0          # 反向对照用：豁免真正生效过的条数
    for lineno, raw in enumerate(lines, 1):
        line = raw.rstrip("\n")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        pairs = extract_pairs(line)
        n_pairs_total += len(pairs)
        negation = bool(NEGATION_RE.search(line))
        direction = bool(DIRECTION_RE.search(line))
        classes = {classify_pair(f, t) for f, t in pairs}
        if "TEXT" in classes:
            klass = "TEXT"
        elif "PUNCT" in classes:
            klass = "PUNCT"
        else:
            klass = "NONE"
        entry = {
            "line": lineno, "pairs": len(pairs), "class": klass,
            "negation": negation, "direction_dispute": direction,
            "kw_hint": ("提示级信号，非判定依据" if negation else ""),
            "excerpt": line.strip()[:120], "action": None, "reason": "",
        }
        if direction:
            entry["action"] = "SHADOW"
            entry["reason"] = SHADOW_AB_REQUEST
        elif negation:
            entry["action"] = "PASS"
            entry["reason"] = "否定语境豁免（禁止式陈述，非建议）；实质 diff 分类=%s" % klass
            if pairs:
                exempt_with_pairs += 1
        elif klass == "NONE":
            entry["action"] = "PASS"
            entry["reason"] = ("无可抽实质 diff" if not SUGGEST_VERB_RE.search(line)
                               else "有建议动词但抽不出实质 diff 对——按实质 diff 判据不拦，"
                                    "留给人工/母语席复看")
        elif klass == "PUNCT":
            targets = [t for _, t in pairs]
            registered = any(t in registry_values for t in targets)
            if registered:
                entry["action"] = "PASS"
                entry["reason"] = "标点/制式改动，目标形已在登记表"
            elif registry_status != "ok":
                entry["action"] = "HOLD"
                entry["reason"] = "登记表缺失/表空（status=%s）：①类发现降为挂起不拒收" % registry_status
            else:
                entry["action"] = "REJECT"
                entry["reason"] = "未登记标点/制式改动：变更字符集 ⊆ {标点,空白} 且目标不在登记表"
        else:  # TEXT
            targets = [t for _, t in pairs]
            registered = any(t in registry_values for t in targets)
            if registered:
                entry["action"] = "PASS"
                entry["reason"] = "正文改动但目标形已在登记表（有登记表支撑）"
            elif registry_status != "ok":
                entry["action"] = "HOLD"
                entry["reason"] = "登记表缺失/表空（status=%s）：②类发现降为挂起不拒收" % registry_status
            else:
                entry["action"] = "REJECT"
                entry["reason"] = "全量归一建议：diff 变更面覆盖正文文字且无登记表支撑"
        entries.append(entry)
    counts = {
        "lines": len(lines), "entries": len(entries),
        "pairs_extracted": n_pairs_total,
        "reject": sum(1 for e in entries if e["action"] == "REJECT"),
        "hold": sum(1 for e in entries if e["action"] == "HOLD"),
        "shadow": sum(1 for e in entries if e["action"] == "SHADOW"),
        "pass": sum(1 for e in entries if e["action"] == "PASS"),
        "exempt_with_pairs": exempt_with_pairs,
        "registry_status": registry_status,
    }
    return entries, counts


def selftest():
    here = os.path.dirname(os.path.abspath(__file__))
    fix = os.path.join(here, os.pardir, "tests", "fixtures", "report_gate")
    f_forb = os.path.join(fix, "forbidden_real.md")
    f_norm = os.path.join(fix, "normalization_suggestions.md")
    f_reg = os.path.join(fix, "registry_sample.json")
    lines = []
    ok = True

    def chk(cond, msg):
        nonlocal ok
        lines.append(("OK   " if cond else "FAIL ") + msg)
        if not cond:
            ok = False

    if not (os.path.isfile(f_forb) and os.path.isfile(f_norm)):
        return False, ["fixture missing: " + fix]

    # A) 真实禁止式样本：全放行（零 REJECT / 零 HOLD）
    text = io.open(f_forb, encoding="utf-8").read()
    entries, counts = gate_report(text.splitlines(), set(), "missing")
    chk(counts["entries"] >= 10, "forbidden_real: >=10 entries (got %d)" % counts["entries"])
    chk(counts["reject"] == 0 and counts["hold"] == 0,
        "forbidden_real: 0 REJECT / 0 HOLD (got r=%d h=%d)"
        % (counts["reject"], counts["hold"]))
    chk(counts["exempt_with_pairs"] >= 1,
        "forbidden_real: negation exemption actually fired on >=1 pair-bearing line "
        "(got %d)" % counts["exempt_with_pairs"])

    # B) 人工归一建议：有登记表时 ≥3 条 REJECT，且登记形那条 PASS
    text = io.open(f_norm, encoding="utf-8").read()
    reg_status, reg_values = load_registry(f_reg)
    chk(reg_status == "ok", "registry_sample loads ok")
    entries, counts = gate_report(text.splitlines(), reg_values, reg_status)
    chk(counts["reject"] >= 3, "norm+registry: >=3 REJECT (got %d)" % counts["reject"])
    chk(any(e["action"] == "PASS" and e["class"] == "PUNCT" and e["pairs"] > 0
            for e in entries),
        "norm+registry: registered-form pair PASSes (registry-support path works)")

    # C) 同一批归一建议、登记表缺失：全降 HOLD 不拒收（降级口径）
    entries, counts = gate_report(text.splitlines(), set(), "missing")
    chk(counts["hold"] >= 3 and counts["reject"] == 0,
        "norm+missing-registry: >=3 HOLD, 0 REJECT (got h=%d r=%d)"
        % (counts["hold"], counts["reject"]))

    # D) 方向争议：SHADOW + A/B 请求，不判对错
    entries, _ = gate_report(["该工具判据说声调必须最后，方向反了"], set(), "missing")
    chk(entries and entries[0]["action"] == "SHADOW",
        "direction dispute -> SHADOW (got %s)" % (entries[0]["action"] if entries else None))

    lines.append("SELFTEST PASS" if ok else "SELFTEST FAILED")
    return ok, lines


def main(argv):
    args = argv[1:]
    if "--selftest" in args:
        ok, lines = selftest()
        for ln in lines:
            sys.stderr.write(ln + "\n")
        print(json.dumps({"ok": ok, "selftest": "PASS" if ok else "FAILED"},
                         ensure_ascii=False))
        return 0 if ok else 1

    registry = None
    apply_mode = False
    out_path = None
    pos = []
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("-Registry", "--registry"):
            if i + 1 >= len(args):
                print(json.dumps({"ok": False, "error": "-Registry needs a path"},
                                 ensure_ascii=False))
                return 1
            registry = args[i + 1]
            i += 2
        elif a in ("-Apply", "--apply"):
            apply_mode = True
            i += 1
        elif a == "--out":
            if i + 1 >= len(args):
                print(json.dumps({"ok": False, "error": "--out needs a path"},
                                 ensure_ascii=False))
                return 1
            out_path = args[i + 1]
            i += 2
        else:
            pos.append(a)
            i += 1
    if not pos:
        print(json.dumps({"ok": False,
                          "error": "need a report path (or --selftest)"},
                         ensure_ascii=False))
        return 1
    if not os.path.isfile(pos[0]):
        # 防假绿灯：路径不存在必须报错退出
        print(json.dumps({"ok": False, "error": "report file not found: %s" % pos[0]},
                         ensure_ascii=False))
        return 1
    reg_status, reg_values = load_registry(registry)
    if registry and reg_status != "ok":
        sys.stderr.write("[report_gate] registry at %s status=%s -> 降级口径生效\n"
                         % (registry, reg_status))
    text = io.open(pos[0], encoding="utf-8", errors="replace").read()
    entries, counts = gate_report(text.splitlines(), reg_values, reg_status)
    doc = {"ok": True, "mode": "apply" if apply_mode else "report-only",
           "report": os.path.abspath(pos[0]),
           "registry": {"path": registry, "status": reg_status},
           "counts": counts, "entries": entries}
    if apply_mode:
        doc["pruned_list"] = [e for e in entries if e["action"] != "REJECT"]
        doc["hold_queue"] = [e for e in entries
                             if e["action"] in ("REJECT", "HOLD", "SHADOW")]
        if reg_status != "ok":
            doc["registry_missing_note"] = "登记表缺失/表空：①②类发现已一律降为挂起（HOLD），未拒收"
    if out_path:
        # 报告落盘由脚本自己 write_text(encoding="utf-8")（PowerShell 管道会双重编码）
        io.open(out_path, "w", encoding="utf-8", newline="\n").write(
            json.dumps(doc, ensure_ascii=False, indent=1))
        doc["out"] = os.path.abspath(out_path)
    print(json.dumps(doc, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
