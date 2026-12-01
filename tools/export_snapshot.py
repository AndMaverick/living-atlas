"""Cut the reduced, signed snapshot that the commercial product receives.

    python3 tools/export_snapshot.py export OUTDIR [--key KEYFILE --key-id ID]
    python3 tools/export_snapshot.py verify SNAPDIR

Commercial principle: AndMaverick owns the intelligence infrastructure and sells access to its value.
Anything shipped for local execution is extractable by the buyer, so the snapshot is reduced by design.

Ships:   the relationships the product shows (who owns, hosts, processes for, and is domiciled where), each
         with its status and its source citations (url, kind of document, date retrieved, document hash);
         per provider research state, without the reasons or open questions; the provider list.
Withheld: every claim no longer believed, and so all superseded history; when each claim was recorded (every
         claim carries the snapshot date); the basis notes beyond their first clause; evidence scores and
         specificity; derivation links; open research questions; saved source extracts; archived documents;
         the observation log; evidence packages; findings; the tools and the research method.

Nothing in the snapshot names the private record. AndMaverick traces a shipped claim back through OUTDIR.trace.json,
written beside the snapshot and never inside it. The snapshot is signed with tools/sign_snapshot.py. This tool writes
local files only.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from living_atlas import snapshot as snap  # noqa: E402
from living_atlas.model import Claim  # noqa: E402
from living_atlas.store import Atlas  # noqa: E402

DATA = os.path.join(os.path.dirname(HERE), "living_atlas", "data", "atlas")
KEEP_ATTRS = ("share", "precision", "control", "purpose", "scope", "state", "jurs", "coverage", "named_as", "selectable")
SHIP_GRADES = ("A", "B", "S")  # primary source, two independent authoritative sources, definitional. C, D and U stay private.
GRADES = os.path.join(os.path.dirname(HERE), "docs", "findings", "evidence-reassessment-2026-12-01.json")
GAP_TEXT = "not yet documented"
NOT_DISCLOSED_TEXT = "the provider does not disclose this"


def reduce_claim(c: Claim, known_at: str) -> dict:
    """The shipped form of one claim. Everything not named here is left behind."""
    attrs = {k: v for k, v in c.attrs if k in KEEP_ATTRS}
    basis = str(c.attr("basis", "")).split(";")[0].strip()
    if basis:
        attrs["basis"] = basis
    return Claim(
        subject=c.subject, predicate=c.predicate, object=c.object, valid_from=c.valid_from, valid_to=c.valid_to,
        recorded_at=known_at, sources=c.sources, status=c.status, attrs=tuple(attrs.items()),
    ).to_dict()


def reduce_dossier(d: dict) -> dict:
    out = {k: d[k] for k in ("provider", "org", "category", "researched")}
    out["relationships"] = {
        rel: {"state": v["state"], "reason": NOT_DISCLOSED_TEXT if v["state"] == "not_disclosed" else GAP_TEXT}
        for rel, v in d.get("relationships", {}).items()
    }
    return out


def _write_json(path: str, obj, indent=None) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=indent, sort_keys=True, ensure_ascii=False)
        f.write("\n")


def shippable(believed: list, grades: str = GRADES) -> tuple:
    """Split believed claims by the evidence reassessment. A claim with no recorded grade is not shipped and stops the export."""
    rec = {(r["s"], r["p"], r["o"], r["vf"]): r["grade"] for r in json.load(open(grades, encoding="utf-8"))["claims"]}
    keep, held = [], []
    for c in believed:
        g = rec.get((c.subject, c.predicate, c.object, c.valid_from))
        if g is None:
            raise SystemExit(f"no evidence grade is recorded for {c.subject} {c.predicate} {c.object}; reassess before exporting")
        (keep if g in SHIP_GRADES else held).append(c)
    return keep, held


def export(outdir: str, data: str = DATA, key: str = "", key_id: str = "", grades: str = GRADES) -> dict:
    if os.path.exists(outdir) and os.listdir(outdir):
        raise SystemExit(f"{outdir} is not empty; a snapshot is written once")
    atlas = Atlas.load(os.path.join(data, "claims.jsonl"))
    private = atlas.snapshot()
    believed, _held = shippable([c for c in atlas.believed() if c.status != "inferred"], grades)
    trace = {}
    shipped_rows = []
    for c in believed:
        r = reduce_claim(c, private.known_at)
        trace[Claim.from_dict(r).id] = c.id
        shipped_rows.append(r)
    shipped = sorted(shipped_rows,
                     key=lambda r: (r["predicate"], r["subject"], r["object"], r["valid_from"]))
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "claims.jsonl"), "w", encoding="utf-8") as f:
        for r in shipped:
            f.write(json.dumps(r, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n")
    ddir = os.path.join(data, "dossiers")
    for name in sorted(os.listdir(ddir)):
        if name.endswith(".json"):
            _write_json(os.path.join(outdir, "dossiers", name), reduce_dossier(json.load(open(os.path.join(ddir, name), encoding="utf-8"))), 1)
    targets = json.load(open(os.path.join(data, "targets.json"), encoding="utf-8"))
    _write_json(os.path.join(outdir, "targets.json"), {"version": targets["version"], "targets": targets["targets"]}, 1)
    out = Atlas.load(os.path.join(outdir, "claims.jsonl")).snapshot()
    meta = {"format": snap.FORMAT, "snapshot_id": out.id, "root": out.root, "claims": out.count, "known_at": out.known_at,
            "files": {rel: snap._sha(os.path.join(outdir, rel)) for rel in snap.files_in(outdir)}}
    _write_json(os.path.join(outdir, "SNAPSHOT.json"), meta, 1)
    _write_json(outdir.rstrip("/\\") + ".trace.json", {"snapshot_id": out.id, "private_snapshot": private.id, "claims": trace}, 1)
    if key:
        import sign_snapshot
        sign_snapshot.sign_snapshot(outdir, key, key_id)
    return json.load(open(os.path.join(outdir, "SNAPSHOT.json"), encoding="utf-8"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("outdir")
    e.add_argument("--key", default="")
    e.add_argument("--key-id", default="")
    v = sub.add_parser("verify")
    v.add_argument("snapdir")
    v.add_argument("--public-key", default="", help="hex public key to check against, instead of the keys built into the product")
    v.add_argument("--key-id", default="")
    a = ap.parse_args(argv)
    if a.cmd == "export":
        if bool(a.key) != bool(a.key_id):
            raise SystemExit("--key and --key-id go together")
        m = export(a.outdir, key=a.key, key_id=a.key_id)
        print(f"snapshot {m['snapshot_id']}: {m['claims']} claims, {len(m['files'])} files, {'signed by ' + m['key_id'] if m.get('signature') else 'NOT signed'}, written to {a.outdir}")
        return 0
    try:
        keys = {a.key_id: a.public_key} if a.public_key else None
        m = snap.verify(a.snapdir, keys)
    except snap.SnapshotError as err:
        print(err)
        return 1
    print(f"snapshot {m['snapshot_id']} is intact and signed by {m['key_id']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
