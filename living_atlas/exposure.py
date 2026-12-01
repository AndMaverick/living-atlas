"""Who stands behind the providers a repository uses.

The scanner says which vendors a repository talks to. The Atlas says who owns
each vendor, where each is domiciled, and which infrastructure providers host
it. This module joins the two for any date. It states only what a claim in the
Atlas says, names the claim, and says plainly where the Atlas has nothing.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from typing import Iterable, Optional

from . import snapshot
from .catalog import COUNTRY_NAME, EU_MEMBERS
from .store import Atlas, Node, jurisdictions, ultimate_parents


# Scanner vendor name -> organization in the Atlas. Names only: a vendor appears here
# when the Atlas holds a claim about that very organization. Product names that belong
# to a bigger company (Google Cloud Storage, Azure) stay out until a claim says so.
VENDOR_ORG = {
    "OpenAI": "org:openai-group-pbc", "PostHog": "org:posthog-inc", "Sentry": "org:sentry",
    "Segment": "org:segment-io-inc", "Twilio": "org:twilio-inc", "AWS": "org:amazon-web-services-inc",
    "Cloudflare R2": "org:cloudflare-inc", "GitHub": "org:github", "Anthropic": "org:anthropic", "Pinecone": "org:pinecone-systems-inc",
    "Stripe": "org:stripe", "Datadog": "org:datadog-inc", "New Relic": "org:new-relic-inc", "Supabase": "org:supabase-inc",
    "Resend": "org:resend", "Okta": "org:okta-inc", "Auth0": "org:auth0-llc",
    "Cohere": "org:cohere-inc", "Weaviate": "org:weaviate-bv", "Zilliz": "org:zilliz",
    "Mistral": "org:mistral-ai", "Groq": "org:groq-inc", "DeepSeek": "org:deepseek", "Moonshot": "org:moonshot-ai",
    "Hugging Face": "org:hugging-face-inc", "Qdrant": "org:qdrant-solutions", "Vercel": "org:vercel-inc", "PayPal": "org:paypal-holdings-inc",
    "xAI": "org:x-ai", "Upstash": "org:upstash-inc",
    # products of a larger company, mapped to that company as targets.json records them
    "Google AI": "org:google-llc", "Firebase": "org:google-llc", "Microsoft Entra": "org:microsoft-corp", "Alibaba Qwen": "org:alibaba-group",
    "SendGrid": "org:twilio-inc", "Slack": "org:salesforce-inc", "Salesforce": "org:salesforce-inc",
}


def load_atlas(path: str = "") -> Atlas:
    return Atlas.load(path or snapshot.claims_path())


NAMES = {
    "org:amazon.com-inc": "Amazon.com, Inc.", "org:amazon-web-services-inc": "Amazon Web Services, Inc.",
    "org:alphabet-inc": "Alphabet Inc.", "org:google-llc": "Google LLC", "org:microsoft-corp": "Microsoft Corporation",
    "org:github": "GitHub", "org:twilio-inc": "Twilio Inc.", "org:segment-io-inc": "Segment.io, Inc.",
    "org:openai-foundation": "the OpenAI Foundation", "org:openai-group-pbc": "OpenAI Group PBC",
    "org:posthog-inc": "PostHog Inc.", "org:sentry": "Sentry", "org:cloudflare-inc": "Cloudflare, Inc.",
    "org:coreweave-inc": "CoreWeave, Inc.", "org:oracle-cloud-infrastructure": "Oracle Cloud Infrastructure",
    "org:cerebras": "Cerebras", "org:snowflake-inc": "Snowflake, Inc.", "org:taskus-llc": "TaskUs, LLC", "org:salesforce": "Salesforce",
    "org:pylon-labs": "Pylon Labs", "org:accenture-international-limited": "Accenture International Limited",
    "org:fivetran-inc": "Fivetran, Inc.", "org:cinder-technologies-inc": "Cinder Technologies, Inc.",
    "org:anthropic": "Anthropic", "org:pinecone-systems-inc": "Pinecone Systems, Inc.", "org:stripe": "Stripe",
    "org:amazon-internet-services-private-limited": "Amazon Internet Services Private Limited", "org:databricks-inc": "Databricks, Inc.",
    "org:datadog-inc": "Datadog, Inc.", "org:okta-inc": "Okta, Inc.", "org:auth0-llc": "Auth0, LLC", "org:mongodb-inc": "MongoDB, Inc.",
    "org:supabase-inc": "Supabase, Inc.", "org:fly-io-inc": "Fly.io, Inc.", "org:vercel-inc": "Vercel, Inc.", "org:upstash-inc": "Upstash, Inc.",
    "org:resend": "Resend", "org:cohere-inc": "Cohere", "org:mistral-ai": "Mistral AI", "org:groq-inc": "Groq", "org:deepseek": "DeepSeek", "org:moonshot-ai": "Moonshot AI",
    "org:hugging-face-inc": "Hugging Face, Inc.", "org:qdrant-solutions": "Qdrant Solutions GmbH", "org:x-ai": "xAI", "org:alibaba-group": "Alibaba Group Holding Limited",
    "org:grafana-labs": "Grafana Labs", "org:adyen-nv": "Adyen N.V.", "org:plaid-inc": "Plaid Inc.", "org:t-rowe-price-group-inc": "T. Rowe Price Group, Inc.",
    "org:ovhcloud": "OVHcloud", "org:hugging-face-sas": "Hugging Face, SAS", "org:weaviate-bv": "Weaviate B.V.", "org:zilliz": "Zilliz", "org:chroma": "Chroma",
    "org:oracle-corp": "Oracle Corporation", "org:meta-platforms-inc": "Meta Platforms, Inc.", "org:paypal-holdings-inc": "PayPal Holdings, Inc.",
    "org:block-inc": "Block, Inc.", "org:salesforce-inc": "Salesforce, Inc.", "org:slack-technologies-inc": "Slack Technologies, Inc.", "org:planetscale-inc": "PlanetScale, Inc.", "org:new-relic-inc": "New Relic, Inc.", "org:fastly-inc": "Fastly",
    "org:workos-inc": "WorkOS, Inc.", "org:merge-api-inc": "Merge API, Inc.", "org:cloudflare-ltd": "Cloudflare, Ltd.",
}


def org_label(org: str) -> str:
    return NAMES.get(org, org.split(":", 1)[1])


def jur_label(code: str) -> str:
    return COUNTRY_NAME.get(code, code)


def _same(a: str, b: str) -> bool:
    return a == b or (a == "EU" and b in EU_MEMBERS) or (b == "EU" and a in EU_MEMBERS)


@dataclass(frozen=True)
class Host:
    org: str                   # the organization that hosts
    parents: tuple             # its ultimate parents on that date
    jurs: tuple                # data locations the provider's page states
    coverage: str              # "stated" or "partial"
    claim: str                 # claim id
    status: str
    named_as: str = ""
    chosen: bool = False       # the page says the customer picks this host


@dataclass(frozen=True)
class Vendor:
    name: str
    org: str
    known: bool                # the Atlas holds at least one claim about this organization
    parents: tuple             # ultimate parents on that date
    stakes: tuple              # (owner, share or None, claim id) for direct owners
    domiciles: tuple           # (organization, jurisdiction, state, claim id) across the ownership chain
    hosts: tuple
    processors: tuple = ()     # (organization, purpose, claim id): entities that handle this vendor's data


@dataclass(frozen=True)
class Group:
    parent: str
    members: tuple             # (vendor name, relation) relation: "owns", "hosts", "is"
    claims: tuple


@dataclass(frozen=True)
class Reach:
    vendor: str
    jur: str
    via: str                   # plain words: how the vendor is tied to that jurisdiction
    claim: str


@dataclass(frozen=True)
class Exposure:
    as_of: str
    vendors: tuple
    unknown: tuple             # vendor names with no claims at all
    groups: tuple              # concentration: several vendors that share one parent
    reach: tuple               # jurisdictions that vendors are tied to
    outside: tuple             # jurisdictions tied to vendors where the repo places nothing
    placed: tuple
    own: tuple = ()            # the repo places this vendor's resources in one jurisdiction; its operator is domiciled in another
    lineage: tuple = ()        # plain sentences: who owns whom, since when, how sure
    convergence: tuple = ()    # (category, vendors, parents): look independent, rest on the same infrastructure
    undocumented: tuple = ()   # vendors the Atlas knows, with no relationship documented to the evidence standard yet
    crossings: tuple = ()      # a host stores data where the repo places it, and sits under a parent domiciled elsewhere


def _owner_stakes(node: Node) -> tuple:
    return tuple((l.owner.org, l.share, l.claim_id) for l in node.owners)


def _domicile_claims(atlas: Atlas, orgs: Iterable[str], as_of: str) -> list:
    wanted = set(orgs)
    return [c for c in atlas.true_at(as_of, predicate="domiciled_in") if c.subject in wanted]


def _orgs_in(node: Node) -> set:
    out = {node.org}
    for l in node.owners:
        out |= _orgs_in(l.owner)
    return out


def _hosts(atlas: Atlas, org: str, as_of: str) -> tuple:
    out = []
    for c in atlas.true_at(as_of, predicate="runs_on", subject=org):
        parents = tuple(ultimate_parents(atlas.chain(c.object, as_of)))
        jurs = tuple(x for x in (c.attr("jurs", "") or "").split(",") if x)
        out.append(Host(c.object, parents, jurs, c.attr("coverage", "stated"), c.id, c.status, c.attr("named_as", ""), c.attr("selectable", "") == "customer"))
    return tuple(sorted(out, key=lambda h: h.org))


def _lineage(atlas: Atlas, node: Node, lines: list) -> None:
    for l in node.owners:
        c = atlas.get(l.claim_id)
        bits = []
        if l.share:
            bits.append(("roughly " if c.attr("precision") == "roughly" else "") + f"{round(l.share * 100)}%")
        if c.attr("control"):
            bits.append(f"it {c.attr('control')}")
        since = f"since {c.valid_from}" if c.attr("basis", "").startswith(("acquisition", "date is when")) else f"listed as of {c.valid_from}"
        bits += [since, c.status]
        lines.append(f"{org_label(node.org)} is owned by {org_label(l.owner.org)} ({', '.join(bits)}).")
        _lineage(atlas, l.owner, lines)


def vendors_in(evidence: Iterable) -> list:
    # A vendor that is only declared in a manifest, with no call or address anywhere, is not a live dependency.
    names = {e.get("vendor") for e in evidence if e.kind in ("endpoint", "client") and e.get("vendor")}
    return sorted(names)


def placed_by_vendor(report) -> dict:
    """Where the repository itself puts each vendor's resources, when it says so."""
    out: dict = {}
    for p in report.places:
        if p.kind == "vendor" and p.jur and p.stated:
            out.setdefault(p.id.split(":", 1)[1], set()).add(p.jur)
        elif p.kind == "region" and p.jur and p.id.startswith("region:aws:"):
            out.setdefault("AWS", set()).add(p.jur)
    h = report.home
    if h and not report.home_is_default and h.jur and h.evidence and h.evidence[0].get("provider") == "aws":
        out.setdefault("AWS", set()).add(h.jur)
    return {k: tuple(sorted(v)) for k, v in out.items()}


def placed_jurisdictions(report) -> tuple:
    """Jurisdictions where the repository itself places something it has stated."""
    out = {p.jur for p in report.places if p.kind in ("region", "vendor") and p.jur}
    if report.home and not report.home_is_default and report.home.jur:
        out.add(report.home.jur)
    return tuple(sorted(out))


def build(vendor_names: Iterable, atlas: Atlas, as_of: Optional[str] = None, placed: Iterable = (), placed_by: Optional[dict] = None,
          categories: Optional[dict] = None) -> Exposure:
    as_of = as_of or date.today().isoformat()
    placed = tuple(sorted(set(placed)))
    placed_by = placed_by or {}
    vendors, unknown, lineage, undocumented = [], [], [], []
    for name in sorted(set(vendor_names)):
        org = VENDOR_ORG.get(name)
        if not org:
            unknown.append(name)
            continue
        node = atlas.chain(org, as_of)
        hosts = _hosts(atlas, org, as_of)
        anything = bool(node.owners or node.domiciles or hosts or atlas.true_at(as_of, predicate="subprocessor_of", obj=org))
        orgs = _orgs_in(node)
        dom = tuple((c.subject, c.object.split(":", 1)[1], c.attr("state", ""), c.id) for c in _domicile_claims(atlas, orgs, as_of))
        if not anything:
            undocumented.append(name)
            continue
        procs = tuple(sorted((c.subject, c.attr("purpose", ""), c.id) for c in atlas.true_at(as_of, predicate="subprocessor_of", obj=org)))
        vendors.append(Vendor(name, org, True, tuple(ultimate_parents(node)), _owner_stakes(node), dom, hosts, procs))
        _lineage(atlas, node, lineage)
        for o in sorted(_orgs_in(node)):
            for c in atlas.true_at(as_of, predicate="governs", obj=o):
                lineage.append(f"{org_label(o)} is governed by {org_label(c.subject)} ({c.attr('basis', '').split(';')[0]}, {c.status}).")

    # Concentration: who stands behind more than one vendor, by owning it, hosting it or being it.
    members: dict = {}
    for v in vendors:
        seen = set()
        for p in v.parents:
            rel = "is" if p == v.org else "owns"
            members.setdefault(p, []).append((v.name, rel, ()))
            seen.add(p)
        for h in v.hosts:
            for p in h.parents:
                if p in seen and p != v.org:
                    continue
                members.setdefault(p, []).append((v.name, "hosts", (h.claim,)))
                seen.add(p)
    groups = []
    for parent, ms in members.items():
        names = {m[0] for m in ms}
        if len(names) >= 2:
            claims = tuple(sorted({c for m in ms for c in m[2]}))
            groups.append(Group(parent, tuple(sorted({(m[0], m[1]) for m in ms})), claims))
    groups.sort(key=lambda g: (-len({m[0] for m in g.members}), g.parent))

    # Jurisdictional reach: where each vendor's owners and its hosts' owners are domiciled.
    reach = []
    for v in vendors:
        for org, jur, state, cid in v.domiciles:
            where = f"{jur_label(jur)}{' (' + state + ')' if state else ''}"
            who = "the vendor" if org == v.org else f"{org_label(org)}, in its ownership chain,"
            reach.append(Reach(v.name, jur, f"{who} is domiciled in {where}", cid))
        for h in v.hosts:
            hnode = atlas.chain(h.org, as_of)
            for c in _domicile_claims(atlas, _orgs_in(hnode), as_of):
                jur = c.object.split(":", 1)[1]
                state = c.attr("state", "")
                where = f"{jur_label(jur)}{' (' + state + ')' if state else ''}"
                who = org_label(c.subject)
                reach.append(Reach(v.name, jur, f"it is hosted by {org_label(h.org)}; {who} is domiciled in {where}", c.id))
    seen_r, uniq = set(), []
    for r in reach:
        k = (r.vendor, r.jur, r.via)
        if k not in seen_r:
            seen_r.add(k)
            uniq.append(r)
    reach = tuple(sorted(uniq, key=lambda r: (r.jur, r.vendor, r.via)))
    outside = tuple(sorted({r.jur for r in reach if placed and not any(_same(r.jur, p) for p in placed)}))
    crossings = []
    for v in vendors:
        for h in v.hosts:
            here = [j for j in h.jurs if any(_same(j, p) for p in placed)]
            if not here:
                continue
            hnode = atlas.chain(h.org, as_of)
            doms = [(c.subject, c.object.split(":", 1)[1], c.attr("state", ""), c.id) for c in _domicile_claims(atlas, _orgs_in(hnode), as_of)]
            elsewhere = [d for d in doms if not any(_same(d[1], p) for p in placed)]
            if elsewhere:
                crossings.append((v.name, h.org, tuple(here), tuple(elsewhere), h.claim))
    own = []
    for v in vendors:
        here = placed_by.get(v.name, ())
        if not here:
            continue
        elsewhere = [d for d in v.domiciles if not any(_same(d[1], j) for j in here)]
        if elsewhere:
            own.append((v.name, tuple(here), tuple(elsewhere)))
    return Exposure(as_of, tuple(vendors), tuple(unknown), tuple(groups), reach, outside, placed, tuple(own), tuple(lineage), _convergence(vendors, categories or {}), tuple(undocumented), tuple(crossings))


def _convergence(vendors: list, categories: dict) -> tuple:
    """Providers in one role that look like a choice but share infrastructure parents, where the Atlas documents it."""
    by_cat: dict = {}
    for v in vendors:
        cat = categories.get(v.name)
        parents = {p for h in v.hosts if not getattr(h, "chosen", False) for p in h.parents}
        if cat and parents:
            by_cat.setdefault(cat, []).append((v.name, frozenset(parents)))
    out = []
    for cat, members in sorted(by_cat.items()):
        if len(members) < 2:
            continue
        common = frozenset.intersection(*[m[1] for m in members])
        if common:
            out.append((cat, tuple(sorted(m[0] for m in members)), tuple(sorted(common))))
    return tuple(out)


def history(vendor_names: Iterable, atlas: Atlas, t1: str, t2: str, placed: Iterable = ()) -> tuple:
    """What changed about who stands behind these vendors between two world dates.

    Returns one entry per vendor that changed: (vendor, parents before, parents after,
    jurisdictions before, jurisdictions after). A vendor the Atlas knew nothing about on
    the earlier date shows empty lists, which means not recorded, not none.
    """
    a = build(vendor_names, atlas, t1, placed)
    b = build(vendor_names, atlas, t2, placed)
    before = {v.name: v for v in a.vendors}
    after = {v.name: v for v in b.vendors}
    out = []
    for name in sorted(set(before) | set(after)):
        pa = before[name].parents if name in before else ()
        pb = after[name].parents if name in after else ()
        ja = tuple(sorted({r.jur for r in a.reach if r.vendor == name}))
        jb = tuple(sorted({r.jur for r in b.reach if r.vendor == name}))
        if pa != pb or ja != jb:
            out.append((name, pa, pb, ja, jb))
    return tuple(out)


def _end(text: str) -> str:
    return text if text.endswith(".") else text + "."


def unknown_text(unknown: tuple, limit: int = 8) -> str:
    if len(unknown) <= limit:
        return _list(list(unknown))
    return f"{', '.join(unknown[:limit])} and {len(unknown) - limit} more"


def describe(exp: Exposure) -> list:
    """Plain sentences for the terminal and the page."""
    lines = []
    by_name = {v.name: v for v in exp.vendors}
    for v_name, here, elsewhere in exp.own:
        where = _list([jur_label(j) for j in here])
        owners = sorted({f"{org_label(o)} ({jur_label(j)}{', ' + st if st else ''})" for o, j, st, _ in elsewhere})
        lines.append(f"This repository places {v_name} in {where}. The operators in its ownership chain are domiciled elsewhere: {_list(owners)}.")
    for v_name, host, here, elsewhere, _ in exp.crossings:
        where = _list([jur_label(j) for j in here])
        owners = sorted({f"{org_label(o)} ({jur_label(j)}{', ' + st if st else ''})" for o, j, st, _ in elsewhere})
        lines.append(f"{v_name} lists {where} among its data locations. Its host, {org_label(host)}, has an ownership chain domiciled elsewhere: {_list(owners)}.")
    for v in exp.vendors:
        if v.processors:
            first = [org_label(o) for o, _, _ in v.processors[:4]]
            shown = (", ".join(first) + f" and {len(v.processors) - 4} more") if len(v.processors) > 4 else _list(first)
            lines.append(_end(f"{v.name} documents {len(v.processors)} processors that handle its data, including {shown}"))
    for cat, vs, common in exp.convergence:
        noun = {"model_api": "model providers", "vector_db": "vector databases", "telemetry": "observability tools",
                "storage": "storage services", "external": "outside services"}.get(cat, "providers")
        lines.append(f"Different {noun} ({_list(list(vs))}) {'both' if len(vs) == 2 else 'all'} document {_list([org_label(p) for p in common])} among their infrastructure. "
                     f"If you choose between them for resilience, note that they share it.")
    for g in exp.groups:
        names = sorted({m[0] for m in g.members})
        rels = {m[0]: m[1] for m in g.members}
        parts = []
        for n in names:
            r = rels[n]
            if r == "is":
                parts.append(n)
            elif r == "owns":
                share = next((sh for o, sh, _ in by_name[n].stakes if o == g.parent), None)
                parts.append(f"{n} (owned by it" + (f", {round(share * 100)}% stake" if share else "") + ")")
            else:
                many = len(by_name[n].hosts) > 1
                if any(h.chosen for h in by_name[n].hosts if g.parent in h.parents):
                    parts.append(f"{n} (a cloud its customers can choose)")
                    continue
                parts.append(f"{n} (hosted there, one of {len(by_name[n].hosts)} hosts)" if many else f"{n} (hosted there)")
        lines.append(f"{len(names)} providers lead back to {org_label(g.parent)}: " + ", ".join(parts) + ".")
    for j in exp.outside:
        who = sorted({r.vendor for r in exp.reach if r.jur == j})
        lines.append(f"{_list(who)} {'is' if len(who) == 1 else 'are'} tied to {jur_label(j)}, where this repository states no location.")
    lines.sort(key=lambda l: not l.startswith("Different "))  # the shared dependency leads; stable for the rest
    return lines


def _list(items) -> str:
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def gaps_text(unknown: tuple, undocumented: tuple) -> str:
    """One or two plain sentences about providers the repository uses that the snapshot cannot say anything about."""
    out = []
    if undocumented:
        out.append(f"In the Atlas, with no ownership, hosting or processing relationship documented to its evidence standard yet: {unknown_text(undocumented)}.")
    if unknown:
        out.append(f"Seen in the repository, not linked to an Atlas record: {unknown_text(unknown)}.")
    return " ".join(out)


def go_deeper(exp: Exposure, path: str = "PATH") -> tuple:
    """Up to three commands worth running next, chosen from what this repository turned up. Each is a sentence the buyer can run as written."""
    out = []
    q = lambda t: '"' + t.replace('"', "") + '"'  # noqa: E731
    if exp.groups:
        g = max(exp.groups, key=lambda g: (len(g.members), g.parent))
        out.append(f"{len(g.members)} providers here lead back to {org_label(g.parent).rstrip('.')}. See everything it touches: python3 -m living_atlas sphere {path} {q(org_label(g.parent))}")
    rich = [v for v in exp.vendors if v.hosts or v.processors]
    if rich:
        v = max(rich, key=lambda v: (len(v.hosts) + len(v.processors), v.name))
        parts = []
        if v.hosts:
            parts.append(f"{len(v.hosts)} documented host{'s' if len(v.hosts) != 1 else ''}")
        if v.processors:
            parts.append(f"{len(v.processors)} documented processor{'s' if len(v.processors) != 1 else ''}")
        out.append(f"{v.name} has {' and '.join(parts)}. Read its full record: python3 -m living_atlas dossier {q(v.name)}")
    out.append(f"Put the numbers behind the score: python3 -m living_atlas fingerprint {path}")
    return tuple(out[:3])
