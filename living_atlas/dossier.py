"""One dossier per provider, always the same shape.

Sections: corporate structure, governance, infrastructure, subprocessors, jurisdictions, historical changes,
unresolved questions. The first five come from the Atlas, so a dossier cannot claim more than the claims say.
A file in dossiers/ records what the Atlas cannot: for each relationship nobody has documented yet, whether
the provider simply does not disclose it ("not_disclosed") or the research has not found it yet ("gap"),
and the open questions. A relationship with no claim and no dossier entry is "unresearched".

Research coverage is counted from these states. It is kept apart from every architectural score.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Optional

from .relations import relationships
from .store import Atlas

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "atlas", "dossiers")
RELS = ("ownership", "governance", "infrastructure", "processing", "jurisdiction")
STATES = ("documented", "not_disclosed", "gap", "unresearched")


@dataclass(frozen=True)
class Dossier:
    provider: str
    org: str
    category: str
    researched: str
    states: tuple            # (relationship, state, reason) for relationships the Atlas does not document
    unresolved: tuple


def load(directory: str = DIR) -> dict:
    """org id -> Dossier. Raises ValueError on a file that breaks the shape, so a bad dossier is never half used."""
    out = {}
    if not os.path.isdir(directory):
        return out
    for name in sorted(os.listdir(directory)):
        if not name.endswith(".json"):
            continue
        d = json.load(open(os.path.join(directory, name), encoding="utf-8"))
        extra = set(d) - {"provider", "org", "category", "researched", "relationships", "unresolved"}
        if extra:
            raise ValueError(f"{name}: unknown key {sorted(extra)}")
        states = []
        for rel, v in sorted(d.get("relationships", {}).items()):
            if rel not in RELS:
                raise ValueError(f"{name}: unknown relationship {rel!r}")
            if v.get("state") not in ("not_disclosed", "gap"):
                raise ValueError(f"{name}: {rel} state must be not_disclosed or gap, documented comes from claims")
            if not str(v.get("reason", "")).strip():
                raise ValueError(f"{name}: {rel} needs a reason")
            states.append((rel, v["state"], v["reason"]))
        out[d["org"]] = Dossier(d["provider"], d["org"], d["category"], d["researched"], tuple(states), tuple(d.get("unresolved", ())))
    return out


def states(atlas: Atlas, org: str, as_of: str, dossier: Optional[Dossier] = None) -> dict:
    """relationship -> (state, reason). Documented means the Atlas holds a claim standing behind this organization."""
    rows = relationships(atlas, org, as_of)
    noted = {r: (s, why) for r, s, why in (dossier.states if dossier else ())}
    out = {}
    for rel in RELS:
        has = [r for r in rows[rel] if rel == "jurisdiction" or r.direction == "behind"]
        out[rel] = ("documented", f"{len(has)} claim{'s' if len(has) != 1 else ''}") if has else noted.get(rel, ("unresearched", ""))
    return out


def researched(state: str) -> bool:
    return state != "unresearched"


def history(atlas: Atlas, org: str) -> list:
    """Every claim that ever touched this organization, oldest first, with what retired it."""
    out = []
    for c in atlas.all_claims():
        if org in (c.subject, c.object):
            out.append((c.valid_from, c.valid_to or "", c.subject, c.predicate, c.object, c.status, atlas.superseded_at(c.id) or ""))
    return sorted(out)
