"""living-atlas verify | as-of | chain | changes. Exit codes: 0 ok, 2 bad input."""
from __future__ import annotations

import argparse
from datetime import date
import json
import sys

import os
import time

from .exposure import build as build_exposure, describe, history as exposure_history, jur_label, load_atlas, org_label, placed_by_vendor, placed_jurisdictions, unknown_text, vendors_in
from .extract import scan
from .findings import analyze
from .render import _behind, render_html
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
    behind = ""
    try:
        atlas = load_atlas()
        exp = build_exposure(vendors_in(result.evidence), atlas, date.today().isoformat(), placed_jurisdictions(report), placed_by_vendor(report))
        behind = _behind(tuple(describe(exp)), exp.lineage, exp.unknown, atlas.snapshot().id, exp.as_of)
    except (OSError, ValueError):
        behind = ""
    page = render_html(report, repo, result.files_scanned, result.seconds, behind)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"  map written to {out}")
    return 0


def _exposure(args) -> int:
    if not os.path.isdir(args.path):
        print(f"living-atlas: not a directory: {args.path}", file=sys.stderr)
        return 2
    try:
        atlas = load_atlas(args.atlas) if args.atlas else load_atlas()
    except (OSError, ValueError) as e:
        print(f"living-atlas: {e}", file=sys.stderr)
        return 2
    result = scan(args.path)
    report = analyze(result.evidence)
    names = vendors_in(result.evidence)
    placed = placed_jurisdictions(report)
    snap = atlas.snapshot()
    if args.since:
        rows = exposure_history(names, atlas, args.since, args.as_of, placed)
        if args.json:
            print(json.dumps([{"vendor": n, "before": list(pa), "after": list(pb), "jurisdictions_before": list(ja), "jurisdictions_after": list(jb)}
                              for n, pa, pb, ja, jb in rows], indent=2))
            return 0
        if not rows:
            print(f"Nothing the Atlas records changed about who stands behind these providers between {args.since} and {args.as_of}.")
        for n, pa, pb, ja, jb in rows:
            before = ", ".join(org_label(x) for x in pa)
            after = ", ".join(org_label(x) for x in pb)
            was = f"On {args.since} the Atlas shows {n} behind: {before}." if before else f"On {args.since} the Atlas holds nothing about who stands behind {n}."
            print(f"{n}. {was} On {args.as_of}: {(after or 'nothing recorded').rstrip('.')}.")
            if ja != jb:
                print(f"  Jurisdictions tied to it: {', '.join(jur_label(j) for j in ja) or 'none recorded'} -> {', '.join(jur_label(j) for j in jb) or 'none recorded'}.")
        print(f"  The repository did not change. AndMaverick Living Atlas, snapshot {snap.id}.")
        return 0
    exp = build_exposure(names, atlas, args.as_of, placed, placed_by_vendor(report))
    if args.json:
        print(json.dumps({
            "as_of": exp.as_of, "snapshot": snap.id, "placed": list(exp.placed), "unknown": list(exp.unknown),
            "lines": list(exp.lineage) + describe(exp),
            "vendors": [{"name": v.name, "behind": [org_label(p) for p in v.parents],
                         "hosts": [{"org": org_label(h.org), "data_locations": list(h.jurs), "coverage": h.coverage, "status": h.status, "claim": h.claim[:12]} for h in v.hosts]}
                        for v in exp.vendors],
        }, indent=2))
        return 0
    lines = list(exp.lineage) + describe(exp)
    print(f"Who stands behind these providers, as of {exp.as_of}")
    for l in lines or ["Nothing the Atlas holds links these providers to a shared owner, host or jurisdiction."]:
        print(f"  {l}")
    if exp.unknown:
        print(f"  Not yet in the Atlas: {unknown_text(exp.unknown)}.")
    print("  This records ownership, domicile and hosting. It does not say what any law requires.")
    print(f"  AndMaverick Living Atlas, snapshot {snap.id}.")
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
    x = sub.add_parser("exposure", help="who owns, hosts and controls the providers a repository uses")
    x.add_argument("path"); x.add_argument("--as-of", default=date.today().isoformat(), help="a date, YYYY-MM-DD")
    x.add_argument("--since", help="compare with this earlier date instead")
    x.add_argument("--atlas", help="a claims file to use instead of the one shipped")
    x.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    if args.cmd == "map":
        return _map(args)
    if args.cmd == "exposure":
        return _exposure(args)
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
