"""The five relationships, each queryable on its own and on any date.

ownership       who owns the provider, and what it owns
governance      who holds decision making authority over it
infrastructure  whose computing infrastructure it runs on
processing      which entities handle customer data for it
jurisdiction    where the entities involved are domiciled

"behind" means who stands behind an organization in that relationship. "under" means what stands
beneath it. Every row carries the claim that says so.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .model import RELATIONSHIPS
from .store import Atlas

# For each predicate: does the organization appear as subject when it is the one being stood behind?
_BEHIND_IS_SUBJECT = {
    "owns": False, "governs": False,          # A owns B: the owner stands behind B
    "runs_on": True, "subprocessor_of": False,  # A runs_on B: B stands behind A. A subprocessor_of B: A stands behind B's data
    "domiciled_in": True, "operates": True, "sits_in": True, "processes_in": True,
}


@dataclass(frozen=True)
class Row:
    relationship: str
    direction: str        # "behind" or "under"
    other: str            # the other entity
    claim: str            # claim id
    status: str
    since: str
    attrs: tuple


def relationships(atlas: Atlas, org: str, as_of: str, known_at: Optional[str] = None,
                  min_status: str = "reported") -> dict:
    """Every documented relationship of one organization, grouped under the five names."""
    out = {name: [] for name in RELATIONSHIPS}
    for c in atlas.true_at(as_of, known_at, min_status):
        for name, predicates in RELATIONSHIPS.items():
            if c.predicate not in predicates:
                continue
            behind_is_subject = _BEHIND_IS_SUBJECT[c.predicate]
            if c.subject == org:
                direction, other = ("behind", c.object) if behind_is_subject else ("under", c.object)
            elif c.object == org:
                direction, other = ("under", c.subject) if behind_is_subject else ("behind", c.subject)
            else:
                continue
            out[name].append(Row(name, direction, other, c.id, c.status, c.valid_from, c.attrs))
    for rows in out.values():
        rows.sort(key=lambda r: (r.direction, r.other, r.claim))
    return out


def subsidiaries(atlas: Atlas, org: str, as_of: str, known_at: Optional[str] = None) -> set:
    """The organization and everything it controls by ownership: whole companies and majority stakes."""
    owned: dict = {}
    for c in atlas.true_at(as_of, known_at, predicate="owns"):
        share = c.attr("share")
        if share is None or share > 0.5:   # a minority stake is a tie, not a subsidiary
            owned.setdefault(c.subject, []).append(c.object)
    seen, stack = set(), [org]
    while stack:
        o = stack.pop()
        if o in seen:
            continue
        seen.add(o)
        stack.extend(owned.get(o, []))
    return seen


@dataclass(frozen=True)
class Tie:
    vendor: str
    relationship: str
    via: str              # the organization in the sphere that the vendor is tied to
    claim: str
    status: str
    note: str


def sphere_of_repo(atlas: Atlas, vendor_orgs: dict, org: str, as_of: str, known_at: Optional[str] = None) -> tuple:
    """Which of a repository's providers fall inside one organization's documented sphere, and how.

    vendor_orgs maps a vendor name to its organization id. The sphere is the organization plus what it owns.
    """
    sphere = subsidiaries(atlas, org, as_of, known_at)
    ties = []
    for name, vorg in sorted(vendor_orgs.items()):
        if vorg in sphere:
            ties.append(Tie(name, "ownership", vorg, "", "", "the provider is part of this organization's group"))
        rels = relationships(atlas, vorg, as_of, known_at)
        for rel in ("ownership", "governance", "infrastructure", "processing"):
            for r in rels[rel]:
                if r.direction != "behind" or r.other not in sphere:
                    continue
                if rel == "ownership" and vorg in sphere:
                    continue
                share = dict(r.attrs).get("share")
                note = {"ownership": "owned by", "governance": "governed by", "infrastructure": "runs on", "processing": "its data is processed by"}[rel]
                note += f" {r.other}" + (f" ({round(share * 100)}% stake)" if share else "")
                ties.append(Tie(name, rel, r.other, r.claim, r.status, note))
    seen, uniq = set(), []
    for t in ties:
        k = (t.vendor, t.relationship, t.via)
        if k not in seen:
            seen.add(k)
            uniq.append(t)
    return tuple(uniq)
