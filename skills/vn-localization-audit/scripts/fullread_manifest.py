#!/usr/bin/env python3
"""Build a full-read audit manifest for a Ren'Py game/tl tree.

Reads only <project>/<tl-dir>/**/*.rpy. Writes manifest.json, coverage.tsv
and blocks.tsv under --out. No third-party dependencies.

Example:
  python fullread_manifest.py --project <工程目录> --out <工作目录> --unit-regex "^(ch_[0-9]+)"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

HEADER_RE = re.compile(r"^translate\s+([A-Za-z0-9_@.-]+)\s+([^\s:]+)\s*:\s*$")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=".", help="Ren'Py project root (contains game/tl)")
    ap.add_argument("--tl-dir", default="game/tl", help="tl directory relative to --project")
    ap.add_argument("--out", required=True, help="output directory")
    ap.add_argument("--unit-regex", default=r"^(ch[_-]?\d+)", help="regex applied to the block id; group 1 is the unit")
    args = ap.parse_args()

    project = Path(args.project).resolve()
    tl_root = project / args.tl_dir
    out = Path(args.out).resolve()
    if not tl_root.is_dir():
        print(f"ERROR: tl directory not found: {tl_root}", file=sys.stderr)
        return 2
    try:
        unit_re = re.compile(args.unit_regex)
    except re.error as exc:
        print(f"ERROR: bad --unit-regex: {exc}", file=sys.stderr)
        return 2
    if unit_re.groups < 1:
        print("ERROR: --unit-regex must contain one capture group", file=sys.stderr)
        return 2

    locale_dirs = sorted(
        d for d in tl_root.iterdir()
        if d.is_dir() and d.name != "None" and not d.name.startswith(".") and d.name != "__pycache__"
        and any(d.rglob("*.rpy"))
    )
    locales = [d.name for d in locale_dirs]
    if not locales:
        print(f"ERROR: no locale directories under {tl_root}", file=sys.stderr)
        return 2

    matrix = defaultdict(lambda: defaultdict(int))
    files_out = {}
    blocks = []
    ignored_by_locale = defaultdict(int)
    seen_ids = defaultdict(list)

    for ldir in locale_dirs:
        loc = ldir.name
        f_entries = []
        for path in sorted(ldir.rglob("*.rpy")):
            data = path.read_bytes()
            text = data.decode("utf-8", errors="replace")
            rel = path.relative_to(project).as_posix()
            per_unit = defaultdict(int)
            for lineno, raw in enumerate(text.splitlines(), 1):
                m = HEADER_RE.match(raw.lstrip("\ufeff"))
                if not m:
                    continue
                hdr_locale, ident = m.group(1), m.group(2)
                if hdr_locale != loc:
                    ignored_by_locale[loc] += 1
                    continue
                um = unit_re.search(ident)
                if not um:
                    ignored_by_locale[loc] += 1
                    continue
                unit = um.group(1)
                per_unit[unit] += 1
                matrix[unit][loc] += 1
                blocks.append((loc, unit, ident, rel, lineno))
                seen_ids[(loc, ident)].append(f"{rel}:{lineno}")
            f_entries.append({
                "path": rel,
                "sha256": sha256_bytes(data),
                "bytes": len(data),
                "units": dict(sorted(per_unit.items())),
            })
        files_out[loc] = f_entries

    units = sorted(matrix.keys())
    if not units:
        print("ERROR: no block ids matched --unit-regex. Pick a regex with one capture group, e.g. --unit-regex '^(.+?)_[0-9a-f]{8}$'", file=sys.stderr)
        return 2

    dup = [{"locale": k[0], "id": k[1], "places": v} for k, v in sorted(seen_ids.items()) if len(v) > 1]
    manifest = {
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tlDir": args.tl_dir.replace("\\", "/"),
        "unitRegex": args.unit_regex,
        "locales": locales,
        "units": units,
        "matrix": {u: {loc: int(matrix[u].get(loc, 0)) for loc in locales} for u in units},
        "files": files_out,
        "totals": {
            "blocks": sum(int(matrix[u].get(loc, 0)) for u in units for loc in locales),
            "units": len(units),
            "locales": len(locales),
        },
        "ignoredTranslateHeaders": dict(sorted(ignored_by_locale.items())),
        "duplicateIds": {"total": len(dup), "sample": dup[:100]},
    }

    out.mkdir(parents=True, exist_ok=True)
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    with (out / "coverage.tsv").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("unit\tlocale\texpected\n")
        for u in units:
            for loc in locales:
                fh.write(f"{u}\t{loc}\t{int(matrix[u].get(loc, 0))}\n")
    blocks.sort(key=lambda b: (b[1], b[0], b[3], b[4]))
    with (out / "blocks.tsv").open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("locale\tunit\tid\tfile\tline\n")
        for loc, unit, ident, rel, lineno in blocks:
            fh.write(f"{loc}\t{unit}\t{ident}\t{rel}\t{lineno}\n")

    print(f"OK locales={len(locales)} units={len(units)} blocks={manifest['totals']['blocks']}")
    print(f"ignored translate headers (not matching unit regex or locale dir): {sum(ignored_by_locale.values())}")
    print(f"duplicate ids: {len(dup)}")
    print(f"wrote: {out / 'manifest.json'}")
    print(f"wrote: {out / 'coverage.tsv'}")
    print(f"wrote: {out / 'blocks.tsv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
