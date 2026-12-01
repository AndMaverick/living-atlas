"""Claims: the one record type the Atlas is made of.

A claim states one fact, says when it was true in the world (valid time) and
when the Atlas recorded it (transaction time), and cites where it came from.
Construction validates everything, so an invalid claim cannot exist.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Optional

# predicate: (type of subject, type of object)
PREDICATES = {
    "owns": ("org", "org"),
    "domiciled_in": ("org", "jur"),
    "operates": ("org", "region"),
    "sits_in": ("region", "jur"),
    "processes_in": ("service", "region"),
    "subprocessor_of": ("org", "org"),   # processing: handles customer data for
    "governs": ("org", "org"),           # governance: holds decision making authority over
    "runs_on": ("org", "org"),           # infrastructure: whose computing infrastructure supports it
}

# The five relationships a customer can query on their own. Jurisdiction has three predicates.
RELATIONSHIPS = {
    "ownership": ("owns",),
    "governance": ("governs",),
    "infrastructure": ("runs_on",),
    "processing": ("subprocessor_of",),
    "jurisdiction": ("domiciled_in", "operates", "sits_in", "processes_in"),
}

# How a source came to be, in descending authority. Higher in the list means more authority.
TIERS = ("regulatory_filing", "corporate_registry", "contractual_disclosure", "regulatory_filing_mirror",
         "official_documentation", "company_statement", "independent_reporting")

STATUSES = ("disputed", "inferred", "reported", "verified")
RANK = {name: i for i, name in enumerate(STATUSES)}

_ENTITY = re.compile(r"^(org|region|service|jur):[A-Za-z0-9._/-]+$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_KEY = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"

CLAIM_KEYS = {
    "kind", "subject", "predicate", "object", "valid_from", "valid_to", "recorded_at",
    "sources", "status", "backfilled", "derived_from", "attrs",
}
SOURCE_KEYS = {"url", "retrieved_at", "sha256", "hash_of", "tier", "origin", "published"}
SOURCE_REQUIRED = {"url", "retrieved_at", "sha256"}
HASH_OF = ("page", "extract")
SUPERSEDE_KEYS = {"kind", "claim_id", "at", "reason"}


def check_date(value: Any, name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a date string YYYY-MM-DD")
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{name} is not a valid date: {value!r}") from None
    if len(value) != 10:
        raise ValueError(f"{name} must be written YYYY-MM-DD: {value!r}")
    return value


def check_stamp(value: Any, name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a UTC time YYYY-MM-DDTHH:MM:SSZ")
    try:
        datetime.strptime(value, _STAMP_FORMAT)
    except ValueError:
        raise ValueError(f"{name} is not a valid UTC time: {value!r}") from None
    return value


def normalize_known(value: Optional[str]) -> str:
    """A date means the end of that day. None means everything recorded so far."""
    if value is None:
        return "9999-12-31T23:59:59Z"
    if isinstance(value, str) and len(value) == 10:
        return check_date(value, "known") + "T23:59:59Z"
    return check_stamp(value, "known")


def entity_type(entity: str) -> str:
    return entity.split(":", 1)[0]


@dataclass(frozen=True)
class Source:
    url: str
    retrieved_at: str
    sha256: str
    hash_of: str = "page"  # "page": the archived page itself. "extract": the table or text pulled out of it.
    tier: str = ""         # what kind of document this is; empty means not graded
    origin: str = ""       # who made the statement: two documents with one origin are one voice, not two
    published: str = ""    # the date the document says it was published or last updated, YYYY-MM-DD

    def __post_init__(self) -> None:
        if self.hash_of not in HASH_OF:
            raise ValueError(f"hash_of must be one of {list(HASH_OF)}")
        if not (isinstance(self.url, str) and self.url.startswith("https://") and " " not in self.url and len(self.url) > 12):
            raise ValueError(f"source url must be an https address: {self.url!r}")
        check_stamp(self.retrieved_at, "source retrieved_at")
        if self.tier and self.tier not in TIERS:
            raise ValueError(f"source tier must be one of {list(TIERS)}")
        if self.published:
            check_date(self.published, "source published")
        if not isinstance(self.origin, str) or len(self.origin) > 120:
            raise ValueError("source origin must be short text")
        if not (isinstance(self.sha256, str) and _HEX64.match(self.sha256)):
            raise ValueError("source sha256 must be 64 lowercase hex characters (the hash of the archived page)")

    def to_dict(self) -> dict:
        out = {"url": self.url, "retrieved_at": self.retrieved_at, "sha256": self.sha256, "hash_of": self.hash_of}
        for k in ("tier", "origin", "published"):
            if getattr(self, k):
                out[k] = getattr(self, k)
        return out

    @classmethod
    def from_dict(cls, d: Any) -> "Source":
        if not isinstance(d, dict):
            raise ValueError("a source must be an object")
        extra = set(d) - SOURCE_KEYS
        if extra:
            raise ValueError(f"unknown key in source: {sorted(extra)}")
        missing = SOURCE_REQUIRED - set(d)
        if missing:
            raise ValueError(f"source is missing: {sorted(missing)}")
        return cls(d["url"], d["retrieved_at"], d["sha256"], d.get("hash_of", "page"),
                   d.get("tier", ""), d.get("origin", ""), d.get("published", ""))


@dataclass(frozen=True)
class Claim:
    subject: str
    predicate: str
    object: str
    valid_from: str
    recorded_at: str
    sources: tuple = ()
    status: str = "reported"
    valid_to: Optional[str] = None
    backfilled: bool = False
    derived_from: tuple = ()
    attrs: tuple = ()
    id: str = field(init=False, default="")

    def __post_init__(self) -> None:
        if self.predicate not in PREDICATES:
            raise ValueError(f"unknown predicate {self.predicate!r}; expected one of {sorted(PREDICATES)}")
        want_subject, want_object = PREDICATES[self.predicate]
        for name, value, want in (("subject", self.subject, want_subject), ("object", self.object, want_object)):
            if not (isinstance(value, str) and _ENTITY.match(value)):
                raise ValueError(f"{name} is not a valid entity id: {value!r}")
            if entity_type(value) != want:
                raise ValueError(f"{self.predicate} needs a {want} as {name}, got {value!r}")
        check_date(self.valid_from, "valid_from")
        if self.valid_to is not None:
            check_date(self.valid_to, "valid_to")
            if self.valid_to <= self.valid_from:
                raise ValueError("valid_to must be after valid_from (the interval is half open)")
        check_stamp(self.recorded_at, "recorded_at")
        if self.status not in STATUSES:
            raise ValueError(f"unknown status {self.status!r}; expected one of {list(STATUSES)}")
        if not isinstance(self.backfilled, bool):
            raise ValueError("backfilled must be true or false")
        sources = tuple(self.sources)
        if not all(isinstance(s, Source) for s in sources):
            raise ValueError("sources must be Source objects")
        derived = tuple(sorted(set(self.derived_from)))
        if not all(isinstance(d, str) and _HEX64.match(d) for d in derived):
            raise ValueError("derived_from must hold claim ids")
        if self.status == "inferred":
            if not derived:
                raise ValueError("an inferred claim must name the claims it was derived from")
        elif not sources:
            raise ValueError("no source, no claim: every claim that is not inferred needs at least one source")
        for s in sources:
            if s.retrieved_at > self.recorded_at:
                raise ValueError("a claim cannot cite a page retrieved after the claim was recorded")
        attrs = tuple(sorted((k, v) for k, v in self.attrs))
        keys = [k for k, _ in attrs]
        if len(set(keys)) != len(keys):
            raise ValueError("attrs has a repeated key")
        for k, v in attrs:
            if not (isinstance(k, str) and _KEY.match(k)):
                raise ValueError(f"attrs key is not valid: {k!r}")
            if isinstance(v, bool) or not isinstance(v, (str, int, float)):
                raise ValueError(f"attrs value for {k!r} must be text or a number")
        for k, v in attrs:
            if k == "share":
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not (0 < v <= 1):
                    raise ValueError("share must be a number above 0 and at most 1")
        object.__setattr__(self, "sources", tuple(sorted(sources, key=lambda s: (s.url, s.retrieved_at))))
        object.__setattr__(self, "derived_from", derived)
        object.__setattr__(self, "attrs", attrs)
        object.__setattr__(self, "id", hashlib.sha256(_canonical(self._body()).encode()).hexdigest())

    def _body(self) -> dict:
        return {
            "subject": self.subject, "predicate": self.predicate, "object": self.object,
            "valid_from": self.valid_from, "valid_to": self.valid_to, "recorded_at": self.recorded_at,
            "sources": [s.to_dict() for s in self.sources], "status": self.status,
            "backfilled": self.backfilled, "derived_from": list(self.derived_from),
            "attrs": {k: v for k, v in self.attrs},
        }

    def to_dict(self) -> dict:
        return {"kind": "claim", **self._body()}

    @classmethod
    def from_dict(cls, d: Any) -> "Claim":
        if not isinstance(d, dict):
            raise ValueError("a claim must be an object")
        extra = set(d) - CLAIM_KEYS
        if extra:
            raise ValueError(f"unknown key in claim: {sorted(extra)}")
        required = {"subject", "predicate", "object", "valid_from", "recorded_at"}
        missing = required - set(d)
        if missing:
            raise ValueError(f"claim is missing: {sorted(missing)}")
        attrs = d.get("attrs", {})
        if not isinstance(attrs, dict):
            raise ValueError("attrs must be an object")
        return cls(
            subject=d["subject"], predicate=d["predicate"], object=d["object"],
            valid_from=d["valid_from"], valid_to=d.get("valid_to"), recorded_at=d["recorded_at"],
            sources=tuple(Source.from_dict(s) for s in d.get("sources", [])),
            status=d.get("status", "reported"), backfilled=d.get("backfilled", False),
            derived_from=tuple(d.get("derived_from", [])), attrs=tuple(attrs.items()),
        )

    def true_at(self, valid_at: str) -> bool:
        return self.valid_from <= valid_at and (self.valid_to is None or valid_at < self.valid_to)

    def attr(self, key: str, default: Any = None) -> Any:
        for k, v in self.attrs:
            if k == key:
                return v
        return default


@dataclass(frozen=True)
class Supersession:
    claim_id: str
    at: str
    reason: str

    def __post_init__(self) -> None:
        if not (isinstance(self.claim_id, str) and _HEX64.match(self.claim_id)):
            raise ValueError("supersession needs a claim id")
        check_stamp(self.at, "supersession time")
        if not (isinstance(self.reason, str) and self.reason.strip()):
            raise ValueError("a supersession needs a reason, in words")

    def to_dict(self) -> dict:
        return {"kind": "supersede", "claim_id": self.claim_id, "at": self.at, "reason": self.reason}

    @classmethod
    def from_dict(cls, d: Any) -> "Supersession":
        if not isinstance(d, dict):
            raise ValueError("a supersession must be an object")
        extra = set(d) - SUPERSEDE_KEYS
        if extra:
            raise ValueError(f"unknown key in supersession: {sorted(extra)}")
        missing = SUPERSEDE_KEYS - set(d)
        if missing:
            raise ValueError(f"supersession is missing: {sorted(missing)}")
        return cls(d["claim_id"], d["at"], d["reason"])


def _canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
