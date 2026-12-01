"""From discovery to enforcement: turn what a scan found into a starting architecture and policy for the sovereignty engine.

A scan can see which providers a repository calls and, in the signed snapshot, who owns each one and where that company is
incorporated. It cannot see what data flows to them. So the draft is a starting point to edit, and it says so in the files:
every flow carries one placeholder data class, a provider whose location the repository does not state is placed "unknown"
(and so is reported, never assumed), and a provider's operator is filled in only when the snapshot documents a single owner
and a single place of incorporation.
"""
from __future__ import annotations

import json
import os
import re

from .exposure import build as build_exposure, load_atlas, org_label, placed_by_vendor, vendors_in
from .extract import scan
from .findings import analyze

PLACEHOLDER = "application-data"


def _home_country(home: str) -> str:
    return re.split(r"[-/:]", home.strip(), maxsplit=1)[0].upper()


def draft(path: str, home: str, as_of: str) -> tuple:
    """Returns (architecture dict, policy dict, notes). Raises OSError or ValueError on a path or atlas that cannot be read."""
    result = scan(path)
    report = analyze(result.evidence)
    names = sorted(set(vendors_in(result.evidence)))
    atlas = load_atlas()
    exp = build_exposure(names, atlas, as_of, (), placed_by_vendor(report), {})
    homes = {}
    for c in atlas.true_at(as_of, predicate="domiciled_in"):
        homes.setdefault(c.subject, c.object.split(":", 1)[1])
    placed = placed_by_vendor(report)
    repo = os.path.basename(os.path.abspath(path)) or "application"
    nodes = [{"name": repo, "jurisdiction": home.strip(), "operator": _home_country(home), "kind": "service"}]
    notes = []
    used = {repo}
    known = {v.name: v for v in exp.vendors}
    for name in names:
        if name in used:
            continue
        used.add(name)
        where = placed.get(name, ())
        node = {"name": name, "jurisdiction": where[0] if len(where) == 1 else "unknown", "kind": "provider"}
        v = known.get(name)
        if where and len(where) > 1:
            notes.append(f"{name}: the repository places it in more than one jurisdiction ({', '.join(where)}), so its location is left unknown.")
        elif not where:
            notes.append(f"{name}: the repository does not say where it runs, so its location is unknown.")
        if v is not None:
            stakes = {o for o, share, _ in v.stakes if share is not None and share < 0.5}
            countries = {homes[p] for p in v.parents if p not in stakes and p in homes}
            if len(countries) == 1:
                node["operator"] = sorted(countries)[0]
            elif v.parents:
                notes.append(f"{name}: the snapshot does not give one place of incorporation for the company behind it, so its operator is left out.")
        else:
            notes.append(f"{name}: not in the snapshot, so nothing is known about who operates it.")
        nodes.append(node)
    flows = [{"src": repo, "dst": n["name"], "data_class": PLACEHOLDER,
              "note": "Assumed. A scan cannot see what data flows here. Replace with your real data classes."} for n in nodes[1:]]
    country = _home_country(home)
    arch = {"name": f"Draft from a scan of {repo}. Edit before relying on it.", "nodes": nodes, "flows": flows}
    policy = {"name": "Starter policy: keep processing and control in the home country. Edit these rules. Not legal advice.",
              "home": country, "processing": {PLACEHOLDER: [country]}, "control": {PLACEHOLDER: [country]}}
    return arch, policy, notes


def write(outdir: str, arch: dict, policy: dict) -> tuple:
    from sovereign_map import Architecture, Policy
    Architecture.from_dict(arch)
    Policy.from_dict(policy)           # a draft that its own engine rejects is never written
    os.makedirs(outdir, exist_ok=True)
    a, p = os.path.join(outdir, "architecture.json"), os.path.join(outdir, "policy.json")
    for path, body in ((a, arch), (p, policy)):
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(body, indent=2, sort_keys=True) + "\n")
    return a, p
