"""Cut a versioned snapshot of the Atlas for the commercial product to receive.

    python3 tools/export_snapshot.py export OUTDIR
    python3 tools/export_snapshot.py verify SNAPDIR

A snapshot is a folder holding only what the product reads: claims.jsonl, dossiers/, targets.json, and
SNAPSHOT.json, which names the snapshot id, the claim count, and the sha256 of every file. It never holds
the saved source extracts, the observation log, the evidence packages, the findings or the acquisition
manifest. Those stay in the private research environment. See docs/architecture/separation.md.

This tool reads and writes local files only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from living_atlas.store import Atlas  # noqa: E402

FORMAT = 1
DATA = os.path.join(os.path.dirname(HERE), "living_atlas", "data", "atlas")
SHIPS = ("claims.jsonl", "targets.json", "dossiers")


def _sha(path: str) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _files(root: str) -> list:
    out = []
    for dirpath, _, names in os.walk(root):
        for n in names:
            full = os.path.join(dirpath, n)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            if rel != "SNAPSHOT.json":
                out.append(rel)
    return sorted(out)


def export(outdir: str, data: str = DATA) -> dict:
    """Copy the shipping files, then write SNAPSHOT.json. Refuses a folder that already holds something."""
    if os.path.exists(outdir) and os.listdir(outdir):
        raise SystemExit(f"{outdir} is not empty; a snapshot is written once")
    atlas = Atlas.load(os.path.join(data, "claims.jsonl"))
    snap = atlas.snapshot()
    os.makedirs(outdir, exist_ok=True)
    for item in SHIPS:
        src = os.path.join(data, item)
        dst = os.path.join(outdir, item)
        if os.path.isdir(src):
            shutil.copytree(src, dst)
        else:
            shutil.copyfile(src, dst)
    meta = {"format": FORMAT, "snapshot_id": snap.id, "root": snap.root, "claims": snap.count,
            "known_at": snap.known_at, "files": {rel: _sha(os.path.join(outdir, rel)) for rel in _files(outdir)}}
    with open(os.path.join(outdir, "SNAPSHOT.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1, sort_keys=True)
        f.write("\n")
    return meta


def verify(snapdir: str) -> list:
    """Problems found, empty when the snapshot is intact. Checks hashes, the file list, and the id itself."""
    path = os.path.join(snapdir, "SNAPSHOT.json")
    if not os.path.exists(path):
        return ["SNAPSHOT.json is missing"]
    meta = json.load(open(path, encoding="utf-8"))
    problems = []
    if meta.get("format") != FORMAT:
        problems.append(f"unknown format {meta.get('format')!r}")
    have = _files(snapdir)
    for rel in sorted(set(have) - set(meta.get("files", {}))):
        problems.append(f"{rel} is not listed in SNAPSHOT.json")
    for rel, digest in sorted(meta.get("files", {}).items()):
        full = os.path.join(snapdir, rel)
        if not os.path.exists(full):
            problems.append(f"{rel} is missing")
        elif _sha(full) != digest:
            problems.append(f"{rel} has changed since the snapshot was cut")
    if not problems:
        snap = Atlas.load(os.path.join(snapdir, "claims.jsonl")).snapshot()
        if snap.id != meta.get("snapshot_id") or snap.root != meta.get("root"):
            problems.append(f"claims.jsonl gives snapshot {snap.id}, SNAPSHOT.json says {meta.get('snapshot_id')}")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("export").add_argument("outdir")
    sub.add_parser("verify").add_argument("snapdir")
    a = ap.parse_args(argv)
    if a.cmd == "export":
        m = export(a.outdir)
        print(f"snapshot {m['snapshot_id']}: {m['claims']} claims, {len(m['files'])} files, written to {a.outdir}")
        return 0
    problems = verify(a.snapdir)
    for p in problems:
        print(p)
    if not problems:
        print("snapshot is intact")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
