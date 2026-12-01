"""From evidence to a map and a ranked list of findings.

Every finding is built from lines in the repository and cites them. Where the
repository does not say where something is, the place stays in fog. Nothing here
guesses where a vendor hosts anything.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass, field
from typing import Optional

from .catalog import AWS_CODE, COUNTRY_NAME, catalog, lookup
from .extract import Evidence

# How the five things we weigh add up. They sum to 1.
WEIGHTS = {"surprise": 0.30, "consequence": 0.25, "evidence": 0.20, "actionability": 0.15, "novelty": 0.10}
CONSEQUENCE = {"model_api": 0.9, "vector_db": 0.8, "storage": 0.8, "telemetry": 0.6, "external": 0.4, "stored": 0.85}
SURPRISE_BASE = {"model_api": 0.60, "vector_db": 0.60, "storage": 0.55, "telemetry": 0.55, "external": 0.40}
DATA_CLASS = {"model_api": "prompts and answers", "vector_db": "embeddings", "storage": "stored files",
              "telemetry": "events and error reports", "external": "requests"}
CATEGORY_NOUN = {"model_api": "model provider", "vector_db": "vector database", "storage": "storage service",
                 "telemetry": "telemetry service", "external": "outside service"}
AWS_SERVICE_CONSEQUENCE = {"secretsmanager": 0.9, "kms": 0.9, "s3": 0.8, "dynamodb": 0.8, "rds": 0.8, "sqs": 0.6, "sns": 0.6}
MODEL_VENDORS = ("OpenAI", "Anthropic", "Mistral", "Groq", "Together", "Cohere", "Azure OpenAI")
VECTOR_VENDORS = ("Pinecone", "Qdrant")


@dataclass(frozen=True)
class Place:
    id: str
    label: str
    kind: str                 # app, region, vendor, internal
    jur: str = ""             # ISO country, empty when unresolved
    point: Optional[tuple] = None
    category: str = ""
    defaulted: bool = False   # a client with no region or endpoint set
    evidence: tuple = ()

    @property
    def fog(self) -> bool:
        return self.point is None


@dataclass(frozen=True)
class Flow:
    src: str
    dst: str
    data: str
    crosses: bool             # leaves the home country
    unknown: bool             # ends in fog


@dataclass(frozen=True)
class Finding:
    kind: str
    headline: str
    detail: str
    fix: str
    evidence: tuple
    dims: tuple               # sorted (name, value)
    score: float
    why: str = ""


@dataclass(frozen=True)
class Report:
    home: Optional[Place]
    places: tuple
    flows: tuple
    findings: tuple
    fingerprint: str
    evidence_count: int


def _country(jur: str) -> str:
    return COUNTRY_NAME.get(jur, jur)


def _join(items: list) -> str:
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def _is_aws_regional_endpoint(e: Evidence) -> bool:
    return e.kind == "endpoint" and e.get("vendor") == "AWS" and bool(AWS_CODE.search(e.get("host", "")))


def build_places(evidence: tuple) -> tuple:
    regions = [e for e in evidence if e.kind == "region" and e.get("jur")]
    primary = Counter((e.get("provider"), e.get("code")) for e in regions if not e.get("replica"))
    home = None
    if primary:
        (prov, code), _ = sorted(primary.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        info = lookup(code, prov)
        home = Place("app", f"app in {_country(info.jur)}", "app", info.jur, info.point,
                     evidence=tuple(e for e in regions if e.get("code") == code and not e.get("replica")))
    places = [home or Place("app", "app, location not stated", "app")]
    for (prov, code), group in sorted(_group(regions).items()):
        info = lookup(code, prov)
        replica = all(e.get("replica") for e in group)
        if home and info.jur == home.jur and not replica:
            continue
        if home and (prov, code) == (home.evidence[0].get("provider"), home.evidence[0].get("code")) and not replica:
            continue
        places.append(Place(f"region:{prov}:{code}", f"{info.code}{', replica' if replica else ''}", "region",
                            info.jur, info.point, category="stored", evidence=tuple(group)))
    vendors: dict = {}
    for e in evidence:
        if e.kind in ("endpoint", "client") and not _is_aws_regional_endpoint(e) and not (e.kind == "client" and e.get("vendor") == "AWS"):
            v = vendors.setdefault(e.get("vendor"), {"cat": "", "ev": [], "defaulted": False})
            v["ev"].append(e)
            if e.kind == "endpoint":
                v["cat"] = e.get("category")
            elif not e.get("explicit"):
                v["defaulted"] = True
    for name, v in sorted(vendors.items()):
        cat = v["cat"] or ("model_api" if name in MODEL_VENDORS else "vector_db" if name in VECTOR_VENDORS
                           else "aws_client" if name == "AWS" else "external")
        places.append(Place(f"vendor:{name}", name, "vendor", category=cat, defaulted=v["defaulted"], evidence=tuple(v["ev"])))
    seen_hosts = set()
    for e in evidence:
        if e.kind == "internal" and e.get("host") not in seen_hosts:
            seen_hosts.add(e.get("host"))
            places.append(Place(f"internal:{e.get('host')}", e.get("host"), "internal",
                                home.jur if home else "", home.point if home else None, category="internal", evidence=(e,)))
    return home, tuple(places)


def _group(regions: list) -> dict:
    out: dict = {}
    for e in regions:
        out.setdefault((e.get("provider"), e.get("code")), []).append(e)
    return out


def build_flows(home: Optional[Place], places: tuple) -> tuple:
    flows = []
    for p in places:
        if p.id == "app":
            continue
        if p.kind == "region":
            data = "replicated data" if any(e.get("replica") for e in p.evidence) else "stored files"
        elif p.kind == "internal":
            data = "requests"
        else:
            data = DATA_CLASS.get(p.category, "requests")
        crosses = bool(home and p.jur and p.jur != home.jur)
        flows.append(Flow("app", p.id, data, crosses, p.fog and p.kind != "internal"))
    return tuple(flows)


def _dims(surprise, consequence, evidence, actionability, novelty) -> tuple:
    vals = {"surprise": min(1.0, surprise), "consequence": consequence, "evidence": evidence,
            "actionability": actionability, "novelty": novelty}
    return tuple(sorted((k, round(v, 3)) for k, v in vals.items()))


def _score(dims: tuple) -> float:
    return round(sum(WEIGHTS[k] * v for k, v in dims), 4)


def _verb(n: int, one: str, many: str) -> str:
    return one if n == 1 else many


def make_findings(evidence: tuple, home: Optional[Place], places: tuple, seen: frozenset) -> tuple:
    out = []
    home_name = _country(home.jur) if home else None
    home_line = home.evidence[:1] if home else ()
    placed = {p.jur for p in places if p.kind in ("app", "region") and p.jur}
    sovereign = bool(home) and len(placed) == 1

    def novelty(kind: str) -> float:
        return 0.4 if kind in seen else 1.0

    # A cloud client that sets no region.
    clients = tuple(e for e in evidence if e.kind == "client" and e.get("vendor") == "AWS" and not e.get("explicit"))
    if True:
        if clients:
            services = sorted({e.get("service") for e in clients if e.get("service")})
            n = len(clients)
            what = (f"{n} AWS client{'s' if n > 1 else ''}"
                    + (f" ({_join(services)})" if services else "")
                    + f" set{'s' if n == 1 else ''} no region, so the region is decided outside this code.")
            cons = max([AWS_SERVICE_CONSEQUENCE.get(x, 0.6) for x in services] or [0.6])
            dims = _dims(0.40 if home else 0.55, cons, 0.85, 0.90, novelty("default_region"))
            detail = (f"The repo says it runs in {home_name}, but {'this client does' if n == 1 else 'these clients do'} not repeat it." if home else "Nothing else in the repo states one.")
            out.append(Finding("default_region", what, detail,
                               "Pass the region on each client, so the repo states where it connects.",
                               clients[:4] + home_line, dims, _score(dims)))

    # Places the repo sends data to but never locates.
    groups: dict = {}
    for p in places:
        if p.kind == "vendor":
            groups.setdefault(p.category, []).append(p)
    for cat, ps in sorted(groups.items()):
        names = sorted(p.label for p in ps)
        n = len(ps)
        defaulted = [p.label for p in ps if p.defaulted]
        has_endpoint = any(e.kind == "endpoint" for p in ps for e in p.evidence)
        data = DATA_CLASS.get(cat, "requests")
        noun = CATEGORY_NOUN.get(cat, "outside service")
        count = (f"an {noun}" if noun[0] in "aeiou" else f"a {noun}") if n == 1 else f"{n} {noun}s"
        base = (f"This repo connects to {count}, {_join(names)}, "
                f"and nothing in it says where {_verb(n, 'it runs', 'they run')}.")
        extra = [f"What this repo sends {_verb(n, 'it', 'them')}, such as {data}, is handled somewhere the repo never names."]
        if sovereign:
            head = f"Everything this repo places is in {home_name}. {_join(names)} {_verb(n, 'is', 'are')} never placed."
            extra.insert(0, base)
        else:
            head = base
        if defaulted:
            extra.append(f"The {_join(sorted(defaulted))} client{'s' if len(defaulted) > 1 else ''} "
                         f"set{'s' if len(defaulted) == 1 else ''} no region or endpoint, so the SDK default decides.")
        surprise = SURPRISE_BASE.get(cat, 0.40) + (0.20 if sovereign else 0.0) + (0.10 if defaulted else 0.0)
        dims = _dims(surprise, CONSEQUENCE.get(cat, 0.4), 1.0 if has_endpoint else 0.85,
                     0.55 if has_endpoint else 0.75, novelty(f"unplaced_{cat}"))
        ev = tuple(e for p in ps for e in sorted(p.evidence, key=lambda x: (x.kind != "endpoint", x.where)))[:4]
        out.append(Finding(f"unplaced_{cat}", head, " ".join(extra),
                           "Find out where each one hosts its service, then record it next to the code that calls it.",
                           ev, dims, _score(dims)))

    # A replica or backup in another country.
    abroad = [p for p in places if p.kind == "region" and home and p.jur != home.jur
              and any(e.get("replica") for e in p.evidence)]
    for p in abroad:
        rep = tuple(e for e in p.evidence if e.get("replica"))
        hint = rep[0].get("hint")
        head = f"A backup or replica sits in {_country(p.jur)}, while the app runs in {home_name}."
        detail = (f'The repo marks it with the word "{hint}". ' if hint else "") + "Whatever it replicates is stored there too."
        dims = _dims(0.85, CONSEQUENCE["stored"], 1.0, 0.60, novelty("replica_abroad"))
        out.append(Finding("replica_abroad", head, detail,
                           "Move the replica into the home country, or record why it is allowed to leave.",
                           rep[:3] + home_line, dims, _score(dims)))

    # Infrastructure in more than one country, when no replica already says it.
    other = sorted({p.jur for p in places if p.kind == "region" and p.jur and home and p.jur != home.jur} - {p.jur for p in abroad})
    if home and other:
        names = _join([_country(j) for j in sorted(set(other) | {home.jur})])
        head = f"This repo puts infrastructure in {len(other) + 1} countries: {names}."
        ev = tuple(e for p in places if p.kind == "region" and p.jur in other for e in p.evidence)[:4] + home_line
        dims = _dims(0.70, 0.80, 1.0, 0.60, novelty("region_split"))
        out.append(Finding("region_split", head, "Data that moves between them crosses a border.",
                           "Decide which countries each kind of data may be in, and write the rule down.",
                           ev, dims, _score(dims)))

    if not home and any(p.kind == "vendor" for p in places):
        head = "Nothing in this repo says where it runs."
        dims = _dims(0.35, 0.50, 0.70, 0.80, novelty("no_home"))
        out.append(Finding("no_home", head, "No cloud region appears in the files that were read.",
                           "Choose a home region and write it into the deployment configuration.", (), dims, _score(dims)))

    out.sort(key=lambda f: (-f.score, f.kind, f.evidence[0].where if f.evidence else ""))
    return tuple(Finding(f.kind, f.headline, f.detail, f.fix, f.evidence, f.dims, f.score, _why(f, i))
                 for i, f in enumerate(out))


def _why(f: Finding, rank: int) -> str:
    d = dict(f.dims)
    top = sorted(((v, k) for k, v in d.items() if k != "novelty"), reverse=True)[:2]
    parts = [f"{k} {v:.2f}" for v, k in top]
    lead = "Ranked first" if rank == 0 else f"Ranked {rank + 1}"
    return f"{lead}: strongest on {parts[0]} and {parts[1]}. Score {f.score:.2f}."


def fingerprint(evidence: tuple, findings: tuple) -> str:
    cat = catalog()
    ordered = sorted(evidence, key=lambda e: (e.file, e.line, e.kind, e.data))
    body = {
        "evidence": [[e.kind, e.file, e.line, [list(p) for p in e.data]] for e in ordered],
        "findings": [[f.kind, f.score, [e.where for e in f.evidence]] for f in findings],
        "catalog": sorted({(r.provider, r.sha256) for r in cat.values()}),
    }
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def analyze(evidence: tuple, seen: frozenset = frozenset()) -> Report:
    home, places = build_places(evidence)
    flows = build_flows(home, places)
    findings = make_findings(evidence, home, places, seen)
    return Report(home, places, flows, findings, fingerprint(evidence, findings), len(evidence))
