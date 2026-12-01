"""From evidence to a map and a ranked list of findings.

Every finding is built from lines in the repository and cites them. Where the
repository does not say where something is, the place stays in fog. Nothing here
guesses where a vendor hosts anything.

Ranking looks at what a connection carries and what it is for, not only that it exists:
what travels (from words in the path and the line), how it moves, the business role of
the code around it, and how much of the finding is established as opposed to inferred
or still unresolved. Who owns and controls a provider is not known to this module. It
says so on every finding until the Atlas can answer it from sourced claims.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from dataclasses import dataclass
from typing import Optional

from .catalog import AWS_CODE, COUNTRY_NAME, COUNTRY_POINT, EU_MEMBERS, catalog, lookup
from .extract import Evidence

# How the five things we weigh add up. They sum to 1.
WEIGHTS = {"surprise": 0.30, "consequence": 0.25, "evidence": 0.20, "actionability": 0.15, "novelty": 0.10}
CLASS_BASE = {"model_api": 0.9, "vector_db": 0.8, "storage": 0.8, "telemetry": 0.55, "external": 0.5, "stored": 0.85}
SURPRISE_BASE = {"model_api": 0.60, "vector_db": 0.60, "storage": 0.55, "telemetry": 0.55, "external": 0.45}
DATA_CLASS = {"model_api": "prompts and answers", "vector_db": "embeddings", "storage": "stored files",
              "telemetry": "events and error reports", "external": "requests"}
CATEGORY_NOUN = {"model_api": "model provider", "vector_db": "vector database", "storage": "storage service",
                 "telemetry": "telemetry service", "external": "outside service"}
AWS_SERVICE_CONSEQUENCE = {"secretsmanager": 0.9, "kms": 0.9, "s3": 0.8, "dynamodb": 0.8, "rds": 0.8, "sqs": 0.6, "sns": 0.6}
MODEL_VENDORS = ("OpenAI", "Anthropic", "Mistral", "Groq", "Together", "Cohere", "Azure OpenAI", "Moonshot", "DeepSeek",
                 "Google AI", "Perplexity", "xAI", "OpenRouter", "Fireworks", "Replicate", "Hugging Face", "Zhipu", "Alibaba Qwen")
VECTOR_VENDORS = ("Pinecone", "Qdrant", "Weaviate", "Zilliz", "Upstash")

# What a connection carries. Matched on whole words from the file path and the line.
TIERS = (
    ("credentials", 1.00, ("password", "passwd", "secret", "token", "apikey", "credential", "oauth", "jwt", "session", "login", "signin")),
    ("financial data", 0.90, ("payment", "invoice", "billing", "charge", "checkout", "card", "payout", "subscription")),
    ("personal data", 0.85, ("email", "inquiry", "contact", "customer", "user", "profile", "signup", "subscribe", "patient", "phone",
                             "lead", "form", "chat", "prompt", "message", "member", "applicant", "candidate")),
    ("customer content", 0.80, ("document", "contract", "upload", "attachment", "signature", "embedding", "file", "storage", "bucket", "backup")),
    ("error reports, which carry request context", 0.60, ("sentry", "dsn", "exception", "traceback", "stacktrace")),
    ("usage data", 0.45, ("analytics", "tracking", "telemetry", "event", "metric", "gtag", "pixel", "error", "report")),
)
CORE_WORDS = {"backend", "server", "api", "functions", "auth", "payment", "payments", "checkout", "billing", "inquiry", "upload",
              "storage", "db", "database", "core", "lib", "routes", "route", "handler", "services", "service", "worker"}
EDGE_WORDS = {"plugins", "plugin", "integrations", "integration", "analytics", "tracking", "telemetry", "examples", "example", "scripts",
              "tools", "demo", "docs", "marketing", "assets", "sample"}
OUT_WORDS = re.compile(r"(?i)(fetch|\.post|\bpost\b|send|upload|putobject|put_object|insert|publish|emails?|submit|completions|embeddings?|write)")
LOAD_WORDS = re.compile(r"(?i)(<script|\.src\s*=|\bsrc\s*=|createelement|importscripts|\bcdn\b)")


@dataclass(frozen=True)
class Place:
    id: str
    label: str
    kind: str                 # app, region, vendor, internal
    jur: str = ""             # ISO country, EU, or empty when unresolved
    point: Optional[tuple] = None
    category: str = ""
    defaulted: bool = False   # a client with no region or endpoint set
    evidence: tuple = ()
    stated: bool = False      # the repo states a region in this vendor's own hostname

    @property
    def fog(self) -> bool:
        return self.point is None


@dataclass(frozen=True)
class Flow:
    src: str
    dst: str
    data: str
    crosses: bool             # leaves the home jurisdiction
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
    facets: tuple = ()        # (label, text) pairs: what travels, how, why it matters, who controls it, how sure we are


@dataclass(frozen=True)
class Stats:
    providers: int
    located: int
    unresolved_pct: int


@dataclass(frozen=True)
class Report:
    home: Optional[Place]
    places: tuple
    flows: tuple
    findings: tuple
    fingerprint: str
    evidence_count: int
    stats: Stats = Stats(0, 0, 0)
    home_is_default: bool = False


# ---- small helpers --------------------------------------------------------------------------

def _country(jur: str) -> str:
    return COUNTRY_NAME.get(jur, jur)


def _few(items, limit: int = 6) -> str:
    """A list for a headline: the first few by name, then a count."""
    items = list(items)
    if len(items) <= limit:
        return _join(items)
    return f"{', '.join(items[:limit])} and {len(items) - limit} more"


def _join(items) -> str:
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def _verb(n: int, one: str, many: str) -> str:
    return one if n == 1 else many


def _same_jur(a: str, b: str) -> bool:
    if a == b:
        return True
    return (a == "EU" and b in EU_MEMBERS) or (b == "EU" and a in EU_MEMBERS)


def _tokens(text: str) -> set:
    low = set(re.findall(r"[a-z]+", text.lower()))
    camel = {t.lower() for t in re.findall(r"[A-Z]?[a-z]+", text)}
    toks = low | camel
    toks |= {t[:-1] for t in toks if t.endswith("s") and len(t) > 3} | {t[:-2] for t in toks if t.endswith("es") and len(t) > 4}
    return toks


@dataclass(frozen=True)
class Signals:
    sensitivity: float
    sens_label: str
    words: tuple
    movement: float
    move_label: str
    context: float
    context_label: str


def signals(items) -> Signals:
    """What this connection carries, how it moves, and what it is for. Inferred from words, and labelled as inferred."""
    best = ("usage data", 0.20, ())
    move, move_label = 0.60, "called by the code"
    ctx_scores = []
    for e in items:
        toks = _tokens(e.file + " " + e.text)
        for label, score, words in TIERS:
            hit = tuple(sorted(w for w in words if w in toks))
            if hit and score > best[1]:
                best = (label, score, hit[:3])
        if OUT_WORDS.search(e.text):
            if move < 0.90:
                move, move_label = 0.90, "sent out by the code"
        elif LOAD_WORDS.search(e.text) and move <= 0.60:
            move, move_label = 0.50, "loaded into the visitor's browser"
        path = set(re.findall(r"[a-z]+", e.file.lower()))
        if path & EDGE_WORDS:
            ctx_scores.append((0.40, "an optional or edge feature"))
        elif path & CORE_WORDS:
            ctx_scores.append((1.00, "a core path"))
    ctx = max(ctx_scores) if ctx_scores else (0.70, "supporting code")
    return Signals(best[1], best[0], best[2], move, move_label, ctx[0], ctx[1])


def _consequence(sig: Signals, class_base: float) -> float:
    return round(0.35 * sig.sensitivity + 0.25 * sig.movement + 0.25 * sig.context + 0.15 * class_base, 3)


def _facets(sig: Signals, established: str, unresolved: str, control: str) -> tuple:
    travels = sig.sens_label + (f" (words: {', '.join(sig.words)})" if sig.words else "")
    return (
        ("What travels", travels + ". Inferred from words in the path and the line."),
        ("How it moves", sig.move_label[0].upper() + sig.move_label[1:] + "."),
        ("What it is for", "Sits in " + sig.context_label + "."),
        ("Who controls it", control),
        ("Established", established),
        ("Unresolved", unresolved),
    )


CONTROL_UNRESOLVED = ("Unresolved. Who owns {v} and which jurisdictions can compel it is not in this repo. "
                      "The Atlas answers that from sourced claims.")


def _dims(surprise, consequence, evidence, actionability, novelty) -> tuple:
    vals = {"surprise": min(1.0, surprise), "consequence": min(1.0, consequence), "evidence": evidence,
            "actionability": actionability, "novelty": novelty}
    return tuple(sorted((k, round(v, 3)) for k, v in vals.items()))


def _score(dims: tuple) -> float:
    return round(sum(WEIGHTS[k] * v for k, v in dims), 4)


# ---- places -----------------------------------------------------------------------------------

def _is_aws_regional_endpoint(e: Evidence) -> bool:
    return e.kind == "endpoint" and e.get("vendor") == "AWS" and bool(AWS_CODE.search(e.get("host", "")))


def _group(regions: list) -> dict:
    out: dict = {}
    for e in regions:
        out.setdefault((e.get("provider"), e.get("code")), []).append(e)
    return out


def build_places(evidence: tuple) -> tuple:
    regions = [e for e in evidence if e.kind == "region" and e.get("jur")]
    firm = [e for e in regions if not e.get("default") and not e.get("replica")]
    pool = firm or [e for e in regions if not e.get("replica")]
    home_default = bool(pool) and not firm
    primary = Counter((e.get("provider"), e.get("code")) for e in pool)
    home = None
    if primary:
        (prov, code), _ = sorted(primary.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        info = lookup(code, prov)
        home = Place("app", f"app in {_country(info.jur)}" + (" by default" if home_default else ""), "app", info.jur, info.point,
                     evidence=tuple(e for e in pool if e.get("code") == code))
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
            v = vendors.setdefault(e.get("vendor"), {"cat": "", "ev": [], "defaulted": False, "stated": ""})
            v["ev"].append(e)
            if e.kind == "endpoint":
                v["cat"] = e.get("category")
                if e.get("region_jur"):
                    v["stated"] = e.get("region_jur")
            elif not e.get("explicit"):
                v["defaulted"] = True
    for name, v in sorted(vendors.items()):
        cat = v["cat"] or ("model_api" if name in MODEL_VENDORS else "vector_db" if name in VECTOR_VENDORS else "external")
        jur = v["stated"]
        label = f"{name}, {_country(jur)}" if jur else name
        places.append(Place(f"vendor:{name}", label, "vendor", jur, COUNTRY_POINT.get(jur) if jur else None, category=cat,
                            defaulted=v["defaulted"] and not jur, evidence=tuple(v["ev"]), stated=bool(jur)))
    seen = set()
    for e in evidence:
        if e.kind in ("internal", "service"):
            key = e.get("host") or e.get("name")
            if key in seen:
                continue
            seen.add(key)
            places.append(Place(f"internal:{key}", key, "internal", home.jur if home else "", home.point if home else None,
                                category="internal", evidence=(e,)))
    return home, tuple(places), home_default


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
        crosses = bool(home and p.jur and not _same_jur(p.jur, home.jur))
        flows.append(Flow("app", p.id, data, crosses, p.fog and p.kind != "internal"))
    return tuple(flows)


def _stats(places: tuple) -> Stats:
    vendors = [p for p in places if p.kind == "vendor"]
    unresolved = [p for p in vendors if p.fog]
    located = sum(1 for p in places if p.kind in ("region", "vendor") and p.point) + (1 if places[0].evidence and places[0].point else 0)
    pct = round(100 * len(unresolved) / len(vendors)) if vendors else 0
    return Stats(len(vendors), located, pct)


# ---- findings ----------------------------------------------------------------------------------

def _env_role(path: str) -> str:
    toks = set(re.findall(r"[a-z]+", path.lower()))
    if toks & {"prod", "production", "live"}:
        return "prod"
    if toks & {"staging", "stage", "preprod"}:
        return "staging"
    if toks & {"dev", "development", "local", "test", "sandbox"}:
        return "dev"
    return "base"


def make_findings(evidence: tuple, home: Optional[Place], places: tuple, seen: frozenset, home_default: bool) -> tuple:
    out = []
    home_name = _country(home.jur) if home else None
    home_line = home.evidence[:1] if home else ()
    placed = {p.jur for p in places if p.kind in ("app", "region", "vendor") and p.jur and not (p.kind == "app" and home_default)}
    sovereign = bool(home) and not home_default and len(placed) == 1

    def novelty(kind: str) -> float:
        return 0.4 if kind in seen else 1.0

    vendors = [p for p in places if p.kind == "vendor"]

    # A region the repo only falls back to.
    defaults = [e for e in evidence if e.kind == "region" and e.get("default") and e.get("jur") and not e.get("replica")
                and not re.search(r"(?i)(example|sample|template|\.dist)", e.file)]
    if defaults:
        e0 = defaults[0]
        jur = e0.get("jur")
        base = signals(defaults[:3])
        sig = Signals(max(base.sensitivity, 0.8), base.sens_label if base.sensitivity >= 0.8 else "customer content",
                      base.words, 0.8, "stored by the code", base.context, base.context_label)
        head = f"Where this repo stores data is a fallback: {_country(jur)}, unless someone overrides it."
        dims = _dims(0.90, _consequence(sig, CLASS_BASE["stored"]), 1.0, 0.90, novelty("region_default"))
        out.append(Finding("region_default", head,
                           f"The region {e0.get('code')} is written as the default. An operator who sets nothing gets {_country(jur)}, "
                           f"and nothing in the code refuses to start without a choice.",
                           "Make the region a required setting with no fallback, or record why this default is acceptable.",
                           tuple(defaults[:3]), dims, _score(dims),
                           facets=_facets(sig, f"The fallback value on {e0.where}.", "Whether any deployment overrides it.",
                                          "Whoever runs the deployment decides, or the default does.")))

    # A cloud client that sets no region.
    clients = tuple(e for e in evidence if e.kind == "client" and e.get("vendor") == "AWS" and not e.get("explicit"))
    if clients:
        services = sorted({e.get("service") for e in clients if e.get("service")})
        n = len(clients)
        what = (f"{n} AWS client{'s' if n > 1 else ''}" + (f" ({_join(services)})" if services else "")
                + f" set{'s' if n == 1 else ''} no region, so the region is decided outside this code.")
        sig = signals(clients)
        svc = max([AWS_SERVICE_CONSEQUENCE.get(x, 0.6) for x in services] or [0.6])
        cons = round(svc * 0.7 + _consequence(sig, 0.7) * 0.3, 3)
        dims = _dims(0.40 if home else 0.55, cons, 0.85, 0.90, novelty("default_region"))
        detail = (f"The repo says it runs in {home_name}, but {'this client does' if n == 1 else 'these clients do'} not repeat it."
                  if home else "Nothing else in the repo states one.")
        out.append(Finding("default_region", what, detail, "Pass the region on each client, so the repo states where it connects.",
                           clients[:4] + home_line, dims, _score(dims),
                           facets=_facets(sig, "The client call has no region argument.", "The region the environment supplies.",
                                          "Cloud account holder.")))

    # Places the repo sends data to but never locates.
    groups: dict = {}
    for p in vendors:
        if p.fog:
            groups.setdefault(p.category, []).append(p)
    for cat, ps in sorted(groups.items()):
        names = sorted(p.label for p in ps)
        n = len(ps)
        per = {p.id: signals(p.evidence) for p in ps}
        top = max(ps, key=lambda p: (_consequence(per[p.id], CLASS_BASE.get(cat, 0.5)), p.label))
        sig = per[top.id]
        cons = _consequence(sig, CLASS_BASE.get(cat, 0.5))
        defaulted = [p.label for p in ps if p.defaulted]
        has_endpoint = any(e.kind == "endpoint" for p in ps for e in p.evidence)
        data = DATA_CLASS.get(cat, "requests")
        noun = CATEGORY_NOUN.get(cat, "outside service")
        count = (f"an {noun}" if noun[0] in "aeiou" else f"a {noun}") if n == 1 else f"{n} {noun}s"
        base = f"This repo connects to {count}, {_few(names)}, and nothing in it says where {_verb(n, 'it runs', 'they run')}."
        extra = [f"What this repo sends {_verb(n, 'it', 'them')}, such as {data}, is handled somewhere the repo never names."]
        if sig.sensitivity >= 0.85:
            extra.insert(0, (f"The most consequential is {top.label}: it carries {sig.sens_label}." if n > 1
                             else f"It carries {sig.sens_label}."))
        if sovereign:
            head = f"Every location this repo states is in {home_name}. {_few(names)} {_verb(n, 'does', 'do')} not say where {_verb(n, 'it runs', 'they run')}."
            extra.insert(0, base)
        else:
            head = base
        if defaulted:
            extra.append(f"The {_join(sorted(defaulted))} client{'s' if len(defaulted) > 1 else ''} "
                         f"set{'s' if len(defaulted) == 1 else ''} no region or endpoint, so the SDK default decides.")
        surprise = (SURPRISE_BASE.get(cat, 0.45) + (0.20 if sovereign else 0.0) + (0.10 if defaulted else 0.0)
                    + (0.10 if sig.sensitivity >= 0.85 else 0.0))
        strength = 1.0 if has_endpoint else 0.85
        dims = _dims(surprise, cons, round(strength * 0.95, 3), 0.55 if has_endpoint else 0.75, novelty(f"unplaced_{cat}"))
        ev = tuple(e for p in sorted(ps, key=lambda p: p.id != top.id)
                   for e in sorted(p.evidence, key=lambda x: (x.kind != "endpoint", x.where)))[:4]
        out.append(Finding(f"unplaced_{cat}", head, " ".join(extra),
                           "Find out where each one hosts its service, then record it next to the code that calls it.", ev, dims, _score(dims),
                           facets=_facets(sig, "The host or client named in the lines above." if has_endpoint else "A client for it is created in code.",
                                          f"Where {top.label} processes data.", CONTROL_UNRESOLVED.format(v=top.label))))

    # A replica or backup in another jurisdiction.
    abroad = [p for p in places if p.kind == "region" and home and p.jur and not _same_jur(p.jur, home.jur)
              and any(e.get("replica") for e in p.evidence)]
    for p in abroad:
        rep = tuple(e for e in p.evidence if e.get("replica"))
        hint = rep[0].get("hint")
        base = signals(rep)
        sig = Signals(max(base.sensitivity, 0.8), "customer records", base.words, 0.8, "replicated by the platform", 1.0, "a core path")
        head = f"A backup or replica sits in {_country(p.jur)}, while the app runs in {home_name}."
        detail = (f'The repo marks it with the word "{hint}". ' if hint else "") + "Whatever it replicates is stored there too."
        dims = _dims(0.85, max(CLASS_BASE["stored"], _consequence(sig, 0.85)), 1.0, 0.60, novelty("replica_abroad"))
        out.append(Finding("replica_abroad", head, detail, "Move the replica into the home country, or record why it is allowed to leave.",
                           rep[:3] + home_line, dims, _score(dims),
                           facets=_facets(sig, f"The region line on {rep[0].where}.", "What the replica holds.",
                                          "Whoever operates the cloud account in " + _country(p.jur) + ".")))

    # Infrastructure in more than one jurisdiction, when no replica already says it.
    other = sorted({p.jur for p in places if p.kind in ("region", "vendor") and p.jur and home and not _same_jur(p.jur, home.jur)}
                   - {p.jur for p in abroad})
    if home and other:
        names = _join([_country(j) for j in sorted(set(other) | {home.jur})])
        head = f"This repo puts infrastructure in {len(other) + 1} jurisdictions: {names}."
        ev = tuple(e for p in places if p.kind in ("region", "vendor") and p.jur in other
                   for e in p.evidence if e.kind in ("region", "endpoint"))[:4] + home_line
        dims = _dims(0.70, 0.80, 1.0, 0.60, novelty("region_split"))
        out.append(Finding("region_split", head, "Data that moves between them crosses a border.",
                           "Decide which jurisdictions each kind of data may be in, and write the rule down.", ev, dims, _score(dims),
                           facets=(("Established", "Each place is named by a region code or a regional hostname in the lines above."),)))

    # A claim in prose or comments that the executable configuration contradicts.
    declared = [e for e in evidence if e.kind == "declared"]
    actual = [e for e in evidence if e.kind == "region" and e.get("jur") and not e.get("replica") and not e.get("default")]
    actual += [e for e in evidence if e.kind == "endpoint" and e.get("region_jur")]
    for d in declared[:1]:
        clash = sorted((a for a in actual if not _same_jur(d.get("jur"), a.get("jur") or a.get("region_jur"))),
                       key=lambda a: (_env_role(a.file) != "prod", not a.file.endswith((".tf", ".tfvars")), a.file, a.line))
        if clash:
            a = clash[0]
            aj = a.get("jur") or a.get("region_jur")
            head = f"This repo says data stays in {_country(d.get('jur'))}. Its own configuration puts some in {_country(aj)}."
            dims = _dims(0.95, 0.90, 0.95, 0.90, novelty("declared_vs_actual"))
            out.append(Finding("declared_vs_actual", head,
                               "A written claim and the executable configuration disagree. Configuration is what runs.",
                               "Change the claim or change the configuration, so the two agree.", (d, a), dims, _score(dims),
                               facets=(("Established", "Both lines are in the repo and cited above."),
                                       ("Unresolved", "Which deployment is the live one."))))

    # Production deploys somewhere the base configuration does not.
    by_env: dict = {}
    for e in actual:
        if e.kind == "region":
            by_env.setdefault(_env_role(e.file), []).append(e)
    if "prod" in by_env:
        pj = {e.get("jur") for e in by_env["prod"]}
        for other_role in ("base", "dev", "staging"):
            oj = {e.get("jur") for e in by_env.get(other_role, [])}
            if oj and not any(_same_jur(a, b) for a in pj for b in oj):
                pe = by_env["prod"][0]
                oe = sorted(by_env[other_role], key=lambda a: (not a.file.endswith((".tf", ".tfvars")), a.file, a.line))[0]
                head = f"Production deploys to {_country(pe.get('jur'))}. The {other_role} configuration says {_country(oe.get('jur'))}."
                dims = _dims(0.85, 0.85, 1.0, 0.85, novelty("env_override"))
                out.append(Finding("env_override", head, "Someone reading the base configuration would think data stays elsewhere.",
                                   "Align the environments, or state the difference where a reader will see it.", (pe, oe), dims, _score(dims),
                                   facets=(("Established", "Both region lines are in the repo and cited above."),)))
                break

    # Declared dependencies that code never uses, and the reverse.
    deps = {e.get("vendor"): e for e in evidence if e.kind == "dependency"}
    used = {p.id.split(":", 1)[1] for p in vendors}
    unused = sorted(v for v in deps if v not in used)
    if unused:
        n = len(unused)
        head = f"{_join(unused)} {_verb(n, 'is', 'are')} declared as {_verb(n, 'a dependency', 'dependencies')}, but no call to {_verb(n, 'it', 'them')} was recognised in the code."
        dims = _dims(0.60, 0.35, 0.80, 0.70, novelty("unused_dependency"))
        out.append(Finding("unused_dependency", head,
                           "The declared architecture is larger than the one that runs. A reader of the manifest will assume data goes there.",
                           "Remove the dependency, or add the call that justifies it.", tuple(deps[v] for v in unused[:4]), dims, _score(dims),
                           facets=(("Established", "The package line in the manifest, and no client or endpoint for it anywhere else."),
                                   ("Unresolved", "Whether it is called through a path this scan does not read."))))
    sdk_vendors = {e.get("vendor") for e in evidence if e.kind == "client" and e.get("vendor") != "AWS"}
    missing = sorted(v for v in sdk_vendors if v not in deps) if deps else []
    if missing:
        n = len(missing)
        ev = tuple(e for e in evidence if e.kind == "client" and e.get("vendor") in missing)[:4]
        head = f"{_join(missing)} {_verb(n, 'is', 'are')} called in code but not declared as {_verb(n, 'a dependency', 'dependencies')}."
        dims = _dims(0.60, 0.40, 0.80, 0.70, novelty("undeclared_dependency"))
        out.append(Finding("undeclared_dependency", head, "The manifest understates where data goes.",
                           "Declare the dependency, so a review of the manifest sees it.", ev, dims, _score(dims),
                           facets=(("Established", "A client for it is created in the lines above."),
                                   ("Unresolved", "Whether another manifest declares it."))))

    # No geography at all.
    if not home and not any(p.kind == "region" for p in places) and vendors and all(p.fog for p in vendors):
        n = len(vendors)
        unplaced = tuple(e for e in evidence if e.kind == "region_unplaced")
        if unplaced:
            names = sorted({str(e.get("value")) for e in unplaced})
            head = "A region is named in this repository, but this product cannot place it."
            detail = (f"{_join(names)} {_verb(len(names), 'is', 'are')} written in the files read. "
                      f"This product does not place that provider's regions, so it draws no location for {_verb(len(names), 'it', 'them')}.")
        else:
            head = "Your infrastructure has a geography. This repository doesn't know it."
            detail = (f"This repo identifies {n} external provider{'s' if n != 1 else ''} without establishing where "
                      f"{'it' if n == 1 else 'any of them'} process{'es' if n == 1 else ''} data.")
        sig = max((signals(p.evidence) for p in vendors), key=lambda s: _consequence(s, 0.7))
        dims = _dims(0.70 + min(0.20, 0.04 * n), _consequence(sig, 0.7), 1.0, 0.80, novelty("no_geography"))
        ev = unplaced[:4] + (tuple(e for p in vendors for e in p.evidence if e.kind == "endpoint")[:4] or tuple(e for p in vendors for e in p.evidence)[:4])
        out.append(Finding("no_geography", head, detail,
                           "Choose a home region and write it into the deployment configuration, then record where each provider runs." if not unplaced
                           else "Check where each provider runs against the region named, and record it in the deployment configuration.",
                           ev, dims, _score(dims),
                           facets=(("Established", f"{n} provider{'s are' if n != 1 else ' is'} named in the lines above. "
                                                   + ("A region is written in the files, but it is not one this product can place." if unplaced
                                                    else "No cloud region that this product can place appears in the files read.")),
                                   ("Unresolved", "Where any of them processes data, and who controls them."))))

    out.sort(key=lambda f: (-f.score, f.kind, f.evidence[0].where if f.evidence else ""))
    return tuple(Finding(f.kind, f.headline, f.detail, f.fix, f.evidence, f.dims, f.score, _why(f, i), f.facets)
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
    home, places, home_default = build_places(evidence)
    flows = build_flows(home, places)
    findings = make_findings(evidence, home, places, seen, home_default)
    return Report(home, places, flows, findings, fingerprint(evidence, findings), len(evidence), _stats(places), home_default)
