"""The Atlas: an append only log of claims with two clocks.

Valid time says when a fact was true in the world. Transaction time says when
the Atlas recorded it and when it stopped believing it. Nothing is overwritten.
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from typing import Iterable, Optional

from .model import (
    RANK, Claim, Supersession, check_date, check_stamp, normalize_known,
)


@dataclass(frozen=True)
class Snapshot:
    id: str
    root: str
    count: int
    known_at: str


@dataclass(frozen=True)
class Link:
    owner: "Node"
    share: Optional[float]
    claim_id: str


@dataclass(frozen=True)
class Node:
    org: str
    domiciles: tuple
    owners: tuple
    cycle: bool = False


def ultimate_parents(node: Node) -> list:
    """Organizations at the top of every ownership path."""
    found = set()

    def walk(n: Node) -> None:
        if n.cycle:
            return
        if not n.owners:
            found.add(n.org)
        for link in n.owners:
            walk(link.owner)

    walk(node)
    return sorted(found)


def jurisdictions(node: Node) -> list:
    """Every jurisdiction a company in the tree is domiciled in."""
    found = set()

    def walk(n: Node) -> None:
        found.update(n.domiciles)
        for link in n.owners:
            walk(link.owner)

    walk(node)
    return sorted(found)


class Atlas:
    def __init__(self) -> None:
        self._claims: dict = {}
        self._sup: dict = {}
        self._log: list = []

    # writing -------------------------------------------------------------

    def add(self, claim: Claim) -> Claim:
        if claim.id in self._claims:
            raise ValueError("this exact claim is already recorded")
        for parent in claim.derived_from:
            p = self._claims.get(parent)
            if p is None:
                raise ValueError("derived_from names a claim the Atlas does not hold")
            if p.recorded_at > claim.recorded_at:
                raise ValueError("a claim cannot be derived from one recorded after it")
        self._claims[claim.id] = claim
        self._log.append(claim.to_dict())
        return claim

    def supersede(self, claim_id: str, at: str, reason: str) -> Supersession:
        s = Supersession(claim_id, at, reason)
        claim = self._claims.get(claim_id)
        if claim is None:
            raise ValueError("cannot supersede a claim the Atlas does not hold")
        if claim_id in self._sup:
            raise ValueError("this claim is already superseded")
        if at < claim.recorded_at:
            raise ValueError("a claim cannot be superseded before it was recorded")
        self._sup[claim_id] = s
        self._log.append(s.to_dict())
        return s

    # reading -------------------------------------------------------------

    def get(self, claim_id: str) -> Claim:
        return self._claims[claim_id]

    def __len__(self) -> int:
        return len(self._claims)

    def superseded_at(self, claim_id: str) -> Optional[str]:
        s = self._sup.get(claim_id)
        return s.at if s else None

    def all_claims(self) -> list:
        """Every claim ever recorded, including retracted ones."""
        return sorted(self._claims.values(), key=lambda c: (c.recorded_at, c.id))

    def believed(self, known_at: Optional[str] = None) -> list:
        """Claims the Atlas held as true on that date."""
        k = normalize_known(known_at)
        out = [
            c for c in self._claims.values()
            if c.recorded_at <= k and not (c.id in self._sup and self._sup[c.id].at <= k)
        ]
        return sorted(out, key=lambda c: (c.recorded_at, c.id))

    def true_at(self, valid_at: str, known_at: Optional[str] = None, min_status: str = "reported",
                predicate: Optional[str] = None, subject: Optional[str] = None,
                obj: Optional[str] = None) -> list:
        """Claims true in the world on valid_at, as the Atlas believed them on known_at."""
        check_date(valid_at, "valid_at")
        floor = RANK[min_status]
        return [
            c for c in self.believed(known_at)
            if c.true_at(valid_at) and RANK[c.status] >= floor
            and (predicate is None or c.predicate == predicate)
            and (subject is None or c.subject == subject)
            and (obj is None or c.object == obj)
        ]

    def chain(self, org: str, valid_at: str, known_at: Optional[str] = None,
              min_status: str = "reported") -> Node:
        """Who owns this organization, and who owns them, with where each is domiciled."""
        active = self.true_at(valid_at, known_at, min_status)
        owners_of: dict = {}
        homes_of: dict = {}
        for c in active:
            if c.predicate == "owns":
                owners_of.setdefault(c.object, []).append(c)
            elif c.predicate == "domiciled_in":
                homes_of.setdefault(c.subject, []).append(c.object)

        def build(o: str, path: frozenset) -> Node:
            if o in path:
                return Node(o, (), (), cycle=True)
            links = []
            for c in sorted(owners_of.get(o, []), key=lambda c: (c.subject, c.id)):
                share = c.attr("share")
                links.append(Link(build(c.subject, path | {o}), share, c.id))
            return Node(o, tuple(sorted(set(homes_of.get(o, [])))), tuple(links))

        return build(org, frozenset())

    def changes_valid(self, t1: str, t2: str, known_at: Optional[str] = None,
                      min_status: str = "reported") -> tuple:
        """What became true and what stopped being true between two world dates."""
        a = {c.id: c for c in self.true_at(t1, known_at, min_status)}
        b = {c.id: c for c in self.true_at(t2, known_at, min_status)}
        became = sorted((b[i] for i in b.keys() - a.keys()), key=lambda c: (c.recorded_at, c.id))
        stopped = sorted((a[i] for i in a.keys() - b.keys()), key=lambda c: (c.recorded_at, c.id))
        return tuple(became), tuple(stopped)

    def changes_known(self, k1: str, k2: str) -> tuple:
        """What the Atlas learned and what it retracted after k1 up to and including k2."""
        lo, hi = normalize_known(k1), normalize_known(k2)
        added = sorted((c for c in self._claims.values() if lo < c.recorded_at <= hi),
                       key=lambda c: (c.recorded_at, c.id))
        retired = sorted((self._claims[i] for i, s in self._sup.items() if lo < s.at <= hi),
                         key=lambda c: (self._sup[c.id].at, c.id))
        return tuple(added), tuple(retired)

    # identity ------------------------------------------------------------

    def snapshot(self, known_at: Optional[str] = None) -> Snapshot:
        believed = self.believed(known_at)
        ids = sorted(c.id for c in believed)
        root = hashlib.sha256("\n".join(ids).encode()).hexdigest()
        if known_at is None:
            stamps = [c.recorded_at for c in self._claims.values()] + [s.at for s in self._sup.values()]
            known = max(stamps) if stamps else "1970-01-01T00:00:00Z"
        else:
            known = normalize_known(known_at)
        return Snapshot(f"{known[:10]}-{root[:12]}", root, len(ids), known)

    def cite(self, claim_id: str, snapshot: Snapshot) -> str:
        if claim_id not in {c.id for c in self.believed(snapshot.known_at)}:
            raise ValueError("the Atlas did not hold this claim under that snapshot")
        return f"AndMaverick Living Atlas, snapshot {snapshot.id}, claim {claim_id[:12]}"

    # files ---------------------------------------------------------------

    def save(self, path: str) -> None:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            for rec in self._log:
                f.write(json.dumps(rec, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n")
        os.replace(tmp, path)

    @classmethod
    def load(cls, path: str) -> "Atlas":
        with open(path, encoding="utf-8") as f:
            return cls.from_lines(f)

    @classmethod
    def from_lines(cls, lines: Iterable[str]) -> "Atlas":
        atlas = cls()
        for number, line in enumerate(lines, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                if not isinstance(rec, dict):
                    raise ValueError("a line must be an object")
                kind = rec.get("kind")
                if kind == "claim":
                    atlas.add(Claim.from_dict(rec))
                elif kind == "supersede":
                    s = Supersession.from_dict(rec)
                    atlas.supersede(s.claim_id, s.at, s.reason)
                else:
                    raise ValueError(f"unknown record kind {kind!r}")
            except (ValueError, json.JSONDecodeError) as e:
                raise ValueError(f"line {number}: {e}") from None
        return atlas
