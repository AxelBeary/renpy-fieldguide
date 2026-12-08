# -*- coding: utf-8 -*-
r"""
wiring_check.py -- M20 UNWIRED fact-source field reconciliation (READ-ONLY).

SCOPE (what this gate manages)
    Lists fields that are DEFINED in a fact-source registry (e.g.
    punct_registry.json) but have NO consumer -- i.e. no wrapped tool reads that
    field. A defined-but-unread field is a "half-wired fact-source": someone
    registered data that nothing acts on, so it silently rots (drifts out of
    date, misleads a reader into thinking it is enforced). This gate makes that
    visible. It reports; it NEVER deletes a field and NEVER edits the registry
    or any consumer (hard requirement: report-only, do not auto-fix fields, do
    not overwrite/rewrite the punctuation registry).

DOES NOT MANAGE (known limits)
    * Does not judge whether an unwired field SHOULD be wired or deleted -- that
      is a ruling for the user. It only reports the fact.
    * Does not validate the field VALUES (that is termdb/punct_guard's job).
    * Which consumer wires a field is printed as evidence (`read-by=...`), so every
      verdict can be falsified by hand.
    * Consumer detection is PER FIELD and PER CONSUMER FILE, not a blob search: a
      field counts as read only where the quoted key reads an object that is
      data-flow-reachable from a JSON document loaded in that same file
      (`prof["field"]` / `prof.get("field", ...)` after `json.load` /
      `load_registry(...)` / `for lang, prof in doc.items()` / `prof = doc[lang]`).
      A quoted key that is only a dict-literal key, or a read on an unrelated
      object (termdb entries, safewrite result dicts), does NOT wire a registry
      field -- that is exactly how some other tool's unrelated `"status"` used to
      fake [WIRED] for the registry's `status` field.
    * A declared-but-missing consumer is NEVER dropped quietly: it is named on
      stdout and the run exits 2, because a silently shortened consumer list
      cannot prove anything.
      readability defect worth surfacing.

INPUTS / OUTPUTS
    --registry <json>      fact-source registry to audit (e.g. punct_registry.json)
    --consumers <a.py,b.py> consumer scripts judged by per-field registry reads
    --json <path>          machine-readable output (list of unwired fields)
    --selftest             prove the gate CAN flag an unwired field

EXIT CODES
    0  scan completed (advisory; unwired fields may or may not exist) OR selftest passed
    1  selftest FAILED (cannot prove it can hit -> zero-hit untrustworthy)
    2  usage/config error (registry missing/unreadable; no consumer declared; a
       declared consumer path missing/unreadable/unparsable -> verdict unusable)

OUTPUT CONTRACT (for audit_all double-path cross-check)
    Text summary line:  `unwired_fields=N`
    --json payload:     {"unwired": [...], "wired": [...]}  -> len(unwired)==N
"""
import argparse
import ast
import collections
import contextlib
import io
import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def load_registry(path):
    if not path or not os.path.isfile(path):
        return None
    try:
        with io.open(path, encoding="utf-8") as f:
            return json.load(f)
    except (ValueError, OSError):
        return None


def collect_fields(doc):
    """{field_name: [lang entries that define it]} skipping _meta keys."""
    fields = collections.defaultdict(list)
    if not isinstance(doc, dict):
        return fields
    for lang, prof in doc.items():
        if lang.startswith("_") or not isinstance(prof, dict):
            continue
        for k in prof.keys():
            if k.startswith("_"):
                continue
            fields[k].append(lang)
    return fields


def read_consumers(paths):
    """(sources {path: text}, missing [path]).

    Declared-but-absent / unreadable paths come back in `missing` instead of
    vanishing from the list, so the caller has to name them and refuse to judge.
    """
    sources, missing = {}, []
    for p in paths:
        if not p:
            continue
        try:
            sources[p] = io.open(p, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError, ValueError):
            missing.append(p)
    return sources, missing


def _base_name(node):
    """Innermost Name id of `a`, `a.b`, `a[k]`, `a(...)`; None otherwise."""
    while True:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, (ast.Attribute, ast.Subscript, ast.Starred)):
            node = node.value
        elif isinstance(node, ast.Call):
            node = node.func
        else:
            return None


def _is_json_load(call):
    f = call.func
    return (isinstance(f, ast.Attribute) and f.attr in ("load", "loads")
            and isinstance(f.value, ast.Name) and f.value.id == "json")


def _loop_names(target):
    if isinstance(target, (ast.Tuple, ast.List)):
        return [n.id for n in target.elts if isinstance(n, ast.Name)]
    return [target.id] if isinstance(target, ast.Name) else []


def _json_producing_funcs(tree):
    """Local function names whose body loads JSON, directly or transitively."""
    funcs = [n for n in ast.walk(tree)
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    known = set()
    for f in funcs:
        if any(isinstance(x, ast.Call) and _is_json_load(x) for x in ast.walk(f)):
            known.add(f.name)
    changed = True
    while changed:
        changed = False
        for f in funcs:
            if f.name in known:
                continue
            for x in ast.walk(f):
                if isinstance(x, ast.Call) and _base_name(x.func) in known:
                    known.add(f.name)
                    changed = True
                    break
    return known


def field_reads(text):
    """(fields actually read, parsed_ok) -- see the per-field rule in the header.

    Registry-derived names are tracked to a fixpoint over: json.load / producer-call
    assignments, `for k, v in <derived>.items()` (statement and comprehension form),
    `prof = <derived>[k]`, and parameters of local functions called with a derived
    name. Only subscript / .get / .pop / .setdefault keys on those names count, so a
    same-named key on an unrelated dict never wires a registry field.
    """
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return set(), False
    producers = _json_producing_funcs(tree)
    funcs = {f.name: f for f in ast.walk(tree)
             if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))}
    derived = set()
    changed = True
    while changed:
        changed = False
        for node in ast.walk(tree):
            grown = set()
            if isinstance(node, ast.Assign):
                val = node.value
                hit = isinstance(val, ast.Call) and (
                    _is_json_load(val) or _base_name(val.func) in producers)
                hit = hit or (isinstance(val, ast.Subscript)
                              and _base_name(val.value) in derived)
                if hit:
                    grown |= {t.id for t in node.targets if isinstance(t, ast.Name)}
            elif isinstance(node, (ast.For, ast.AsyncFor)):
                if _base_name(node.iter) in derived:
                    grown |= set(_loop_names(node.target))
            elif isinstance(node, ast.comprehension):
                if _base_name(node.iter) in derived:
                    grown |= set(_loop_names(node.target))
            elif isinstance(node, ast.Call):
                f = funcs.get(_base_name(node.func))
                if f is not None:
                    params = [a.arg for a in f.args.args if a.arg != "self"]
                    for i, arg in enumerate(node.args):
                        if i < len(params) and _base_name(arg) in derived:
                            grown.add(params[i])
                    for kw in node.keywords:
                        if kw.arg in params and _base_name(kw.value) in derived:
                            grown.add(kw.arg)
            new = grown - derived
            if new:
                derived |= new
                changed = True
    reads = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript):
            if _base_name(node.value) in derived \
                    and isinstance(node.slice, ast.Constant) \
                    and isinstance(node.slice.value, str):
                reads.add(node.slice.value)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr in ("get", "pop", "setdefault") \
                and _base_name(node.func.value) in derived:
            if node.args and isinstance(node.args[0], ast.Constant) \
                    and isinstance(node.args[0].value, str):
                reads.add(node.args[0].value)
    return reads, True
def run_check(args):
    doc = load_registry(args.registry)
    if doc is None:
        print("[wiring_check] registry missing/unreadable: %s" % args.registry)
        return 2
    consumers = [x.strip() for x in (args.consumers or "").split(",") if x.strip()]
    if not consumers:
        print("[wiring_check] NO consumer declared -> every field would be UNWIRED by "
              "vacuity; pass --consumers (or use --selftest)")
        return 2
    sources, missing = read_consumers(consumers)
    for p in missing:
        print("[MISSING CONSUMER] declared but not readable: %s" % p)
    parsed = {}
    broken = []
    for p, text in sorted(sources.items()):
        keys, ok = field_reads(text)
        if ok:
            parsed[p] = keys
        else:
            broken.append(p)
    for p in broken:
        print("[UNPARSABLE CONSUMER] %s" % p)
    if missing or broken:
        print("[wiring_check] consumer set INCOMPLETE -> wiring verdict UNTRUSTWORTHY "
              "(fix the table; never judge from a silently shortened list)")
        return 2
    fields = collect_fields(doc)
    present = sorted(parsed)
    wired, unwired = [], []            # [(field, [readers])]
    for fld in sorted(fields):
        readers = sorted(os.path.basename(p) for p in parsed if fld in parsed[p])
        (wired if readers else unwired).append((fld, readers))

    print("=" * 72)
    print("M20 UNWIRED fact-source field reconciliation (READ-ONLY, report-only)")
    print("  registry  : %s" % args.registry)
    print("  consumers : %s" % (", ".join(os.path.basename(p) for p in present) or "NONE"))
    print("  fields    : %d defined across language entries" % len(fields))
    print("=" * 72)
    for fld, readers in wired:
        print("  [WIRED]   %-22s langs=%s  read-by=%s"
              % (fld, ",".join(fields[fld]), ",".join(readers)))
    for fld, _ in unwired:
        print("  [UNWIRED] %-22s langs=%s  <-- defined but NO consumer reads it"
              % (fld, ",".join(fields[fld])))
    print("-" * 72)
    print("unwired_fields=%d" % len(unwired))
    print("NOTE: report-only. This gate does NOT delete/rewrite any field;")
    print("      whether to wire or drop an unwired field is a user ruling.")
    if args.json:
        with io.open(args.json, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"registry": args.registry,
                       "consumers": [os.path.basename(p) for p in present],
                       "wired": [fld for fld, _ in wired],
                       "read_by": dict((fld, r) for fld, r in wired),
                       "unwired": [{"field": fld, "langs": fields[fld]} for fld, _ in unwired],
                       "unwired_count": len(unwired)}, f, ensure_ascii=False, indent=1)
        print("JSON written: %s" % os.path.abspath(args.json))
        print("JSON written: %s" % os.path.abspath(args.json))
    return 0


# ------------------------------------------------------------------ selftest
SELFTEST_REGISTRY = {
    "_comment": "meta",
    "xx_XX": {"ellipsis": "\u2026", "basis": "b", "quotes": ["\u201c", "\u201d"]},
    "yy_YY": {"ellipsis": "...", "basis": "b2"},
}
SELFTEST_CONSUMER = (
    "import json\n"
    "DATA = json.load(open('x.json'))\n"
    "OUT = load(DATA)\n"
    "def load(doc):\n"
    "    out = {}\n"
    "    for lang, prof in doc.items():\n"
    "        out[lang] = {'e': prof['ellipsis'], 'b': prof.get('basis','')}\n"
    "    return out\n"
)
# Registry that declares the trace-only field `status` (see punct-registry-schema.md).
SELFTEST_REGISTRY_STATUS = {"xx_XX": {"ellipsis": "\u2026", "basis": "b",
                                      "status": "decided"}}
# Tool that touches a key NAMED status, but on termdb entries / result dicts only:
# dict-literal key + e.get('status') + res['status']. Must NOT wire the registry.
SELFTEST_UNRELATED = (
    "def load_entries(doc):\n"
    "    out = []\n"
    "    for e in doc['entries']:\n"
    "        out.append({'status': e.get('status'), 'id': e['id']})\n"
    "    return out\n"
    "def emit(res):\n"
    "    return res['status']\n"
)
# Genuine registry consumer: json.load -> subscript -> read reached through a param.
SELFTEST_REGISTRY_CONSUMER = (
    "import json\n"
    "DATA = json.load(open('x.json'))\n"
    "def load_registry(p):\n"
    "    return json.load(open(p))\n"
    "REG = load_registry('x.json')\n"
    "def pick(reg):\n"
    "    return reg['status']\n"
    "def run(doc, reg):\n"
    "    prof = doc['xx_XX']\n"
    "    return prof.get('ellipsis'), pick(reg)\n"
    "RESULT = run(DATA, REG)\n"
)


def _mk(path, text):
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _keys_of(paths):
    out = {}
    for p in paths:
        keys, ok = field_reads(io.open(p, encoding="utf-8").read())
        if ok:
            out[p] = keys
    return out


def _wired(registry_path, consumer_paths):
    fields = collect_fields(load_registry(registry_path))
    ks = _keys_of(consumer_paths)
    return sorted(f for f in fields if any(f in v for v in ks.values()))


def selftest():
    import tempfile
    import shutil
    tmp = tempfile.mkdtemp(prefix="wiring_check_selftest_")
    try:
        reg = os.path.join(tmp, "reg.json")
        cons = os.path.join(tmp, "consumer.py")
        _mk(reg, json.dumps(SELFTEST_REGISTRY, ensure_ascii=False))
        _mk(cons, SELFTEST_CONSUMER)
        doc = load_registry(reg)
        fields = collect_fields(doc)
        wired = _wired(reg, [cons])
        unwired = sorted(f for f in fields if f not in wired)

        reg2 = os.path.join(tmp, "reg2.json")
        c_unrel = os.path.join(tmp, "unrelated_tool.py")
        c_real = os.path.join(tmp, "registry_consumer.py")
        _mk(reg2, json.dumps(SELFTEST_REGISTRY_STATUS, ensure_ascii=False))
        _mk(c_unrel, SELFTEST_UNRELATED)
        _mk(c_real, SELFTEST_REGISTRY_CONSUMER)
        w_unrel = _wired(reg2, [c_unrel])
        w_real = _wired(reg2, [c_real])

        ghost = os.path.join(tmp, "ghost_consumer.py")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_missing = run_check(argparse.Namespace(
                registry=reg2, consumers=",".join([c_real, ghost]), json=None))
        miss_out = buf.getvalue()

        bad = 0
        checks = [
            ("consumer-read fields 'basis','ellipsis' reported WIRED",
             wired == ["basis", "ellipsis"]),
            ("unconsumed field 'quotes' MUST be reported UNWIRED", unwired == ["quotes"]),
            ("meta key '_comment' NOT treated as a field", "_comment" not in fields),
            ("registry 'status' NOT wired by another tool's unrelated 'status'",
             w_unrel == []),
            ("registry 'status' WIRED only by a genuine registry-derived read",
             w_real == ["ellipsis", "status"]),
            ("declared-but-missing consumer NAMED on stdout",
             "[MISSING CONSUMER]" in miss_out and ghost in miss_out),
            ("declared-but-missing consumer -> rc 2 (refuse, never judge)",
             rc_missing == 2),
        ]
        print("=== wiring_check.py selftest (built-in bad samples) ===")
        for label, ok in checks:
            print("  [%s] %s" % ("PASS" if ok else "FAIL", label))
            if not ok:
                bad += 1
        print("  wired=%s unwired=%s unrelated_status=%s real_status=%s rc_missing=%s"
              % (wired, unwired, w_unrel, w_real, rc_missing))
        print("selftest: %s" % ("ALL PASS -- gate can hit" if bad == 0
                                else "%d FAILED -- gate has a blind spot" % bad))
        return 0 if bad == 0 else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
def main():
    ap = argparse.ArgumentParser(description="M20 UNWIRED fact-source field reconciliation")
    ap.add_argument("--registry", help="fact-source registry json to audit")
    ap.add_argument("--consumers", help="consumer script paths, comma-separated")
    ap.add_argument("--json", help="machine-readable output path")
    ap.add_argument("--selftest", action="store_true", help="prove the gate can flag an unwired field")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if not args.registry:
        ap.error("--registry is required (or use --selftest)")
    return run_check(args)


if __name__ == "__main__":
    sys.exit(main())
