"""living-atlas verify | as-of | chain | changes. Exit codes: 0 ok, 2 bad input."""
from __future__ import annotations

import argparse
import json
import sys

import os
import time

from .extract import scan
from .findings import analyze
from .render import render_html
from .store import Atlas, Node


def _tree(node: Node) -> dict:
    return {
        "org": node.org, "domiciles": list(node.domiciles), "cycle": node.cycle,
        "owners": [{"share": l.share, "claim": l.claim_id[:12], "owner": _tree(l.owner)} for l in node.owners],
    }


def _row(c) -> dict:
    return {"id": c.id[:12], "claim": f"{c.subject} {c.predicate} {c.object}", "from": c.valid_from,
            "to": c.valid_to, "status": c.status, "recorded": c.recorded_at}


def _map(args) -> int:
    t0 = time.perf_counter()
    if not os.path.isdir(args.path):
        print(f"living-atlas: not a directory: {args.path}", file=sys.stderr)
        return 2
    result = scan(args.path)
    report = analyze(result.evidence)
    first = time.perf_counter() - t0
    repo = os.path.basename(os.path.abspath(args.path))
    if args.json:
        print(json.dumps({
            "repo": repo, "files": result.files_scanned, "seconds": round(first, 3), "fingerprint": report.fingerprint,
            "findings": [{"kind": f.kind, "headline": f.headline, "detail": f.detail, "score": f.score, "fix": f.fix,
                          "evidence": [{"where": e.where, "text": e.text} for e in f.evidence]} for f in report.findings],
        }, indent=2, sort_keys=True))
        return 0
    print(report.findings[0].headline if report.findings else "No gaps found in what this repo says about where things run.")
    print(f"  {result.files_scanned} files read, first discovery in {first:.2f}s")
    out = args.out or f"{repo}.sovereign-map.html"
    page = render_html(report, repo, result.files_scanned, result.seconds)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"  map written to {out}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="living-atlas")
    sub = p.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify"); v.add_argument("log")
    a = sub.add_parser("as-of"); a.add_argument("log"); a.add_argument("--valid", required=True)
    a.add_argument("--known"); a.add_argument("--subject"); a.add_argument("--predicate")
    c = sub.add_parser("chain"); c.add_argument("log"); c.add_argument("org"); c.add_argument("--valid", required=True)
    c.add_argument("--known")
    h = sub.add_parser("changes"); h.add_argument("log"); h.add_argument("--known-from", required=True)
    h.add_argument("--known-to", required=True)
    m = sub.add_parser("map", help="read a repository and draw where its architecture runs")
    m.add_argument("path"); m.add_argument("--out", help="where to write the HTML page")
    m.add_argument("--json", action="store_true", help="print the findings as JSON instead of text")
    args = p.parse_args(argv)
    if args.cmd == "map":
        return _map(args)
    try:
        atlas = Atlas.load(args.log)
        if args.cmd == "verify":
            s = atlas.snapshot()
            out = {"claims": len(atlas), "snapshot": s.id, "root": s.root}
        elif args.cmd == "as-of":
            out = [_row(x) for x in atlas.true_at(args.valid, args.known, subject=args.subject, predicate=args.predicate)]
        elif args.cmd == "chain":
            out = _tree(atlas.chain(args.org, args.valid, args.known))
        else:
            added, retired = atlas.changes_known(args.known_from, args.known_to)
            out = {"added": [_row(x) for x in added], "retired": [_row(x) for x in retired]}
    except (OSError, ValueError, KeyError) as e:
        print(f"living-atlas: {e}", file=sys.stderr)
        return 2
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
