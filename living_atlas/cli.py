"""living-atlas verify | as-of | chain | changes. Exit codes: 0 ok, 2 bad input."""
from __future__ import annotations

import argparse
import json
import sys

from .store import Atlas, Node


def _tree(node: Node) -> dict:
    return {
        "org": node.org, "domiciles": list(node.domiciles), "cycle": node.cycle,
        "owners": [{"share": l.share, "claim": l.claim_id[:12], "owner": _tree(l.owner)} for l in node.owners],
    }


def _row(c) -> dict:
    return {"id": c.id[:12], "claim": f"{c.subject} {c.predicate} {c.object}", "from": c.valid_from,
            "to": c.valid_to, "status": c.status, "recorded": c.recorded_at}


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
    args = p.parse_args(argv)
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
