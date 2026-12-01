"""How much a claim's sources are worth.

Four things decide it, and each can be read and argued with.

Authority. A document filed with a regulator outranks a company's own blog post.
Independence. Two documents by the same author are one voice. Only different origins corroborate.
Specificity. A source that states the exact fact and date counts fully. One that implies it counts less.
Freshness. Hosting and stakes change, so an old source about them loses weight. Acquisitions and
          incorporation do not change, so they do not decay.

The score is the chance, as the Atlas weighs it, that the claim is true as stated.
Nothing here is learned from data. The weights are set by hand and versioned.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional

from .model import Claim

VERSION = "0.1"

TIER_WEIGHT = {
    "regulatory_filing": 0.95,          # filed with a securities regulator or held in a government registry
    "corporate_registry": 0.95,
    "contractual_disclosure": 0.85,     # sub-processor lists, data processing terms, signed or published as binding
    "regulatory_filing_mirror": 0.85,   # a copy of a filing on another site; the filing itself was not read
    "official_documentation": 0.75,     # the company's own technical or trust documentation
    "company_statement": 0.70,          # blog posts and press releases by the company
    "independent_reporting": 0.55,      # reporting by someone else; useful, never enough alone
    "": 0.40,                           # a source nobody has graded
}
VERIFIED_AT = 0.90
CHANGES_OVER_TIME = {"runs_on", "subprocessor_of", "governs"}
FRESH_DAYS = 365
FLOOR = 0.5


@dataclass(frozen=True)
class Assessment:
    score: float
    status: str
    authority: float       # the best single source
    voices: int            # distinct origins
    specificity: float
    freshness: float
    why: str


def _origin(source) -> str:
    return source.origin or source.url


def _age_days(source, today: date) -> int:
    stamp = source.published or source.retrieved_at[:10]
    return max(0, (today - date.fromisoformat(stamp)).days)


def freshness(claim: Claim, today: date) -> float:
    volatile = claim.predicate in CHANGES_OVER_TIME or (claim.predicate == "owns" and claim.attr("share") is not None)
    if not volatile or not claim.sources:
        return 1.0
    newest = min(_age_days(s, today) for s in claim.sources)
    if newest <= FRESH_DAYS:
        return 1.0
    return max(FLOOR, 1.0 - (newest - FRESH_DAYS) / 730)


def assess(claim: Claim, today: Optional[date] = None) -> Assessment:
    today = today or date.today()
    best: dict = {}
    for s in claim.sources:
        w = TIER_WEIGHT.get(s.tier, TIER_WEIGHT[""])
        best[_origin(s)] = max(best.get(_origin(s), 0.0), w)
    miss = 1.0
    for w in best.values():
        miss *= 1.0 - w
    confidence = 1.0 - miss
    spec = float(claim.attr("specificity", 1.0))
    fresh = freshness(claim, today)
    score = round(confidence * spec * fresh, 3)
    status = "verified" if score >= VERIFIED_AT else "reported"
    bits = [f"{len(best)} voice{'s' if len(best) != 1 else ''}", f"best source {max(best.values()):.2f}" if best else "no source"]
    if spec < 1:
        bits.append(f"specificity {spec:.2f}" + (f" ({claim.attr('spec_note')})" if claim.attr("spec_note") else ""))
    if fresh < 1:
        bits.append(f"freshness {fresh:.2f}")
    return Assessment(score, status, max(best.values()) if best else 0.0, len(best), spec, fresh, ", ".join(bits))
