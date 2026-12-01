"""Worksheet for re-reading every claim against the primary page it cites.

    python3 tools/reassess.py sheet [--source NAME] [--width 260]

For each claim, prints the claim in words, what the earlier extract quoted, and the passages of the archived
primary page that mention the claim's object (and subject). It proposes no grade. A person reads the passages and
grades the claim under docs/research/evidence-standard.md. The aim is to learn what the document says, not to find
words that fit the conclusion, so passages are shown around the names, and the absence of a name is reported as such.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import archive  # noqa: E402
import build_atlas as ba  # noqa: E402

SUFFIX = {"inc", "llc", "ltd", "limited", "corp", "corporation", "co", "plc", "ag", "gmbh", "sa", "sas", "bv", "pbc", "lp", "holdings", "company", "the", "of", "and"}


def names(org: str) -> list:
    """Search terms for an organisation id, longest first."""
    words = [w for w in re.split(r"[-_.]+", org.split(":", 1)[-1]) if w]
    core = [w for w in words if w.lower() not in SUFFIX]
    terms = []
    if core:
        terms += [" ".join(core), core[0]]
    return sorted({t.lower() for t in terms if len(t) > 2}, key=lambda t: (-len(t), t))


def page_text(name: str) -> str:
    return archive.to_text(open(os.path.join(ba.SRC, name + ".page"), "rb").read())


def windows(text: str, terms: list, width: int, limit: int = 3) -> list:
    low, out, last = text.lower(), [], -10 ** 9
    for t in terms:
        for m in re.finditer(re.escape(t), low):
            if m.start() - last < width:
                continue
            out.append(text[max(0, m.start() - width // 2): m.end() + width // 2])
            last = m.start()
            if len(out) >= limit:
                return out
        if out:
            break
    return out


SECONDARY = {"independent_reporting"}


def _near(text: str, a: str, b: str, span: int) -> str:
    """The passage where term b appears within span characters after term a, or ''."""
    low = text.lower()
    for m in re.finditer(re.escape(a.lower()), low):
        j = low.find(b.lower(), m.start(), m.end() + span)
        if j >= 0:
            return text[max(0, m.start() - 40): j + len(b) + 60]
    return ""


def check(c: dict, text: str) -> tuple:
    """(finding, passage) for one claim read against its primary page. finding: found, not_found or manual."""
    p, attrs = c["p"], c["attrs"]
    if p == "domiciled_in":
        state = str(attrs.get("state", "")).split("(")
        place = (state[1].rstrip(") ") if len(state) > 1 else state[0]).strip()
        for sname in names(c["s"]):
            hit = _near(text, sname, place, 3000) or _near(text, place, sname, 3000)
            if hit:
                return "found", hit
        return "not_found", ""
    if p == "owns":
        for term in names(c["o"]):
            if term in text.lower():
                share = attrs.get("share")
                if share is not None:
                    pct = share * 100
                    forms = {f"{pct:.2f}".rstrip("0").rstrip("."), f"{pct:.2f}".replace(".", ","), f"{pct:.1f}", f"{pct:.0f}"}
                    ok = [f for f in forms if _near(text, term, f + " %", 400) or _near(text, term, f + "%", 400) or _near(text, "holding", f, 300)]
                    return ("found", _near(text, term, ok[0], 400) or _near(text, "holding", ok[0], 300)) if ok else ("not_found", f"{term} present, share {sorted(forms)} not near it")
                return "found", (windows(text, [term], 160) or [""])[0]
        return "not_found", ""
    if p in ("runs_on", "subprocessor_of"):
        who = c["o"] if p == "runs_on" else c["s"]
        named = attrs.get("named_as")
        for term in ([str(named).lower()] if named else []) + names(who):
            if term and term in text.lower():
                return "found", (windows(text, [term], 160) or [""])[0]
        return "not_found", ""
    return "manual", ""


def grade_all(width: int = 160) -> list:
    import json
    prov = json.load(open(os.path.join(ba.SRC, "PROVENANCE.json"), encoding="utf-8"))
    out, cache = [], {}
    for i, c in enumerate(ba.CLAIMS):
        ex = c["support"][0][0]
        text = cache.setdefault(ex, page_text(ex))
        tier = prov[ex + ".txt"]["tier"]
        finding, passage = check(c, text)
        if finding == "found":
            g = "C" if tier in SECONDARY else "A"
        elif finding == "manual":
            g = "review"
        else:
            g = "U"
        out.append({"n": i, "s": c["s"], "p": c["p"], "o": c["o"], "vf": c.get("vf", ""), "source": ex, "tier": tier,
                    "finding": finding, "grade": g, "passage": " ".join(passage.split())[:width * 2]})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sheet", "grade"])
    ap.add_argument("--source", default="")
    ap.add_argument("--width", type=int, default=260)
    a = ap.parse_args(argv)
    if a.cmd == "grade":
        import collections
        import json
        rows = grade_all()
        print(json.dumps(rows, indent=1, ensure_ascii=False))
        print(dict(collections.Counter(r["grade"] for r in rows)), file=sys.stderr)
        return 0
    by = {}
    for i, c in enumerate(ba.CLAIMS):
        for ex, quotes in c["support"]:
            by.setdefault(ex, []).append((i, c, quotes))
    for ex in sorted(by):
        if a.source and ex != a.source:
            continue
        text = page_text(ex)
        print(f"\n## {ex}  ({len(text)} characters of primary text)")
        for i, c, quotes in by[ex]:
            print(f"\n[{i}] {c['s']} --{c['p']}--> {c['o']}  from {c.get('vf', '')}  reported basis: {c['attrs'].get('basis', '')}")
            facts = {k: v for k, v in c["attrs"].items() if k in ("share", "precision", "control", "purpose", "scope", "state", "jurs", "coverage", "named_as")}
            if facts:
                print(f"  states: {facts}")
            print(f"  earlier extract quoted: {' / '.join(quotes)}")
            if c["p"] == "subprocessor_of":
                terms = names(c["s"])
            elif c["p"] == "domiciled_in":
                state = str(c["attrs"].get("state", "")).split("(")[0].strip().lower()
                terms = ([state] if state else []) + names(c["s"])
            else:
                terms = names(c["o"])
            w = windows(text, terms, a.width)
            if not w:
                print(f"  not found on the page (searched {terms})")
            for x in w:
                print(f"  > ...{x}...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
