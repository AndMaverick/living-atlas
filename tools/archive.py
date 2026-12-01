"""Archive the primary document behind a saved extract and check the claims against it.

    python3 tools/archive.py NAME [--url URL]

Fetches the source URL (or --url, which may be a file:// path), stores the raw bytes as sources/NAME.page with its
sha256, strips markup to text, and reports for every claim resting on NAME whether each quoted passage is
  exact    present word for word in the primary document
  cells    every piece of a table row (split on " | ") is present, but not as one line
  missing  not found; the extract summarised something the document does not say in those words

It changes nothing else. To make the archived page the cited source, a claim's source is rebuilt with
hash_of "page" and the page hash once its quotes are exact. The extract stays as the record of what was read first.
Needs network access to the source host.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from html.parser import HTMLParser
from urllib.request import Request, urlopen

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import build_atlas as ba  # noqa: E402


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        self.skip += tag in ("script", "style")

    def handle_endtag(self, tag):
        self.skip -= tag in ("script", "style") and self.skip > 0

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def _pdf_text(raw: bytes) -> str:
    """Text of a PDF page set, or "" when no reader is available (the grade then says missing, not a guess)."""
    try:
        import io
        from pypdf import PdfReader
        return ba._norm(" ".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(raw)).pages))
    except Exception:
        pass
    try:
        import subprocess
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(raw)
            f.flush()
            return ba._norm(subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, timeout=120).stdout.decode("utf-8", "replace"))
    except Exception:
        return ""


def to_text(raw: bytes) -> str:
    if raw[:5] == b"%PDF-":
        return _pdf_text(raw)
    p = _Text()
    p.feed(raw.decode("utf-8", "replace"))
    return ba._norm(" ".join(p.parts))


def grade(quote: str, text: str) -> str:
    q = ba._norm(quote)
    if q in text:
        return "exact"
    cells = [c.strip() for c in q.split("|") if c.strip()]
    if len(cells) > 1 and all(c in text for c in cells):
        return "cells"
    return "missing"


def archive(name: str, url: str = "", fetch=None, user_agent: str = "research-archiver") -> dict:
    prov_path = os.path.join(ba.SRC, "PROVENANCE.json")
    prov = json.load(open(prov_path, encoding="utf-8"))
    meta = prov.get(name + ".txt")
    if not meta:
        raise SystemExit(f"{name}: no such extract")
    url = url or meta["url"]
    raw = fetch(url) if fetch else urlopen(Request(url, headers={"User-Agent": user_agent}), timeout=60).read()
    path = os.path.join(ba.SRC, name + ".page")
    open(path, "wb").write(raw)
    text = to_text(raw)
    results = []
    for c in ba.CLAIMS:
        for ex, quotes in c["support"]:
            if ex == name:
                results.append((f"{c['s']} {c['p']} {c['o']}", [(q, grade(q, text)) for q in quotes]))
    return {"extract": name, "url": url, "page_sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "claims": results}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--url", default="")
    a = ap.parse_args(argv)
    r = archive(a.name, a.url)
    print(f"{r['extract']}: archived {r['bytes']} bytes from {r['url']}\n  sha256 {r['page_sha256']}")
    tally = {"exact": 0, "cells": 0, "missing": 0}
    for lab, qs in r["claims"]:
        for q, g in qs:
            tally[g] += 1
            if g != "exact":
                print(f"  {g}: {lab}: {q}")
    print(f"  quotes: {tally['exact']} exact, {tally['cells']} cells only, {tally['missing']} missing")
    return 0 if not tally["missing"] else 1


if __name__ == "__main__":
    sys.exit(main())
