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


def analyse(as_of: str) -> dict:
    atlas = load_atlas()
    snap = atlas.snapshot()
    targets = json.load(open(TARGETS, encoding="utf-8"))["targets"]
    providers = [t for t in targets if not t.get("product_of_org")]
    claims = atlas.true_at(as_of)

    infra, chosen, proc, jurs_stated = defaultdict(set), defaultdict(set), defaultdict(set), defaultdict(set)
    for c in claims:
        if c.predicate == "runs_on":
            for p in _parents(atlas, c.object, as_of):
                (chosen if c.attr("selectable", "") == "customer" else infra)[c.subject].add(p)
            jurs_stated[c.subject].update(x for x in (c.attr("jurs", "") or "").split(",") if x)
        elif c.predicate == "subprocessor_of":
            proc[c.object].update(_parents(atlas, c.subject, as_of))
            jurs_stated[c.object].update(x for x in (c.attr("jurs", "") or "").split(",") if x)
        elif c.predicate == "operates":
            jurs_stated[c.subject].add("CN" if c.object == "region:cn" else c.object.split(":", 1)[1].upper())

    rows = {}
    for t in providers:
        o = t["org"]
        owners = _parents(atlas, o, as_of) - {o}
        node = atlas.chain(o, as_of)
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
    outside = {jur_label(j): sorted(v) for j, v in sorted(touch.items(), key=lambda kv: (-len(kv[1]), kv[0])) if j != "US"}
    with_data = [r for r in rows.values() if r["jurisdictions"]]

    return {"snapshot": snap.id, "as_of": as_of, "providers": len(providers),
            "with_any_infrastructure": sum(1 for r in rows.values() if r["infrastructure"]),
            "with_any_ownership_chain": sum(1 for r in rows.values() if r["owners"]),
            "with_any_jurisdiction": len(with_data),
            "diversification": diversification, "concentration": concentration,
            "jurisdictions": {"touching_us": len(touch.get("US", ())), "outside_us": outside}, "rows": list(rows.values())}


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
    a = ap.parse_args(argv)
    res = analyse(a.as_of)
    if a.write:
        os.makedirs(OUT, exist_ok=True)
        json.dump(res, open(os.path.join(OUT, f"first-50-{res['snapshot']}.json"), "w"), indent=1, sort_keys=True)
        open(os.path.join(OUT, f"first-50-{res['snapshot']}.txt"), "w").write(text(res) + "\n")
    print(json.dumps(res, indent=1, sort_keys=True) if a.json else text(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
