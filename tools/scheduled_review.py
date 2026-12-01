"""The scheduled source review. Runs in the private research repository on a schedule, with network access.

    RESEARCH_CONTACT="a monitored business address" python3 tools/scheduled_review.py [--today YYYY-MM-DD] [--limit N]

For every saved extract that has never been archived, or is due for review under tools/review.py, it fetches the
primary page, stores the raw bytes as sources/NAME.page, and appends one line to sources/ARCHIVE_LOG.jsonl:
when it was fetched, its sha256, and how many of the quoted passages the claims rest on are exact, found only
as table cells, or missing from the primary page. It records and changes nothing else. It does not edit claims
and it does not touch the observation log: a quote missing from a primary page means the summary read first
did not use the page's words, and that is for a person to resolve in a reviewed change, not for a scheduled job.

RESEARCH_CONTACT is required. It goes in the User-Agent header so a site operator, the SEC in particular, can
reach whoever is making the requests. It is read from the environment and never written to a file here.
Needs network access to the source hosts; nothing in the commercial product runs this.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import date, datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import archive as ar  # noqa: E402
import build_atlas as ba  # noqa: E402
import review  # noqa: E402

PAUSE_SECONDS = 1.0     # well under the 10 requests a second the SEC asks for


def log_path() -> str:
    return os.path.join(ba.SRC, "ARCHIVE_LOG.jsonl")


def targets(today: date) -> list:
    """Extracts to fetch: never archived, or due for review."""
    prov = json.load(open(os.path.join(ba.SRC, "PROVENANCE.json"), encoding="utf-8"))
    due = {row[0] for row in review.due(today)}
    out = []
    for fname in sorted(prov):
        name = fname[:-4]
        if not os.path.exists(os.path.join(ba.SRC, name + ".page")) or name in due:
            out.append(name)
    return out


def run(today: date, contact: str, limit: int = 0, fetch=None, pause: float = PAUSE_SECONDS, log: str = "") -> list:
    if not contact.strip():
        raise SystemExit("RESEARCH_CONTACT is not set. Requests to source sites must say who is making them.")
    log = log or log_path()
    agent = f"AndMaverick research {contact.strip()}"
    names = targets(today)
    if limit:
        names = names[:limit]
    rows = []
    for i, name in enumerate(names):
        row = {"extract": name, "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        try:
            r = ar.archive(name, fetch=fetch, user_agent=agent)
            tally = {"exact": 0, "cells": 0, "missing": 0}
            for _, qs in r["claims"]:
                for _, g in qs:
                    tally[g] += 1
            row.update({"url": r["url"], "page_sha256": r["page_sha256"], "bytes": r["bytes"], "quotes": tally})
        except Exception as e:                      # one unreachable site must not stop the rest
            row.update({"error": f"{type(e).__name__}: {e}"[:300]})
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")
        rows.append(row)
        if pause and i + 1 < len(names):
            time.sleep(pause)
    return rows


def summary(rows: list) -> str:
    ok = [r for r in rows if "error" not in r]
    lines = [f"Source review: {len(rows)} fetched, {len(ok)} archived, {len(rows) - len(ok)} failed.", ""]
    for r in rows:
        if "error" in r:
            lines.append(f"- {r['extract']}: failed ({r['error']})")
        else:
            q = r["quotes"]
            lines.append(f"- {r['extract']}: {q['exact']} exact, {q['cells']} cells only, {q['missing']} missing")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", default="")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    today = datetime.strptime(a.today, "%Y-%m-%d").date() if a.today else date.today()
    rows = run(today, os.environ.get("RESEARCH_CONTACT", ""), a.limit)
    text = summary(rows)
    print(text)
    out = os.environ.get("GITHUB_STEP_SUMMARY")
    if out:
        open(out, "a", encoding="utf-8").write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
