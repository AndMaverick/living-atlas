"""Repeatable review of the sources behind the Atlas.

    python3 tools/review.py due [--today YYYY-MM-DD]
    python3 tools/review.py check NAME NEWFILE

due    lists every saved extract older than the review interval for its tier, with the claims that rest on it.
check  compares a freshly fetched answer (NEWFILE) with the saved extract NAME and reports which claims
       depend on words that are no longer there. It never writes anything. If words have changed, save the
       new text with tools/save_extract.py --replace, update the claims, and rebuild; the old claims stay
       in the log, superseded, so the change is itself a historical finding.

The interval is set by how often that kind of source changes, not by how much it is trusted.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import build_atlas as ba  # noqa: E402

# Days between reviews. Sub-processor lists and terms change often; annual filings change once a year.
INTERVAL = {
    "regulatory_filing": 400,
    "regulatory_filing_mirror": 400,
    "corporate_registry": 400,
    "contractual_disclosure": 90,
    "official_documentation": 180,
    "company_statement": 180,
    "independent_reporting": 365,
    "": 180,
}


def _claims_by_extract() -> dict:
    out: dict = {}
    for c in ba.CLAIMS:
        for name, quotes in c["support"]:
            out.setdefault(name, []).append((c, quotes))
    return out


def _label(c: dict) -> str:
    return f"{c['s']} {c['p']} {c['o']}"


def due(today: date) -> list:
    prov = json.load(open(os.path.join(ba.SRC, "PROVENANCE.json"), encoding="utf-8"))
    users = _claims_by_extract()
    rows = []
    for fname, meta in sorted(prov.items()):
        name = fname[:-4]
        got = datetime.strptime(meta["retrieved_at"][:10], "%Y-%m-%d").date()
        age = (today - got).days
        limit = INTERVAL.get(meta.get("tier", ""), INTERVAL[""])
        if age >= limit:
            rows.append((name, meta.get("tier", ""), age, limit, meta["url"], [_label(c) for c, _ in users.get(name, [])]))
    return rows


def check(name: str, new_text: str) -> dict:
    """Which quoted words each claim relies on are missing from new_text."""
    users = _claims_by_extract()
    if name not in users:
        raise SystemExit(f"{name}: no claim rests on this extract")
    new = ba._norm(new_text)
    broken, intact = [], 0
    for c, quotes in users[name]:
        gone = [q for q in quotes if ba._norm(q) not in new]
        if gone:
            broken.append((_label(c), gone))
        else:
            intact += 1
    return {"extract": name, "claims": intact + len(broken), "intact": intact, "broken": broken}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("due")
    d.add_argument("--today", default="")
    k = sub.add_parser("check")
    k.add_argument("name")
    k.add_argument("newfile")
    a = ap.parse_args(argv)
    if a.cmd == "due":
        today = datetime.strptime(a.today, "%Y-%m-%d").date() if a.today else date.today()
        rows = due(today)
        if not rows:
            print(f"No source is due for review as of {today.isoformat()}.")
            return 0
        print(f"{len(rows)} source(s) due for review as of {today.isoformat()}:")
        for name, tier, age, limit, url, labels in rows:
            print(f"  {name} ({tier or 'ungraded'}), {age} days old, reviewed every {limit}")
            print(f"    {url}")
            for lab in labels:
                print(f"    supports: {lab}")
            if not labels:
                print("    supports no claim yet")
        return 0
    res = check(a.name, open(a.newfile, encoding="utf-8").read())
    if not res["broken"]:
        print(f"{res['extract']}: all {res['claims']} claim(s) still rest on words present in the new text.")
        return 0
    print(f"{res['extract']}: {len(res['broken'])} of {res['claims']} claim(s) rest on words no longer present.")
    for lab, gone in res["broken"]:
        print(f"  {lab}")
        for q in gone:
            print(f"    missing: {q}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
