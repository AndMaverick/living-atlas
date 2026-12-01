"""The Sovereignty Fingerprint.

Five dimensions, each from 0 to 100, each with the arithmetic that produced it printed beside it.
A dimension that cannot be scored from what is known says so and shows no number.
Nothing is learned or tuned: the formulas below are the whole method, version 0.2.

Geographic visibility        providers whose location the repository states, as a share of all providers.
Ownership transparency       among providers whose ownership has been researched, the share whose ownership chain
                             resolves to ultimate parents with a documented domicile. Providers nobody has
                             researched yet are left out, never counted against the repository.
Infrastructure independence  100 x (1 - the largest share of providers, among those with known infrastructure,
                             that rest on one ultimate parent). Needs at least two such providers.
Jurisdictional diversity     100 x (1 - sum of squared shares), the Simpson index, of the jurisdictions that
                             control the providers. 0 means every provider sits under one jurisdiction.
Data flow visibility         like geographic visibility, but each provider is weighted by how consequential its
                             data is, so an unplaced model API costs more than an unplaced analytics script.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from . import dossier as dz
from .exposure import VENDOR_ORG, org_label, placed_by_vendor, vendors_in
from .findings import CLASS_BASE, MODEL_VENDORS, VECTOR_VENDORS, Report, _consequence, signals
from .store import Atlas, ultimate_parents

VERSION = "0.2"


@dataclass(frozen=True)
class Dimension:
    key: str
    label: str
    score: Optional[int]      # None when it cannot be scored
    why: str                  # the arithmetic, in words


@dataclass(frozen=True)
class Fingerprint:
    as_of: str
    version: str
    dimensions: tuple
    providers: int
    ultimate_parents: int
    jurisdictions: int
    names: tuple
    coverage: tuple = ()      # Research coverage, kept apart from the five scores: (label, number, of)


def _pct(n: float, d: float) -> int:
    return int(round(100 * n / d))


def category_of(name: str, evidence) -> str:
    for e in evidence:
        if e.kind == "endpoint" and e.get("vendor") == name and e.get("category"):
            return e.get("category")
    if name in MODEL_VENDORS:
        return "model_api"
    if name in VECTOR_VENDORS:
        return "vector_db"
    return "storage" if name == "AWS" else "external"


def compute(report: Report, evidence: tuple, atlas: Atlas, as_of: str) -> Fingerprint:
    names = tuple(vendors_in(evidence))
    n = len(names)
    placed = placed_by_vendor(report)
    # domicile and ownership as the Atlas holds them on that date
    resolved, parents_of, juris_of, infra_of = {}, {}, {}, {}
    homes = {c.subject: c.object.split(":", 1)[1] for c in atlas.true_at(as_of, predicate="domiciled_in")}
    for name in names:
        org = VENDOR_ORG.get(name)
        if not org:
            continue
        node = atlas.chain(org, as_of)
        tops = ultimate_parents(node)
        if not (node.owners or node.domiciles or atlas.true_at(as_of, predicate="runs_on", subject=org)):
            continue
        if tops and all(t in homes for t in tops):
            resolved[name] = True
            parents_of[name] = tuple(tops)
            juris_of[name] = tuple(sorted({homes[t] for t in tops}))
        hosts = atlas.true_at(as_of, predicate="runs_on", subject=org)
        infra = set()
        for h in hosts:
            infra.update(ultimate_parents(atlas.chain(h.object, as_of)))
        if name == "AWS" or atlas.true_at(as_of, predicate="runs_on", obj=org):
            infra.update(tops)  # the provider is itself infrastructure
        if infra:
            infra_of[name] = tuple(sorted(infra))

    dims = []
    # 1 geographic visibility
    if n:
        located = sum(1 for v in names if placed.get(v))
        dims.append(Dimension("geographic", "Geographic visibility", _pct(located, n), f"{located} of {n} providers state where they run"))
    else:
        dims.append(Dimension("geographic", "Geographic visibility", None, "no outside providers were found"))
    # 2 ownership transparency, over providers whose ownership has been researched
    notes = dz.load()
    studied = [v for v in names if VENDOR_ORG.get(v) and dz.states(atlas, VENDOR_ORG[v], as_of, notes.get(VENDOR_ORG[v]))["ownership"][0] in ("documented", "not_disclosed")]
    if studied and len(studied) == len(names):
        k = sum(1 for v in studied if dz.states(atlas, VENDOR_ORG[v], as_of, notes.get(VENDOR_ORG[v]))["ownership"][0] == "documented")
        dims.append(Dimension("ownership", "Ownership transparency", _pct(k, len(studied)),
                              f"of {len(studied)} provider{'s' if len(studied) != 1 else ''} with researched ownership, {k} {'has' if k == 1 else 'have'} owners named by a source"))
    elif studied:
        dims.append(Dimension("ownership", "Ownership transparency", None,
                              f"not scorable: ownership has been researched for {len(studied)} of {len(names)} providers read"))
    else:
        dims.append(Dimension("ownership", "Ownership transparency", None, "no provider here has had its ownership researched yet"))
    # 3 infrastructure independence
    if len(infra_of) >= 2:
        count: dict = {}
        for ps in infra_of.values():
            for p in ps:
                count[p] = count.get(p, 0) + 1
        top, top_n = sorted(count.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        dims.append(Dimension("infrastructure", "Infrastructure independence", _pct(len(infra_of) - top_n, len(infra_of)),
                              f"{top_n} of {len(infra_of)} providers with known infrastructure rest on {org_label(top)}"))
    else:
        dims.append(Dimension("infrastructure", "Infrastructure independence", None,
                              f"needs two providers with known infrastructure, the Atlas has {len(infra_of)}"))
    # 4 jurisdictional diversity
    if len(juris_of) >= 2:
        share: dict = {}
        for v, js in juris_of.items():
            for j in js:
                share[j] = share.get(j, 0.0) + 1.0 / len(js)
        total = sum(share.values())
        simpson = 1.0 - sum((c / total) ** 2 for c in share.values())
        dims.append(Dimension("jurisdictions", "Jurisdictional diversity", int(round(100 * simpson)),
                              f"the {len(juris_of)} provider{'s' if len(juris_of) != 1 else ''} the Atlas resolves {'sits' if len(juris_of) == 1 else 'sit'} under {len(share)} jurisdiction{'s' if len(share) != 1 else ''}"))
    else:
        dims.append(Dimension("jurisdictions", "Jurisdictional diversity", None,
                              f"needs two providers whose owners and domicile the Atlas resolves, it resolves {len(juris_of)}"))
    # 5 data flow visibility
    if n:
        total_w = seen_w = 0.0
        for v in names:
            ev = tuple(e for e in evidence if e.kind in ("endpoint", "client") and e.get("vendor") == v)
            cat = category_of(v, evidence)
            w = _consequence(signals(ev), CLASS_BASE.get(cat, 0.5))
            total_w += w
            if placed.get(v):
                seen_w += w
        dims.append(Dimension("flows", "Data flow visibility", _pct(seen_w, total_w) if total_w else None,
                              f"placed providers carry {seen_w:.2f} of {total_w:.2f} total consequence"))
    else:
        dims.append(Dimension("flows", "Data flow visibility", None, "no outside providers were found"))
    cells = got = full = 0
    for v in names:
        org = VENDOR_ORG.get(v)
        if not org:
            cells += 5
            continue
        st = dz.states(atlas, org, as_of, notes.get(org))
        cells += 5
        got += sum(1 for x in st.values() if x[0] == "documented")
        full += all(dz.researched(x[0]) for x in st.values())
    coverage = (("providers with a dossier", full, n), ("relationships documented", got, cells)) if n else ()
    all_parents = sorted({p for ps in parents_of.values() for p in ps})
    all_juris = sorted({j for js in juris_of.values() for j in js})
    return Fingerprint(as_of, VERSION, tuple(dims), n, len(all_parents), len(all_juris), names, coverage)
