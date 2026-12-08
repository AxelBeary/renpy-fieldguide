# -*- coding: utf-8 -*-
"""金丝雀（毒丸）三函数：inject / verify / strip。

Q7 采纳口径（2026-10-16 裁决件）："零命中前必须先自证能命中"的机制化——
夹具暗埋已知泄漏行，扫描必须全抓，抓不到判本轮作废；出报告前必须剥离。
本批只在 script_purity 上自证；扩展到全部步骤不在本批范围（台账登记后续）。

- inject(text, lang, n)  -> (new_text, canary_ids)：按目标语白名单挑一个不在
  其 allowed 区块里的泄漏串（金丝雀必须真违规），暗埋 n 行 `new "..."`。
- verify(report, ids)    -> (ok, missing)：script_purity 的 JSON 报告里每个
  金丝雀 id 都必须以违规形式出现。
- strip(text)            -> (clean_text, removed)：含金丝雀标记的行整行剥离
  （出报告前必须剥离，报告样本里不留金丝雀内容）。

--selftest：造临时 tl 夹具（干净越文行＋inject 2 条西里尔泄漏）→ 跑
script_purity 扫描 → verify 必须双抓（抓不到判本轮作废）→ strip → 清理。

stdout JSON 契约同全家（顶层 ok）；退出码 0=自证过 / 1=失败或参数错。
"""
import io
import json
import os
import re
import shutil
import sys
import tempfile
import uuid

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

MARK = "CANARYID"                      # 金丝雀行标记（ASCII，剥离锚点）
CANARY_RE = re.compile(r"CANARYID[:-]?[0-9a-f]{8}")

# 候选泄漏串：各自属于不同区块，按目标语 allowed 集合挑一个必违规的
LEAK_POOL = {
    "cyrillic": ("\u0417\u043e\u043d\u0434\u0430", "Cyrillic"),
    "thai": ("\u0e17\u0e14\u0e2a\u0e2d\u0e1a", "Thai"),
    "cjk": ("\u6e2c\u8a66\u91d1\u7d72\u96c0", "CJK Unified Ideographs"),
    "hangul": ("\uc874\ub2e4", "Hangul Syllables"),
    "hiragana": ("\u305e\u3093\u3060", "Hiragana"),
}
# 各语扫描判定用的"金丝雀语向"固定为 vi（拉丁系白名单最窄，以上泄漏全违规）
CANARY_LANG = "vi_VN"


def _load_config():
    here = os.path.dirname(os.path.abspath(__file__))
    cfg = os.path.join(here, "blocks_config.json")
    return json.load(io.open(cfg, encoding="utf-8-sig"))


def pick_leak(lang_key, config=None):
    """挑一个不在该语 allowed 区块里的泄漏串：(text, block_name)。"""
    import script_purity
    config = config or _load_config()
    key, ent = script_purity.match_lang(lang_key, config["languages"])
    lang = ent or config["languages"].get(lang_key)
    if lang is None:
        raise KeyError("canary lang not in config: " + lang_key)
    allowed = set(lang["allowed"])
    for name, (text, block) in LEAK_POOL.items():
        if block not in allowed:
            return text, block
    raise RuntimeError("no leak candidate outside allowed set for " + lang_key)


def inject(text, lang_key=CANARY_LANG, n=2):
    """暗埋 n 条金丝雀泄漏行（tl 的 old/new 形态），返回 (new_text, ids)。"""
    leak, _block = pick_leak(lang_key)
    ids = []
    lines = []
    for _ in range(n):
        cid = uuid.uuid4().hex[:8]
        ids.append(cid)
        lines.append('old "canary source line %s%s"' % (MARK, cid))
        lines.append('new "%s %s%s"' % (leak, MARK, cid))
    new_text = text.rstrip("\n") + "\n" + "\n".join(lines) + "\n"
    return new_text, ids


def verify(report, ids):
    """script_purity 的 JSON 报告里每个 id 都必须以违规出现。"""
    found = set()
    per_lang = (report or {}).get("per_lang") or []
    for pl in per_lang:
        for smp in pl.get("samples") or []:
            blob = json.dumps(smp, ensure_ascii=False)
            for cid in ids:
                if cid in blob:
                    found.add(cid)
    missing = [c for c in ids if c not in found]
    return (not missing), missing


def strip(text):
    """剥离含金丝雀标记的整行（注入是成对的 old/new 两行）。"""
    kept, removed = [], 0
    for ln in text.splitlines():
        if CANARY_RE.search(ln):
            removed += 1
            continue
        kept.append(ln)
    return "\n".join(kept) + ("\n" if kept else ""), removed


def _build_fixture(root):
    """干净越文行 + 界面 strings 形态，全白名单内。"""
    d = os.path.join(root, "tl", CANARY_LANG, "scripts")
    os.makedirs(d)
    body = (
        'translate vi_VN strings:\n'
        '\n'
        '    # game/script.rpy:1\n'
        '    old "Xin chao"\n'
        '    new "Xin ch\u00e0o"\n'
        '    old "Cam on"\n'
        '    new "C\u1ea3m \u01a1n b\u1ea1n"\n'
        '\n'
        '# game/script.rpy:7\n'
        '# label start:\n'
        'old "Hen gap lai"\n'
        'new "H\u1eb9n g\u1eb7p l\u1ea1i"\n'
    )
    p = os.path.join(d, "day01.rpy")
    io.open(p, "w", encoding="utf-8", newline="\n").write(body)
    return p


def selftest():
    """夹具暗埋 2 条已知泄漏行 -> 扫描必须全抓；抓不到判本轮作废；出报告前剥离。"""
    lines = []
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import script_purity

    tmp = tempfile.mkdtemp(prefix="canary_selftest_")
    ok = True
    try:
        fixture = _build_fixture(tmp)
        text = io.open(fixture, encoding="utf-8").read()
        text, ids = inject(text, CANARY_LANG, n=2)
        io.open(fixture, "w", encoding="utf-8", newline="\n").write(text)
        lines.append("injected %d canary(ies): %s" % (len(ids), ",".join(ids)))

        report = script_purity.scan_tl(os.path.join(tmp, "tl"),
                                       config=_load_config(),
                                       langs=[CANARY_LANG])
        caught, missing = verify(report, ids)
        lines.append("verify: caught=%s missing=%s" % (caught, missing or "-"))
        if not caught:
            lines.append("CANARY NOT FULLY CAUGHT -> round VOID (本轮作废)")
            ok = False
        vi = [p for p in report["per_lang"] if p["lang"] == "vi"]
        n_viol_on_clean = 0
        if vi:
            n_viol_on_clean = vi[0]["violations"] - len(ids)
        lines.append("violations beyond canaries: %d (expect 0 on clean fixture)"
                     % n_viol_on_clean)
        if n_viol_on_clean != 0:
            ok = False

        # 出报告前必须剥离：报告样本与夹具文本都不留金丝雀内容
        cleaned, removed = strip(text)
        lines.append("strip: removed %d line(s), marker residue=%d"
                     % (removed, len(CANARY_RE.findall(cleaned))))
        if removed != 2 * len(ids) or CANARY_RE.search(cleaned):
            ok = False
        for pl in report["per_lang"]:
            for smp in pl.get("samples") or []:
                if CANARY_RE.search(json.dumps(smp, ensure_ascii=False)):
                    smp["excerpt"] = "[CANARY-STRIPPED]"
                    smp["context"] = "[CANARY-STRIPPED]"
        lines.append("report samples stripped of canary content")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        lines.append("temp fixture removed")
    lines.append("CANARY SELFTEST PASS" if ok else "CANARY SELFTEST FAILED")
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
    print(json.dumps({"ok": False,
                      "error": "canary.py is a library + --selftest only"},
                     ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
