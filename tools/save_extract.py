"""Save one fetched answer as a hashed extract and register it in PROVENANCE.json.

    python3 tools/save_extract.py NAME URL TIER ORIGIN [--published YYYY-MM-DD] [--retrieved STAMP] [--prompt-file F] < answer.txt

The answer text is read from standard input exactly as received. The file's hash is what claims cite.
Re-saving the same name replaces the extract only when --replace is given, so a source is never changed silently.
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "living_atlas", "data", "atlas", "sources")
NOTE = ("WebFetch answers a prompt about the page and returns a short summary with exact quotes. "
        "The text below is that answer as received. It is an extract, not the page.")


def save(name, url, tier, origin, text, published="", retrieved="", prompt="", replace=False):
    path = os.path.join(SRC, name + ".txt")
    if os.path.exists(path) and not replace:
        raise SystemExit(f"{name}: already saved; pass replace to overwrite")
    retrieved = retrieved or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = f"source: {url}\nretrieved_at: {retrieved}\nnote: {NOTE}\nprompt: {prompt}\n---\n{text.strip()}\n"
    open(path, "w", encoding="utf-8").write(body)
    prov_path = os.path.join(SRC, "PROVENANCE.json")
    prov = json.load(open(prov_path, encoding="utf-8"))
    entry = {"url": url, "retrieved_at": retrieved, "hash_of": "extract", "sha256": hashlib.sha256(body.encode()).hexdigest(),
             "tier": tier, "origin": origin}
    if published:
        entry["published"] = published
    prov[name + ".txt"] = entry
    json.dump(prov, open(prov_path, "w"), indent=1)
    return entry


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("url"); ap.add_argument("tier"); ap.add_argument("origin")
    ap.add_argument("--published", default=""); ap.add_argument("--retrieved", default="")
    ap.add_argument("--prompt-file", default=""); ap.add_argument("--replace", action="store_true")
    a = ap.parse_args()
    prompt = open(a.prompt_file).read().strip() if a.prompt_file else ""
    print(save(a.name, a.url, a.tier, a.origin, sys.stdin.read(), a.published, a.retrieved, prompt, a.replace)["sha256"])
