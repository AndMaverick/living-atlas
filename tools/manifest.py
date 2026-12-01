"""The source acquisition manifest: every source that still needs a primary document, as a finite list.

    python3 tools/manifest.py [--write]

For each saved extract: the URL, the claims that rest on it, the exact passages to verify against the primary
document, the headline statistics that depend on it, a commercial importance, and alternative official sources.
Sources the research needed but could not read are listed separately. Importance is counted, not judged:
headline means the model provider finding (The Illusion of Diversification) depends on it, supporting means other statistics or claims do, background means no claim does yet.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import build_atlas as ba  # noqa: E402
import dispatch_analysis as da  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), "docs")
EDGAR = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&type=10-K&company="

# Where a better copy of the same document is published. Entry points are marked as such, not as verified pages.
ALTERNATES = {
    "anthropic_conductatlas": ["https://www.anthropic.com/subprocessors", "https://trust.anthropic.com/subprocessors"],
    "pinecone_dpa": ["https://www.pinecone.io/subprocessors/", "https://trust.pinecone.io/"],
    "pinecone_blocksandfiles": ["https://www.pinecone.io/subprocessors/"],
    "amazon_10k": [EDGAR + "Amazon.com"], "microsoft_10k": [EDGAR + "Microsoft"], "oracle_10k": [EDGAR + "Oracle"],
    "salesforce_10k": [EDGAR + "Salesforce"], "block_10k": [EDGAR + "Block"], "snowflake_10k": [EDGAR + "Snowflake"],
    "mongodb_10k": [EDGAR + "MongoDB"], "datadog_10k": [EDGAR + "Datadog"], "okta_10k": [EDGAR + "Okta"],
    "alphabet_10k": [EDGAR + "Alphabet"],
}

# Sources the research needed and could not read. Each names the cells it would fill.
UNREAD = [
    ("Anthropic sub-processor list", "https://trust.anthropic.com/subprocessors", "headline", "replaces the third party summary behind 3 hosting claims in the model provider finding"),
    ("Pinecone sub-processor list", "https://trust.pinecone.io/", "supporting", "processing and infrastructure for a vector database"),
    ("Mistral sub-processor list", "https://trust.mistral.ai/subprocessors", "headline", "would add a sixth model provider to the infrastructure finding"),
    ("Groq sub-processor list", "https://trust.groq.com/subprocessors", "headline", "would add a seventh model provider"),
    ("Meta Llama hosting terms", "", "headline", "Meta's own model service hosting is not documented"),
    ("Moonshot / Kimi operator relationship", "https://platform.kimi.ai/docs/agreement/userprivacy", "supporting", "how Novascent Private Limited relates to Moonshot AI"),
    ("Qdrant sub-processor list", "https://qdrant.to/trust-center", "supporting", "vector database infrastructure"),
    ("Vercel sub-processor list", "https://security.vercel.com", "supporting", "hosting for several providers rests on Vercel"),
    ("Clerk sub-processor list", "https://trust.clerk.com/", "background", "identity provider processing"),
    ("Cohere full sub-processor list", "https://trustcenter.cohere.com/subprocessors", "supporting", "the page read shows nine entries and links to a longer list"),
    ("Proxy statements for public providers", EDGAR + "", "supporting", "ownership and governance cells for every public company are still gaps"),
]


def build() -> dict:
    prov = json.load(open(os.path.join(ba.SRC, "PROVENANCE.json"), encoding="utf-8"))
    by_sha = {m["sha256"]: n[:-4] for n, m in prov.items()}
    res = da.analyse("2026-12-01")
    stats = da.statistics(res)
    atlas = da.load_atlas()
    claim_extract = {}
    for c in atlas.all_claims():
        for s in c.sources:
            claim_extract.setdefault(c.id, set()).add(by_sha.get(s.sha256, ""))
    stat_for = defaultdict(set)
    for st in stats:
        for cid in st["claims"]:
            for name in claim_extract.get(cid, ()):
                stat_for[name].add(st["id"])
    claims_for = defaultdict(list)
    for c in ba.CLAIMS:
        for name, quotes in c["support"]:
            claims_for[name].append({"claim": f"{c['s']} {c['p']} {c['o']}", "passages": list(quotes)})
    rows = []
    for fname, m in sorted(prov.items()):
        name = fname[:-4]
        n_claims = len(claims_for[name])
        importance = "headline" if any(x.startswith("model-") for x in stat_for[name]) else ("supporting" if n_claims else "background")
        rows.append({"extract": name, "url": m["url"], "tier": m.get("tier", ""), "origin": m.get("origin", ""), "retrieved_at": m["retrieved_at"],
                     "now": "summary returned by the fetch tool" , "importance": importance, "statistics": sorted(stat_for[name]),
                     "claims": claims_for[name], "alternatives": ALTERNATES.get(name, []),
                     "needs": "archived primary document" + (", and a first-hand source in place of the third party summary" if m.get("tier") == "independent_reporting" else
                                                         ", from the filing itself rather than a mirror" if m.get("tier") == "regulatory_filing_mirror" else "")})
    order = {"headline": 0, "supporting": 1, "background": 2}
    rows.sort(key=lambda r: (order[r["importance"]], -len(r["statistics"]), -len(r["claims"]), r["extract"]))
    return {"snapshot": res["snapshot"], "sources": rows, "unread": [dict(zip(("source", "url", "importance", "would_change"), u)) for u in UNREAD]}


def text(man: dict) -> str:
    L = [f"Source acquisition manifest, snapshot {man['snapshot']}", ""]
    rows = man["sources"]
    for tier in ("headline", "supporting", "background"):
        group = [r for r in rows if r["importance"] == tier]
        L += [f"{tier.upper()}: {len(group)} sources", ""]
        for r in group:
            L.append(f"{r['extract']}  ({r['tier'] or 'ungraded'}, retrieved {r['retrieved_at'][:10]})")
            L.append(f"  url: {r['url']}")
            if r["statistics"]:
                L.append(f"  statistics that depend on it: {', '.join(r['statistics'])}")
            L.append(f"  needs: {r['needs']}")
            for a in r["alternatives"]:
                L.append(f"  alternative: {a}")
            for c in r["claims"][:6]:
                L.append(f"  claim: {c['claim']}")
                for q in c["passages"]:
                    L.append(f"    verify: {q}")
            if len(r["claims"]) > 6:
                L.append(f"  and {len(r['claims']) - 6} more claims")
            L.append("")
    L += ["NOT YET READ AT ALL", ""]
    for u in man["unread"]:
        L.append(f"{u['source']} ({u['importance']}): {u['url'] or 'no URL found'}")
        L.append(f"  would change: {u['would_change']}")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    man = build()
    out = text(man)
    if a.write:
        json.dump(man, open(os.path.join(OUT, "source-manifest.json"), "w"), indent=1, sort_keys=True)
        open(os.path.join(OUT, "source-manifest.txt"), "w").write(out)
    counts = {t: sum(1 for r in man["sources"] if r["importance"] == t) for t in ("headline", "supporting", "background")}
    print(out if not a.write else f"{len(man['sources'])} sources {counts}, {len(man['unread'])} not yet read; written to docs/source-manifest.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
