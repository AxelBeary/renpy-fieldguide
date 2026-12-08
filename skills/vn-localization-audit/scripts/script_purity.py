# -*- coding: utf-8 -*-
"""14 语 Unicode 区块白名单扫描（X4 门禁；报告级，默认只报告不改文件）。

判据（2026-10-16 采纳）：剥离 {tag}／[slot]／登记专名后逐字符查 Unicode 区块，
不在该语 allowed 清单里＝违规。E3 实测教训：泄漏的异文字母在真实字体里会**正常
显示**（不是方块），所以这道铁栅栏是唯一确定性的防线，危害模式＝"整段俄文混
过去不被人眼察觉"。

口径（硬性）：
- 区块违规一律"报告"级（调用方记 WARN），**不许自动拦截**、不许自动改写；
- 任何语都不许静默跳过：白名单没配置的语向照样入报告（configured=false，
  计数不清零）；
- 扫描前先 --selftest（canary 金丝雀自证）：夹具暗埋 2 条已知泄漏行，扫描必须
  全抓，抓不到判本轮作废；出报告前金丝雀内容必须剥离。

stdout JSON 契约：结果走 stdout、日志走 stderr；顶层 "ok"；参数错误
{"ok": false, "error": ...} 退出码 1。退出码 0 = 扫描完成（违规是报告级）。

用法：
  python script_purity.py --tl <game/tl> [--langs vi_VN,ja_JP] [--config <json>]
                          [--terms <whitelist.json|词表.txt>] [--json <out>]
  python script_purity.py --selftest
"""
import io
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

TAG_RE = re.compile(r"\{[^{}]*\}")          # Ren'Py 文本标签 {w} {i}...{/i}
SLOT_RE = re.compile(r"\[[^\]]*\]")         # 插值槽 [varname] ...
OLD_RE = re.compile(r'^\s*old\s+"((?:[^"\\]|\\.)*)"\s*$')
NEW_RE = re.compile(r'^\s*new\s+"((?:[^"\\]|\\.)*)"\s*$')
PAIR_RE = re.compile(r'^\s*"((?:[^"\\]|\\.)*)"\s+"((?:[^"\\]|\\.)*)"\s*$')
SAMPLE_CAP = 50                             # 每语样本上限（计数永不封顶）


def load_config(path):
    doc = json.load(io.open(path, encoding="utf-8-sig"))
    regions = sorted((int(a), int(b), name)
                     for name, (a, b) in doc["regions"].items())
    langs = doc["languages"]
    return regions, langs


def block_of(cp, regions):
    for a, b, name in regions:
        if a <= cp <= b:
            return name
    return "Unassigned/Other"


def match_lang(dir_name, langs):
    low = dir_name.lower()
    for key, ent in langs.items():
        for d in ent.get("dirs", []):
            if d.lower() == low:
                return key, ent
    return None, None


def load_terms(path):
    """登记专名/术语剥离表。吃三种形状：JSON 列表、{"terms": [...]}、
    {"langs": {lang: {forms/terms: [...]}}}、纯文本一行一词。解析不了按
    未解析计数报告（terms_source=unparsed），绝不静默当零。"""
    if not path or not os.path.isfile(path):
        return [], "none"
    try:
        doc = json.load(io.open(path, encoding="utf-8-sig"))
    except Exception:
        try:
            terms = [ln.strip() for ln in io.open(path, encoding="utf-8-sig")
                     if ln.strip() and not ln.startswith("#")]
            return terms, ("file:" + os.path.basename(path) if terms else "empty")
        except Exception:
            return [], "unparsed"
    terms = []

    def walk(o):
        if isinstance(o, str) and o.strip():
            terms.append(o.strip())
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, dict):
            for k, v in o.items():
                if k in ("terms", "forms", "proper_nouns", "inflections"):
                    walk(v)
                elif isinstance(v, (dict, list)):
                    walk(v)
    walk(doc)
    terms = sorted(set(t for t in terms if len(t) >= 2))
    return terms, ("file:" + os.path.basename(path) if terms else "empty")


def _unescape(s):
    return s.replace('\\"', '"').replace("\\\\", "\\")


def extract_translations(text):
    """从 tl .rpy 文本抽译文串：old/new 两行对、strings 块同行双引号对。
    返回 [(line_no, translation)]。其余行不属译文，不并入口径。"""
    out = []
    pending_old = False
    for i, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = OLD_RE.match(line)
        if m:
            pending_old = True
            continue
        m = NEW_RE.match(line)
        if m:
            pending_old = False
            out.append((i, _unescape(m.group(1))))
            continue
        m = PAIR_RE.match(line)
        if m:
            out.append((i, _unescape(m.group(2))))
            continue
        pending_old = False
    return out


def strip_for_check(s, terms):
    s = TAG_RE.sub("", s)
    s = SLOT_RE.sub("", s)
    for t in terms:
        s = s.replace(t, "")
    return s


def scan_tl(tl_dir, config=None, langs=None, terms=None, rel_root=None):
    """主扫描：返回报告 dict（含 per_lang；每个 tl 子语言目录必出现——
    配置外的语向 configured=false 照报，绝不静默跳过）。"""
    if config is None:
        here = os.path.dirname(os.path.abspath(__file__))
        config = json.load(io.open(os.path.join(here, "blocks_config.json"),
                                   encoding="utf-8-sig"))
    regions = sorted((int(a), int(b), name)
                     for name, (a, b) in config["regions"].items())
    langs_cfg = config["languages"]
    terms = terms or []
    rel_root = rel_root or tl_dir
    per_lang = []
    tot = {"files": 0, "translations": 0, "violations": 0}
    sel = set(langs or [])
    if not os.path.isdir(tl_dir):
        return {"ok": False, "error": "tl dir not found: %s" % tl_dir,
                "per_lang": [], "counts": dict(tot, langs_scanned=0,
                                               langs_unconfigured=0)}
    for name in sorted(os.listdir(tl_dir)):
        d = os.path.join(tl_dir, name)
        if not os.path.isdir(d):
            continue
        if sel and name not in sel and name.replace("_", "-") not in sel:
            continue
        key, ent = match_lang(name, langs_cfg)
        entry = {"lang": name, "key": key or "-",
                 "configured": ent is not None,
                 "files": 0, "translations": 0, "violations": 0,
                 "unclassified_chars": 0,
                 "by_block": {}, "samples": []}
        allowed = set(ent["allowed"]) if ent else set()
        for root, _dirs, files in os.walk(d):
            for fn in sorted(files):
                if not fn.endswith(".rpy"):
                    continue
                fp = os.path.join(root, fn)
                entry["files"] += 1
                tot["files"] += 1
                try:
                    text = io.open(fp, encoding="utf-8", errors="replace").read()
                except OSError:
                    continue
                rel = os.path.relpath(fp, rel_root).replace(os.sep, "/")
                for ln, trans in extract_translations(text):
                    entry["translations"] += 1
                    tot["translations"] += 1
                    cleaned = strip_for_check(trans, terms)
                    for ch in cleaned:
                        if ch.isspace():
                            continue
                        if ent is None:
                            # 白名单未配置的语向：不许静默跳过（逐字符计数入报），
                            # 但不冒充违规——违规只对已配置语向有意义
                            entry["unclassified_chars"] += 1
                            continue
                        blk = block_of(ord(ch), regions)
                        if blk in allowed:
                            continue
                        entry["violations"] += 1
                        tot["violations"] += 1
                        entry["by_block"][blk] = entry["by_block"].get(blk, 0) + 1
                        if len(entry["samples"]) < SAMPLE_CAP:
                            entry["samples"].append({
                                "file": rel, "line": ln, "block": blk,
                                "char": "U+%04X" % ord(ch),
                                "excerpt": cleaned[:60]})
        per_lang.append(entry)
    n_unconf = sum(1 for p in per_lang if not p["configured"])
    tot["unclassified_chars"] = sum(p["unclassified_chars"] for p in per_lang)
    return {"ok": True, "mode": "report-only",
            "counts": dict(tot, langs_scanned=len(per_lang),
                           langs_unconfigured=n_unconf,
                           terms_stripped=len(terms)),
            "per_lang": per_lang}


def selftest():
    """canary 金丝雀自证（本批只在本步上自证）：2 条泄漏必须全抓。"""
    lines = []
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import canary
    ok, clines = canary.selftest()
    lines.extend(clines)
    # 反向对照（判成因）：确认金丝雀语向的扫描配置真的生效（configured=true）
    config = json.load(io.open(os.path.join(here, "blocks_config.json"),
                               encoding="utf-8-sig"))
    key, ent = match_lang(canary.CANARY_LANG, config["languages"])
    lines.append("canary lang %s -> config key=%s configured=%s"
                 % (canary.CANARY_LANG, key, ent is not None))
    if ent is None:
        ok = False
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

    tl = langs = cfg = terms_path = out_path = None
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--tl" and i + 1 < len(args):
            tl = args[i + 1]; i += 2
        elif a == "--langs" and i + 1 < len(args):
            langs = [x.strip() for x in args[i + 1].split(",") if x.strip()]; i += 2
        elif a == "--config" and i + 1 < len(args):
            cfg = args[i + 1]; i += 2
        elif a == "--terms" and i + 1 < len(args):
            terms_path = args[i + 1]; i += 2
        elif a == "--json" and i + 1 < len(args):
            out_path = args[i + 1]; i += 2
        else:
            print(json.dumps({"ok": False, "error": "unknown arg: %s" % a},
                             ensure_ascii=False))
            return 1
    if not tl:
        print(json.dumps({"ok": False, "error": "--tl <game/tl> required "
                          "(or --selftest)"}, ensure_ascii=False))
        return 1
    if not os.path.isdir(tl):
        # 防假绿灯：路径不存在必须报错退出
        print(json.dumps({"ok": False, "error": "tl dir not found: %s" % tl},
                         ensure_ascii=False))
        return 1
    try:
        if cfg:
            config = json.load(io.open(cfg, encoding="utf-8-sig"))
        else:
            here = os.path.dirname(os.path.abspath(__file__))
            config = json.load(io.open(os.path.join(here, "blocks_config.json"),
                                       encoding="utf-8-sig"))
    except Exception as exc:
        print(json.dumps({"ok": False, "error": "config load failed: %s" % exc},
                         ensure_ascii=False))
        return 1
    terms, terms_source = load_terms(terms_path)
    if terms_source == "unparsed":
        sys.stderr.write("[script_purity] terms file unparsed -> 0 terms stripped "
                         "(counted, not silent)\n")
    doc = scan_tl(tl, config=config, langs=langs, terms=terms, rel_root=os.path.dirname(tl))
    doc["terms_source"] = terms_source
    if out_path:
        # 报告落盘由脚本自己 write_text(encoding="utf-8")
        io.open(out_path, "w", encoding="utf-8", newline="\n").write(
            json.dumps(doc, ensure_ascii=False, indent=1))
        doc["out"] = os.path.abspath(out_path)
    print(json.dumps(doc, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
