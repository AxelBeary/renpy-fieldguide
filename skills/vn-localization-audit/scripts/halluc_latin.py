# -*- coding: utf-8 -*-
r"""
halluc_latin.py -- M23 hallucinated-latin-string detector (READ-ONLY, advisory).

SCOPE (what this gate manages)
    Detects latin word tokens that a translator appears to have INVENTED into a
    th_TH / ko_KR translation line: a latin token that appears neither in the
    same block's source (old / `# comment` source line) nor anywhere in the
    source-side corpus (game/scripts + every language's source-side text), and
    is not on the built-in / whitelist exemption list. Such a token is a
    candidate hallucination (e.g. an English word fabricated where the source
    had none). Output is labelled "待人工确认" (needs human confirmation): this
    is an ADVISORY gate, it never auto-decides, never modifies anything.

STRICT LANGUAGE SCOPE (hard requirement)
    ONLY th_TH and ko_KR are scanned. The judgement MUST NOT use a "does the
    line contain CJK" style test (a script-system-centric heuristic proven by
    the MTool family defect to mis-kill non-CJK languages). Instead it uses a
    source-corpus membership test: a latin token is suspicious iff it is absent
    from the source side. This is language-neutral in its logic and simply
    happens to be applied to the two languages whose scripts are non-latin
    (Thai / Hangul), where an invented latin token is most visible.

DOES NOT MANAGE (known limits)
    * Not a translation-quality or grammar judgement (that is the native-speaker
      sub-agents' job).
    * Does not read/write any .rpy; pure read.
    * Interpolation [var] and inline {tag=...} parameters are stripped before
      token extraction (they are code, not prose), so font filenames such as
      AlibabaPuHuiTi / otf inside {font=...} are NOT flagged.
    * Legitimate proper-noun transliterations (e.g. romanized staff names in a
      credits block) WILL be reported as candidates -- that is intended: a human
      confirms them. This gate never self-exempts; exemption is a ruling.

INPUTS / OUTPUTS
    --tl <tl dir>          project game/tl (auto-probed relative; no abs path)
    --source <dir>         source chapter dir (default <game>/scripts)
    --langs                comma list (default th_TH,ko_KR)
    --whitelist <json>     optional whitelist.json -> extra exempt latin tokens
    --exempt <tok,...>     optional extra exempt tokens
    --json <path>          optional machine-readable output
    --selftest             prove the gate CAN hit on a built-in bad sample

EXIT CODES
    0  scan completed (advisory; candidates may or may not exist) OR selftest passed
    1  selftest FAILED (the gate cannot prove it can hit -> zero-hit untrustworthy)
    2  usage/config error (tl dir missing, no target langs)
"""
import argparse
import collections
import io
import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DEFAULT_LANGS = ["th_TH", "ko_KR"]
# Built-in exempt latin tokens (engine/brand/interjection/common UI), lowercased.
BUILTIN_EXEMPT = {
    "renpy", "ren", "py", "ok", "okay", "app", "iap", "id", "os", "ios",
    "android", "steam", "switch", "ps4", "xbox", "pc", "dlc", "sdk", "http",
    "https", "www", "com", "org", "net", "bgm", "sfx", "cg", "vo", "se", "ui",
    "hp", "mp", "lv", "exp", "boss", "vs", "etc", "am", "pm", "the", "and",
    "spacebar", "guide", "start", "load", "save", "menu", "config", "skip",
    "auto", "backlog", "quick", "preferences", "about", "help", "quit",
}

TRANS_RE = re.compile(r'^\s*translate\s+(\S+)\s+(\S+)\s*:')
STRINGS_RE = re.compile(r'^\s*translate\s+\S+\s+strings\s*:')
OLDNEW_RE = re.compile(r'^\s*(old|new)\s+"((?:\\.|[^"\\])*)"')
SAY_RE = re.compile(r'^(\s*)(?:(?:"([^"]*)"|[A-Za-z_][\w\.]*)\s+)?"((?:\\.|[^"\\])*)"')
COMMENT_SRC_RE = re.compile(r'^#\s*(?:([A-Za-z_]\w*)\s+)?"(.*)"\s*$')
LATIN_TOKEN_RE = re.compile(r'[A-Za-z]{2,}')
TAG_RE = re.compile(r'\{[^{}]*\}')          # inline {tag=...} / {/tag}
INTERP_RE = re.compile(r'\[[^\[\]]*\]')      # [var] interpolation


def read_lines(path):
    try:
        with io.open(path, encoding="utf-8-sig") as f:
            return f.read().split("\n")
    except OSError:
        return None


def strip_code(text):
    """Remove interpolation [..] and inline tags {..} and [[ escapes -> prose only."""
    t = text.replace("[[", "").replace("{{", "")
    t = TAG_RE.sub(" ", t)
    t = INTERP_RE.sub(" ", t)
    return t


def latin_tokens(text):
    return LATIN_TOKEN_RE.findall(strip_code(text))


def iter_lang_rpy(tl, lang):
    base = os.path.join(tl, lang)
    if not os.path.isdir(base):
        return
    for dp, _dn, fns in os.walk(base):
        for fn in sorted(fns):
            if fn.endswith(".rpy"):
                p = os.path.join(dp, fn)
                yield p, os.path.relpath(p, tl)


def build_source_universe(source_dir, tl, langs):
    """latin tokens (lowercased) present on the SOURCE side: source chapters +
    every `old` line + every `# comment` source line across all langs."""
    uni = set()
    if source_dir and os.path.isdir(source_dir):
        for fn in sorted(os.listdir(source_dir)):
            if not fn.endswith(".rpy"):
                continue
            for raw in (read_lines(os.path.join(source_dir, fn)) or []):
                for tok in LATIN_TOKEN_RE.findall(raw):
                    uni.add(tok.lower())
    for lang in langs:
        for path, rel in iter_lang_rpy(tl, lang):
            in_strings = False
            for raw in (read_lines(path) or []):
                s = raw.strip()
                if STRINGS_RE.match(raw):
                    in_strings = True; continue
                if TRANS_RE.match(raw):
                    in_strings = False; continue
                if s.startswith("#"):
                    mc = COMMENT_SRC_RE.match(s)
                    if mc:
                        for tok in latin_tokens(mc.group(2)):
                            uni.add(tok.lower())
                    continue
                if in_strings:
                    m = OLDNEW_RE.match(raw)
                    if m and m.group(1) == "old":
                        for tok in latin_tokens(m.group(2)):
                            uni.add(tok.lower())
    return uni


def load_whitelist_tokens(path):
    toks = set()
    if not path or not os.path.isfile(path):
        return toks
    try:
        with io.open(path, encoding="utf-8") as f:
            w = json.load(f)
    except (ValueError, OSError):
        return toks
    wl = w.get("whitelist", w)
    if isinstance(wl, dict):
        for _short, items in wl.items():
            if not isinstance(items, list):
                continue
            for it in items:
                txt = it.get("text") if isinstance(it, dict) else (it if isinstance(it, str) else None)
                if txt:
                    for tok in LATIN_TOKEN_RE.findall(txt):
                        toks.add(tok.lower())
    return toks


def scan_lang(tl, lang, universe, exempt):
    """Return (candidates Counter{token:count}, samples[(rel,line,token,text)])."""
    cand = collections.Counter()
    samples = []
    for path, rel in iter_lang_rpy(tl, lang):
        in_strings = False
        for idx, raw in enumerate(read_lines(path) or [], 1):
            s = raw.strip()
            if STRINGS_RE.match(raw):
                in_strings = True; continue
            if TRANS_RE.match(raw):
                in_strings = False; continue
            if not s or s.startswith("#"):
                continue
            text = None
            if in_strings:
                m = OLDNEW_RE.match(raw)
                if m and m.group(1) == "new":
                    text = m.group(2)
            else:
                m = SAY_RE.match(raw)
                if m and m.group(3) is not None:
                    text = m.group(3)
            if text is None:
                continue
            for tok in latin_tokens(text):
                lt = tok.lower()
                if lt in universe or lt in exempt:
                    continue
                cand[tok] += 1
                if len(samples) < 40:
                    samples.append((rel, idx, tok, text[:70]))
    return cand, samples


def run_scan(args):
    tl = os.path.abspath(args.tl)
    if not os.path.isdir(tl):
        print("[halluc_latin] tl dir not found: %s" % tl)
        return 2
    langs = [x.strip() for x in (args.langs or ",".join(DEFAULT_LANGS)).split(",") if x.strip()]
    # hard scope guard: only non-latin-script target langs make sense here
    langs = [lg for lg in langs if lg in DEFAULT_LANGS] or DEFAULT_LANGS
    game = os.path.dirname(tl)
    source_dir = os.path.abspath(args.source) if args.source else os.path.join(game, "scripts")
    universe = build_source_universe(source_dir, tl, langs)
    exempt = set(BUILTIN_EXEMPT) | load_whitelist_tokens(args.whitelist)
    for tok in (args.exempt or "").split(","):
        if tok.strip():
            exempt.add(tok.strip().lower())

    print("=" * 72)
    print("M23 hallucinated-latin detector (ADVISORY / 待人工确认)")
    print("  langs(strict)   : %s" % ",".join(langs))
    print("  source universe : %d latin tokens (from %s + source-side old/# lines)"
          % (len(universe), source_dir))
    print("  exempt tokens   : %d (builtin + whitelist + --exempt)" % len(exempt))
    print("=" * 72)
    payload = {}
    total_distinct = total_occ = 0
    for lang in langs:
        cand, samples = scan_lang(tl, lang, universe, exempt)
        total_distinct += len(cand)
        total_occ += sum(cand.values())
        print("\n== %s == candidates: %d distinct / %d occurrences"
              % (lang, len(cand), sum(cand.values())))
        for rel, idx, tok, text in samples:
            print("   %s:L%d tok=%r | %s" % (rel, idx, tok, text))
        payload[lang] = {
            "distinct": len(cand), "occurrences": sum(cand.values()),
            "tokens": dict(cand.most_common()),
            "samples": [{"file": r, "line": i, "token": t, "text": x} for r, i, t, x in samples],
        }
    print("\n" + "=" * 72)
    print("TOTAL candidates (待人工确认, advisory): %d distinct / %d occurrences"
          % (total_distinct, total_occ))
    print("NOTE: hits inside an already-adjudicated block (e.g. credits) or a")
    print("      legitimate proper-noun transliteration are for a human to confirm;")
    print("      this gate NEVER self-exempts -- exemption is a ruling.")
    if args.json:
        with io.open(args.json, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"langs": langs, "universe_size": len(universe),
                       "total_distinct": total_distinct, "total_occurrences": total_occ,
                       "per_lang": payload}, f, ensure_ascii=False, indent=1)
        print("JSON written: %s" % os.path.abspath(args.json))
    return 0


# ------------------------------------------------------------------ selftest
SELFTEST_SRC = u'label day01:\n    e "Hello world"\n    e "Good morning"\n'
SELFTEST_TL_BAD = (
    u'translate th_TH day01_a:\n'
    u'    # e "Hello world"\n'
    u'    e "\u0e2a\u0e27\u0e31\u0e2a\u0e14\u0e35 Zoltan"\n')          # Zoltan invented
SELFTEST_TL_OK = (
    u'translate th_TH day01_b:\n'
    u'    # e "Good morning"\n'
    u'    e "\u0e2a\u0e27\u0e31\u0e2a\u0e14\u0e35\u0e22\u0e32\u0e21\u0e40\u0e0a\u0e49\u0e32 OK"\n')  # OK exempt
SELFTEST_TL_TAG = (
    u'translate th_TH strings:\n'
    u'    old "\u5236\u4f5c"\n'
    u'    new "{font=AlibabaPuHuiTi-3-45-Light.otf}\u0e2a\u0e27\u0e31\u0e2a\u0e14\u0e35{/font}"\n')  # tag stripped


def selftest():
    import tempfile
    import shutil
    tmp = tempfile.mkdtemp(prefix="halluc_latin_selftest_")
    try:
        game = os.path.join(tmp, "game")
        os.makedirs(os.path.join(game, "scripts"))
        os.makedirs(os.path.join(game, "tl", "th_TH"))
        with io.open(os.path.join(game, "scripts", "day01.rpy"), "w", encoding="utf-8", newline="\n") as f:
            f.write(SELFTEST_SRC)
        with io.open(os.path.join(game, "tl", "th_TH", "bad.rpy"), "w", encoding="utf-8", newline="\n") as f:
            f.write(SELFTEST_TL_BAD)
        with io.open(os.path.join(game, "tl", "th_TH", "ok.rpy"), "w", encoding="utf-8", newline="\n") as f:
            f.write(SELFTEST_TL_OK + SELFTEST_TL_TAG)
        tl = os.path.join(game, "tl")
        universe = build_source_universe(os.path.join(game, "scripts"), tl, ["th_TH"])
        exempt = set(BUILTIN_EXEMPT)
        cand, samples = scan_lang(tl, "th_TH", universe, exempt)
        bad = 0
        checks = [
            ("invented latin 'Zoltan' MUST be flagged", cand.get("Zoltan", 0) >= 1),
            ("exempt 'OK' MUST NOT be flagged", cand.get("OK", 0) == 0),
            ("{font=} tag token 'AlibabaPuHuiTi' MUST NOT be flagged",
             cand.get("AlibabaPuHuiTi", 0) == 0 and cand.get("otf", 0) == 0),
            ("source-present 'Hello'/'world' not flagged as they are in universe",
             cand.get("Hello", 0) == 0),
        ]
        print("=== halluc_latin.py selftest (built-in bad sample) ===")
        for label, ok in checks:
            print("  [%s] %s" % ("PASS" if ok else "FAIL", label))
            if not ok:
                bad += 1
        print("  candidates detected: %s" % dict(cand))
        print("selftest: %s" % ("ALL PASS -- gate can hit" if bad == 0
                                else "%d FAILED -- gate has a blind spot" % bad))
        return 0 if bad == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description="M23 hallucinated-latin detector (advisory)")
    ap.add_argument("--tl", help="project game/tl dir")
    ap.add_argument("--source", help="source chapter dir (default <game>/scripts)")
    ap.add_argument("--langs", help="comma list (strict default th_TH,ko_KR)")
    ap.add_argument("--whitelist", help="whitelist.json for extra exempt tokens")
    ap.add_argument("--exempt", help="extra exempt latin tokens, comma-separated")
    ap.add_argument("--json", help="machine-readable output path")
    ap.add_argument("--selftest", action="store_true", help="prove the gate can hit")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if not args.tl:
        ap.error("--tl is required (or use --selftest)")
    return run_scan(args)


if __name__ == "__main__":
    sys.exit(main())
