"""The three questions the first Dispatch asks of the Atlas, computed from claims only.

    python3 tools/dispatch_analysis.py [--as-of YYYY-MM-DD] [--json] [--write]

False diversification: within one role, which providers rest on the same ultimate parents.
Hidden concentration:  which ultimate parents sit behind the most of the 50 providers, by relationship.
Geopolitical exposure: which jurisdictions the documented chains and data locations touch.

Everything here is a count over documented claims. A provider with no documented infrastructure is shown as
not documented. It is never counted as independent. Rerunning on the same snapshot gives the same text.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import private_atlas  # noqa: E402
private_atlas.install()
from living_atlas.exposure import NAMES, jur_label, load_atlas  # noqa: E402
from living_atlas.store import jurisdictions, ultimate_parents  # noqa: E402

TARGETS = os.path.join(ROOT, "living_atlas", "data", "atlas", "targets.json")
OUT = os.path.join(ROOT, "docs", "findings")


def label(org: str) -> str:
    return NAMES.get(org, org.split(":", 1)[1])


def _code(j: str) -> str:
    return j.split(":", 1)[1] if ":" in j else j


def _parents(atlas, org, as_of):
    return set(ultimate_parents(atlas.chain(org, as_of)))


def _chain_claims(node) -> set:
    """Claim ids of every ownership link in a chain."""
    out = set()

    def walk(n):
        for link in n.owners:
            out.add(link.claim_id)
            walk(link.owner)

    walk(node)
    return out


def _homes_in(homes, node, code) -> set:
    out = set()

    def walk(n):
        out.update(c.id for c in homes.get(n.org, ()) if _code(c.object) == code)
        for link in n.owners:
            walk(link.owner)

    walk(node)
    return out


def analyse(as_of: str) -> dict:
    atlas = load_atlas()
    snap = atlas.snapshot()
    targets = json.load(open(TARGETS, encoding="utf-8"))["targets"]
    providers = [t for t in targets if not t.get("product_of_org")]
    claims = atlas.true_at(as_of)

    infra, chosen, proc, jurs_stated = defaultdict(set), defaultdict(set), defaultdict(set), defaultdict(set)
    ev: dict = defaultdict(set)     # (provider org, relationship, parent) -> claim ids behind that tie
    jev: dict = defaultdict(set)    # (provider org, jurisdiction code) -> claim ids
    homes = defaultdict(list)
    for c in claims:
        if c.predicate == "domiciled_in":
            homes[c.subject].append(c)
    for c in claims:
        if c.predicate == "runs_on":
            node = atlas.chain(c.object, as_of)
            for p in ultimate_parents(node):
                (chosen if c.attr("selectable", "") == "customer" else infra)[c.subject].add(p)
                ev[(c.subject, "chosen" if c.attr("selectable", "") == "customer" else "infrastructure", p)] |= {c.id} | _chain_claims(node)
            for x in (c.attr("jurs", "") or "").split(","):
                if x:
                    jurs_stated[c.subject].add(x)
                    jev[(c.subject, x)].add(c.id)
        elif c.predicate == "subprocessor_of":
            node = atlas.chain(c.subject, as_of)
            for p in ultimate_parents(node):
                proc[c.object].add(p)
                ev[(c.object, "processing", p)] |= {c.id} | _chain_claims(node)
            for x in (c.attr("jurs", "") or "").split(","):
                if x:
                    jurs_stated[c.object].add(x)
                    jev[(c.object, x)].add(c.id)
        elif c.predicate == "operates":
            code = "CN" if c.object == "region:cn" else c.object.split(":", 1)[1].upper()
            jurs_stated[c.subject].add(code)
            jev[(c.subject, code)].add(c.id)

    rows = {}
    for t in providers:
        o = t["org"]
        owners = _parents(atlas, o, as_of) - {o}
        node = atlas.chain(o, as_of)
        for p in owners:
            ev[(o, "ownership", p)] |= _chain_claims(node)
        rows[o] = {
            "name": t["name"], "category": t["category"], "org": o,
            "infrastructure": sorted(infra[o]), "customer_chosen": sorted(chosen[o] - infra[o]),
            "owners": sorted(owners), "processors": sorted(proc[o] - {o}),
            "domiciles": sorted({_code(j) for j in jurisdictions(node)}), "data_locations": sorted(jurs_stated[o]),
        }

    # 1. false diversification, by category
    cats: dict = defaultdict(list)
    for r in rows.values():
        cats[r["category"]].append(r)
    rows_by_name = {r["name"]: r for r in rows.values()}
    diversification = {}
    for cat, members in sorted(cats.items()):
        documented = [m for m in members if m["infrastructure"]]
        shared = defaultdict(list)
        for m in documented:
            for p in m["infrastructure"]:
                shared[p].append(m["name"])
        pairs = [(a["name"], b["name"]) for i, a in enumerate(documented) for b in documented[i + 1:]]
        overlapping = [(x, y) for x, y in pairs if set(rows_by_name[x]["infrastructure"]) & set(rows_by_name[y]["infrastructure"])]
        diversification[cat] = {
            "pairs": len(pairs), "pairs_sharing_a_parent": len(overlapping),
            "providers": len(members), "documented": len(documented),
            "shared": {label(p): sorted(v) for p, v in sorted(shared.items(), key=lambda kv: (-len(kv[1]), kv[0])) if len(v) >= 2},
            "undocumented": sorted(m["name"] for m in members if not m["infrastructure"]),
        }

    # 2. hidden concentration across the portfolio
    reach: dict = defaultdict(lambda: {"infrastructure": set(), "ownership": set(), "processing": set(), "chosen": set()})
    for r in rows.values():
        for p in r["infrastructure"]:
            reach[p]["infrastructure"].add(r["name"])
        for p in r["customer_chosen"]:
            reach[p]["chosen"].add(r["name"])
        for p in r["owners"]:
            reach[p]["ownership"].add(r["name"])
        for p in r["processors"]:
            reach[p]["processing"].add(r["name"])
    concentration = []
    for p, d in reach.items():
        total = d["infrastructure"] | d["ownership"] | d["processing"]
        concentration.append({"parent": label(p), "org": p, "providers": len(total), "customer_chosen": len(d["chosen"] - total),
                              "infrastructure": len(d["infrastructure"]), "ownership": len(d["ownership"]), "processing": len(d["processing"]),
                              "names": sorted(total)})
    concentration.sort(key=lambda x: (-x["providers"], x["parent"]))

    # 3. jurisdictions touched
    touch: dict = defaultdict(set)
    for r in rows.values():
        tied = set(r["infrastructure"]) | set(r["owners"]) | set(r["processors"])
        js = set(r["domiciles"]) | set(r["data_locations"])
        for p in tied:
            js |= {_code(j) for j in jurisdictions(atlas.chain(p, as_of))}
        r["jurisdictions"] = sorted(js)
        for j in js:
            touch[j].add(r["name"])
        # claims that put each jurisdiction on this provider: the stated location, the domicile claims along
        # the chains involved, and the tie claims that connect the provider to those chains
        o = r["org"]
        for j in js:
            ids = set(jev.get((o, j), ()))
            ids |= _homes_in(homes, atlas.chain(o, as_of), j)
            for org_ in sorted(tied):
                node_ = atlas.chain(org_, as_of)
                if j in {_code(x) for x in jurisdictions(node_)}:
                    ids |= _homes_in(homes, node_, j) | _chain_claims(node_)
                    for rel in ("infrastructure", "processing", "ownership", "chosen"):
                        ids |= ev.get((o, rel, org_), set())
            jev[(o, j)] = ids
    outside = {jur_label(j): sorted(v) for j, v in sorted(touch.items(), key=lambda kv: (-len(kv[1]), kv[0])) if j != "US"}
    with_data = [r for r in rows.values() if r["jurisdictions"]]

    return {"snapshot": snap.id, "as_of": as_of, "providers": len(providers),
            "with_any_infrastructure": sum(1 for r in rows.values() if r["infrastructure"]),
            "with_any_ownership_chain": sum(1 for r in rows.values() if r["owners"]),
            "with_any_jurisdiction": len(with_data),
            "_ev": ev, "_jev": jev,
            "diversification": diversification, "concentration": concentration,
            "jurisdictions": {"touching_us": len(touch.get("US", ())), "outside_us": outside}, "rows": list(rows.values())}


def _clean(res: dict) -> dict:
    return {k: v for k, v in res.items() if not k.startswith("_")}


def populations(res: dict) -> dict:
    rows = res["rows"]
    names = lambda f: sorted(r["name"] for r in rows if f(r))  # noqa: E731
    return {
        "listed": {"size": 50, "meaning": "the 50 target providers in targets.json"},
        "companies": {"size": len(rows), "meaning": "listed providers that are companies in their own right; products of a larger company (Google AI, Google Cloud, Firebase, Microsoft Azure, Microsoft Entra, Alibaba Qwen, Alibaba Cloud, SendGrid, Slack, Oracle Cloud) are excluded because a parent's ties say nothing about the product's own",
                      "members": names(lambda r: True)},
        "documented_infrastructure": {"size": sum(1 for r in rows if r["infrastructure"]), "meaning": "companies with at least one documented host (customer-chosen hosts excluded)",
                                      "members": names(lambda r: r["infrastructure"])},
        "model_documented": {"size": sum(1 for r in rows if r["category"] == "model" and r["infrastructure"]),
                             "meaning": "model providers with documented infrastructure, out of %d model providers listed" % sum(1 for r in rows if r["category"] == "model"),
                             "members": names(lambda r: r["category"] == "model" and r["infrastructure"])},
        "any_jurisdiction": {"size": sum(1 for r in rows if r["jurisdictions"]), "meaning": "companies with at least one documented jurisdiction",
                             "members": names(lambda r: r["jurisdictions"])},
    }


def statistics(res: dict) -> list:
    rows, ev, jev = res["rows"], res["_ev"], res["_jev"]
    pop = populations(res)
    out = []
    model = [r for r in rows if r["category"] == "model" and r["infrastructure"]]
    pairs = [(a, b) for i, a in enumerate(model) for b in model[i + 1:]]
    shared = [(a, b) for a, b in pairs if set(a["infrastructure"]) & set(b["infrastructure"])]
    ids = set()
    for a, b in shared:
        for p in set(a["infrastructure"]) & set(b["infrastructure"]):
            ids |= ev[(a["org"], "infrastructure", p)] | ev[(b["org"], "infrastructure", p)]
    out.append({"id": "model-pairs-sharing-a-parent", "population": "model_documented",
                "statement": f"{len(shared)} of {len(pairs)} pairs of model providers with documented infrastructure share at least one ultimate parent among their documented hosts",
                "numerator": len(shared), "denominator": len(pairs), "unit": "pairs",
                "method": "Each provider's documented hosts are resolved to ultimate parents through ownership claims. A pair counts if the two sets intersect. Hosts the customer chooses are excluded. Providers with no documented infrastructure are not in the population.",
                "pairs": [[a["name"], b["name"], sorted(set(a["infrastructure"]) & set(b["infrastructure"]))] for a, b in pairs], "claims": sorted(ids)})
    for parent in ("org:amazon.com-inc", "org:alphabet-inc", "org:microsoft-corp"):
        tied = [r for r in model if parent in r["infrastructure"]]
        ids = set().union(*[ev[(r["org"], "infrastructure", parent)] for r in tied]) if tied else set()
        out.append({"id": f"model-providers-on-{parent.split(':')[1]}", "population": "model_documented",
                    "statement": f"{len(tied)} of {len(model)} model providers with documented infrastructure document {label(parent)} among their hosts",
                    "numerator": len(tied), "denominator": len(model), "unit": "providers", "providers": sorted(r["name"] for r in tied),
                    "method": "A provider counts if any documented host resolves to this ultimate parent.", "claims": sorted(ids)})
    for parent in ("org:amazon.com-inc", "org:alphabet-inc", "org:microsoft-corp"):
        tied, ids = [], set()
        for r in rows:
            got = [rel for rel in ("infrastructure", "ownership", "processing") if (r["org"], rel, parent) in ev]
            if got:
                tied.append(r["name"])
                for rel in got:
                    ids |= ev[(r["org"], rel, parent)]
        out.append({"id": f"reach-of-{parent.split(':')[1]}", "population": "companies",
                    "statement": f"{label(parent)} appears in the documented infrastructure, ownership or processing of {len(tied)} of {len(rows)} companies",
                    "numerator": len(tied), "denominator": len(rows), "unit": "providers", "providers": sorted(tied),
                    "method": "A company counts once if the ultimate parent is behind any of its documented hosts, owners or processors. Hosts the customer chooses are not counted. Companies with nothing documented stay in the denominator.",
                    "claims": sorted(ids)})
    us = [r for r in rows if "US" in r["jurisdictions"]]
    ids = set().union(*[res["_jev"][(r["org"], "US")] for r in us]) if us else set()
    anyj = pop["any_jurisdiction"]["size"]
    out.append({"id": "united-states-ties", "population": "companies",
                "statement": f"{len(us)} of {len(rows)} companies have a documented tie to the United States (domicile of the company or a documented owner, host or processor, or a stated data location); {len(us)} of {anyj} companies with any documented jurisdiction",
                "numerator": len(us), "denominator": len(rows), "alternate_denominator": anyj, "unit": "providers", "providers": sorted(r["name"] for r in us),
                "method": "A company counts if the United States appears in any documented jurisdiction for it. The first denominator includes companies with no documented jurisdiction. The alternate excludes them.", "claims": sorted(ids)})
    d = pop["documented_infrastructure"]
    ids = set().union(*[ev[k] for k in ev if k[1] == "infrastructure"])
    out.append({"id": "infrastructure-coverage", "population": "companies",
                "statement": f"{d['size']} of {len(rows)} companies have documented infrastructure",
                "numerator": d["size"], "denominator": len(rows), "unit": "providers", "providers": d["members"],
                "method": "Coverage of the research, not a property of the providers. A company without documented infrastructure is not independent. It is not yet documented.", "claims": sorted(ids)})
    return out


def _claim_detail(atlas, cid: str) -> dict:
    c = next(x for x in atlas.all_claims() if x.id == cid)
    return {"id": c.id, "subject": c.subject, "predicate": c.predicate, "object": c.object, "valid_from": c.valid_from, "valid_to": c.valid_to,
            "recorded_at": c.recorded_at, "status": c.status, "attrs": dict(c.attrs),
            "sources": [{"url": x.url, "retrieved_at": x.retrieved_at, "sha256": x.sha256, "hash_of": x.hash_of, "tier": x.tier, "origin": x.origin, "published": x.published} for x in c.sources]}


def write_evidence(res: dict, directory: str) -> list:
    atlas = load_atlas()
    pop = populations(res)
    os.makedirs(directory, exist_ok=True)
    written = []
    for st in statistics(res):
        pkg = {k: v for k, v in st.items() if k != "claims"}
        pkg["population_detail"] = pop[st["population"]]
        pkg["snapshot"] = res["snapshot"]
        pkg["as_of"] = res["as_of"]
        pkg["reproduce"] = f"python3 tools/dispatch_analysis.py --as-of {res['as_of']} --evidence"
        pkg["claims"] = [_claim_detail(atlas, i) for i in st["claims"]]
        pkg["source_grade"] = {}
        for c in pkg["claims"]:
            pkg["source_grade"][c["status"]] = pkg["source_grade"].get(c["status"], 0) + 1
        pkg["source_documents"] = "extracts: summaries returned by the fetch tool, hashed as saved. No claim is yet anchored to an archived primary document."
        base = os.path.join(directory, st["id"])
        json.dump(pkg, open(base + ".json", "w"), indent=1, sort_keys=True)
        md = [f"{st['statement']}.", "", f"Snapshot {res['snapshot']}, as of {res['as_of']}.", f"Population: {pop[st['population']]['size']}. {pop[st['population']]['meaning']}.", "",
              f"Method: {st['method']}", "", f"Claims behind it ({len(pkg['claims'])}; status counts {pkg['source_grade']}):", ""]
        for c in pkg["claims"]:
            md.append(f"- {c['subject']} {c['predicate']} {c['object']} (from {c['valid_from']}, {c['status']}), claim {c['id'][:12]}")
            for x in c["sources"]:
                md.append(f"    {x['tier'] or 'ungraded'}: {x['url']} retrieved {x['retrieved_at']}, {x['hash_of']} sha256 {x['sha256'][:16]}")
        md += ["", pkg["source_documents"], f"Reproduce: {pkg['reproduce']}", f"AndMaverick Living Atlas, snapshot {res['snapshot']}."]
        open(base + ".md", "w").write("\n".join(md) + "\n")
        written.append(st["id"])
    return written


def _join(xs):
    xs = list(xs)
    return ", ".join(xs[:-1]) + " and " + xs[-1] if len(xs) > 1 else (xs[0] if xs else "none")


def text(res: dict) -> str:
    L = [f"First 50 providers, snapshot {res['snapshot']}, as of {res['as_of']}", ""]
    L.append(f"Of {res['providers']} providers that are companies in their own right: {res['with_any_infrastructure']} have documented infrastructure, "
             f"{res['with_any_ownership_chain']} have a documented owner above them, {res['with_any_jurisdiction']} have any documented jurisdiction.")
    L += ["", "1. False diversification: shared infrastructure parents within one role", ""]
    for cat, d in res["diversification"].items():
        L.append(f"{cat}: {d['documented']} of {d['providers']} providers document infrastructure; "
                 f"{d['pairs_sharing_a_parent']} of {d['pairs']} pairs of them share an ultimate parent.")
        for p, names in d["shared"].items():
            L.append(f"  {p}: {len(names)} of {d['documented']} documented ({_join(names)})")
        if not d["shared"]:
            L.append("  no parent shared by two or more documented providers")
        if d["undocumented"]:
            L.append(f"  not documented: {_join(d['undocumented'])}")
    L += ["", "2. Hidden concentration: ultimate parents behind the most providers", ""]
    for c in res["concentration"][:8]:
        extra = f", plus {c['customer_chosen']} where the customer chooses the cloud" if c["customer_chosen"] else ""
        L.append(f"{c['parent']}: {c['providers']} providers (infrastructure {c['infrastructure']}, ownership {c['ownership']}, processing {c['processing']}{extra})")
    L += ["", "3. Geopolitical exposure: jurisdictions touched by documented ownership, infrastructure, processing and data location", ""]
    L.append(f"United States: {res['jurisdictions']['touching_us']} of {res['providers']} providers.")
    for j, names in res["jurisdictions"]["outside_us"].items():
        L.append(f"{j}: {len(names)} ({_join(names[:8])}{' and ' + str(len(names) - 8) + ' more' if len(names) > 8 else ''})")
    L += ["", "A provider with nothing documented is not counted as independent or as outside any jurisdiction. It is not counted.",
          f"AndMaverick Living Atlas, snapshot {res['snapshot']}."]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", default=date.today().isoformat())
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--evidence", action="store_true", help="write one evidence package per headline statistic")
    a = ap.parse_args(argv)
    res = analyse(a.as_of)
    if a.evidence:
        done = write_evidence(res, os.path.join(OUT, "evidence", res["snapshot"]))
        print(f"{len(done)} evidence packages written to docs/findings/evidence/{res['snapshot']}")
        for st in statistics(res):
            print(f"  {st['statement']}")
        return 0
    res_full = res
    res = _clean(res_full)
    if a.write:
        os.makedirs(OUT, exist_ok=True)
        json.dump(res, open(os.path.join(OUT, f"first-50-{res['snapshot']}.json"), "w"), indent=1, sort_keys=True)
        open(os.path.join(OUT, f"first-50-{res['snapshot']}.txt"), "w").write(text(res) + "\n")
    print(json.dumps(res, indent=1, sort_keys=True) if a.json else text(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
