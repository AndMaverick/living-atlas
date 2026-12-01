"""The command line. Exit codes: 0 ok, 2 bad input or a snapshot that cannot be trusted."""
from __future__ import annotations

import argparse
from datetime import date
import json
import sys

import os
import shlex
import time

from . import snapshot
from .exposure import build as build_exposure, describe, history as exposure_history, jur_label, load_atlas, org_label, placed_by_vendor, placed_jurisdictions, gaps_text, go_deeper, vendors_in
from .extract import scan
from .findings import analyze
from . import card as cardmod, chain as chainmod, portfolio as pf
from .render import _behind, _fingerprint, render_html
from .sovereignty import compute as compute_fingerprint
from .store import Atlas, Node


def _map(args) -> int:
    t0 = time.perf_counter()
    if not os.path.isdir(args.path):
        print(f"living-atlas: not a directory: {args.path}", file=sys.stderr)
        return 2
    result = scan(args.path)
    report = analyze(result.evidence)
    first = time.perf_counter() - t0
    repo = os.path.basename(os.path.abspath(args.path))
    if args.json:
        print(_dump({
            "repo": repo, "files": result.files_scanned, "seconds": round(first, 3), "fingerprint": report.fingerprint,
            "providers": sorted(set(vendors_in(result.evidence))),
            "findings": [{"kind": f.kind, "headline": f.headline, "detail": f.detail, "score": f.score, "fix": f.fix,
                          "evidence": [{"where": e.where, "text": e.text} for e in f.evidence]} for f in report.findings],
        }, indent=2, sort_keys=True))
        return 0
    head = report.findings[0].headline if report.findings else "No gaps found in what this repo says about where things run."
    out = args.out or f"{repo}.sovereign-map.html"
    behind = fp_html = chain_html = card_html = ""
    lead = ""
    names = vendors_in(result.evidence)
    try:
        atlas = load_atlas()
        today = date.today().isoformat()
        fpr = compute_fingerprint(report, result.evidence, atlas, today)
        fp_html = _fingerprint(fpr)
        exp = build_exposure(names, atlas, today, placed_jurisdictions(report), placed_by_vendor(report), _categories(result.evidence))
        behind = _behind(tuple(describe(exp)), exp.lineage, exp.unknown, atlas.snapshot().id, exp.as_of, exp.undocumented, go_deeper(exp, shlex.quote(args.path)))
        ch = chainmod.build(exp, atlas, today)
        chain_html = chainmod.section(ch) + ('<p class="chain-note">Invented sample app, not a real company.</p>' if pf.is_sample(args.path) else '')
        lead = (ch.lead + " " + ch.reach).strip()
        sample = pf.is_sample(args.path)
        card_svg = cardmod.render(repo, head, fpr, _credit(), ch.lead, ch, sample)
        card_html = ('<h2>Your Sovereignty Card</h2><div class="map" style="padding:10px">' + card_svg +
                     '</div><p class="chain-note">One image of this repository, made to be shared. Save it with: '
                     f'<code>python3 -m living_atlas card {_e_html(shlex.quote(args.path))} --out card.svg</code></p>')
    except (OSError, ValueError):
        behind = ""
    page = render_html(report, repo, result.files_scanned, result.seconds, behind, fp_html, chain_html, card_html, pf.is_sample(args.path))
    try:
        with open(out, "w", encoding="utf-8") as f:
            f.write(page)
    except OSError as e:
        print(f"living-atlas: cannot write {out}: {e.strerror or e}", file=sys.stderr)
        return 2
    print(f"sovereign.map  {repo}")
    print(f"  Read {result.files_scanned} file{'s' if result.files_scanned != 1 else ''}, recognised {len(names)} provider{'s' if len(names) != 1 else ''}, "
          f"and followed who owns and hosts them in the signed snapshot, in {first:.2f}s.")
    print()
    print(f"  {head}")
    if lead:
        print(f"  {lead}")
    print()
    print(f"  Open {out}, then hover a company to follow its thread.")
    print(f"  Share a one image summary: python3 -m living_atlas card {shlex.quote(args.path)} --out card.svg")
    print(f"  {_credit()}")
    return 0


def _e_html(x: str) -> str:
    import html as _h
    return _h.escape(x, quote=True)


def _card(args) -> int:
    if not os.path.isdir(args.path):
        print(f"living-atlas: not a directory: {args.path}", file=sys.stderr)
        return 2
    atlas = load_atlas()
    r = pf.read_repo(args.path, atlas, args.as_of)
    svg = cardmod.render(r.name, r.headline, r.fp, _credit(), r.chain.lead, r.chain, r.sample)
    out = args.out or f"{r.name}.sovereignty-card.svg"
    try:
        with open(out, "w", encoding="utf-8") as f:
            f.write(svg)
    except OSError as e:
        print(f"living-atlas: cannot write {out}: {e.strerror or e}", file=sys.stderr)
        return 2
    print(f"card written to {out}. It names the snapshot it was drawn from; keep that line if you share it.")
    return 0


def _portfolio(args) -> int:
    if not os.path.isdir(args.path):
        print(f"living-atlas: not a directory: {args.path}", file=sys.stderr)
        return 2
    atlas = load_atlas()
    repos = pf.read_all(args.path, atlas, args.as_of)
    if not repos:
        print("living-atlas: no folder inside it points at a provider this product recognises. Point it at a folder that holds repositories.", file=sys.stderr)
        return 2
    page = pf.render(repos, args.path, _credit(), args.as_of)
    out = args.out or "estate.sovereign-map.html"
    try:
        with open(out, "w", encoding="utf-8") as f:
            f.write(page)
    except OSError as e:
        print(f"living-atlas: cannot write {out}: {e.strerror or e}", file=sys.stderr)
        return 2
    est = pf.estate(repos)
    print(f"sovereign.map  estate of {len(repos)} repositories")
    if est["companies"]:
        top, v = est["companies"][0]
        print(f"  Across {len(v['repos'])} of {len(repos)} repositories, {len(v['providers'])} providers lead back to {chainmod.co(top)}")
    print(f"  Open {out}.")
    print(f"  {_credit()}")
    return 0


def _sig() -> str:
    d = snapshot.current()
    return f"verified ({d.key_id})" if d.signed else "not signed"


def _dump(obj, **kw) -> str:
    """JSON output always names the snapshot it came from and whether its signature was verified."""
    d = snapshot.current()
    head = {"snapshot": d.snapshot_id, "signature": _sig()}
    body = {**head, **obj} if isinstance(obj, dict) else {**head, "results": obj}
    return json.dumps(body, **kw)


def _credit() -> str:
    d = snapshot.current()
    return f"AndMaverick Living Atlas, snapshot {d.snapshot_id}" + (f", signature verified ({d.key_id})." if d.signed else ".")


def _ordered(exp) -> list:
    """The shared dependency first, then who owns whom, then the rest."""
    d = describe(exp)
    lead = [l for l in d if l.startswith("Different ")]
    return lead + list(exp.lineage) + [l for l in d if l not in lead]


def _categories(evidence) -> dict:
    from .sovereignty import category_of
    return {v: category_of(v, evidence) for v in vendors_in(evidence)}


def _exposure(args) -> int:
    if not os.path.isdir(args.path):
        print(f"living-atlas: not a directory: {args.path}", file=sys.stderr)
        return 2
    try:
        atlas = load_atlas()
    except (OSError, ValueError) as e:
        print(f"living-atlas: {e}", file=sys.stderr)
        return 2
    result = scan(args.path)
    report = analyze(result.evidence)
    names = vendors_in(result.evidence)
    placed = placed_jurisdictions(report)
    snap = atlas.snapshot()
    if args.since:
        rows = exposure_history(names, atlas, args.since, args.as_of, placed)
        if args.json:
            print(_dump([{"vendor": n, "before": list(pa), "after": list(pb), "jurisdictions_before": list(ja), "jurisdictions_after": list(jb)}
                              for n, pa, pb, ja, jb in rows], indent=2))
            return 0
        if not rows:
            print(f"Nothing the Atlas records changed about who stands behind these providers between {args.since} and {args.as_of}.")
        for n, pa, pb, ja, jb in rows:
            before = ", ".join(org_label(x) for x in pa)
            after = ", ".join(org_label(x) for x in pb)
            was = f"On {args.since} the Atlas shows {n} behind: {before}." if before else f"On {args.since} the Atlas holds nothing about who stands behind {n}."
            print(f"{n}. {was} On {args.as_of}: {(after or 'nothing recorded').rstrip('.')}.")
            if ja != jb:
                print(f"  Jurisdictions tied to it: {', '.join(jur_label(j) for j in ja) or 'none recorded'} -> {', '.join(jur_label(j) for j in jb) or 'none recorded'}.")
        print(f"  The repository did not change. {_credit()}")
        return 0
    exp = build_exposure(names, atlas, args.as_of, placed, placed_by_vendor(report), _categories(result.evidence))
    if args.json:
        print(_dump({
            "as_of": exp.as_of, "snapshot": snap.id, "placed": list(exp.placed), "unknown": list(exp.unknown), "undocumented": list(exp.undocumented),
            "lines": _ordered(exp),
            "vendors": [{"name": v.name, "behind": [org_label(p) for p in v.parents],
                         "hosts": [{"org": org_label(h.org), "data_locations": list(h.jurs), "coverage": h.coverage, "status": h.status, "claim": h.claim[:12]} for h in v.hosts]}
                        for v in exp.vendors],
        }, indent=2))
        return 0
    lines = _ordered(exp)
    print(f"Who stands behind these providers, as of {exp.as_of}")
    for l in lines or ["Nothing the Atlas holds links these providers to a shared owner, host or jurisdiction."]:
        print(f"  {l}")
    if exp.unknown or exp.undocumented:
        print(f"  {gaps_text(exp.unknown, exp.undocumented)}")
    print("  This records ownership, governance, infrastructure, processing and jurisdiction. It does not say what any law requires.")
    steps = go_deeper(exp, shlex.quote(args.path))
    if steps:
        print("  Go deeper:")
        for t in steps:
            print(f"    {t}")
    print(f"  {_credit()}")
    return 0


def _draft(args) -> int:
    from . import govern
    if not os.path.isdir(args.path):
        print(f"living-atlas: not a directory: {args.path}", file=sys.stderr)
        return 2
    try:
        arch, policy, notes = govern.draft(args.path, args.home, args.as_of)
        a, p = govern.write(args.out, arch, policy)
    except (OSError, ValueError) as e:
        print(f"living-atlas: {e}", file=sys.stderr)
        return 2
    print(f"sovereign.map  draft for {os.path.basename(os.path.abspath(args.path))}")
    print(f"  Wrote {a} and {p}: {len(arch['nodes']) - 1} provider{'s' if len(arch['nodes']) != 2 else ''}, placed where your repository says and otherwise unknown.")
    print("  The data classes are a placeholder, because a scan cannot see what data flows. Edit both files, then enforce them:")
    print(f"    python3 -m living_atlas govern check {shlex.quote(a)} {shlex.quote(p)} --lint")
    for n in notes:
        print(f"  Note: {n}")
    print(f"  {_credit()}")
    return 0


def _end(text: str) -> str:
    return text if text.endswith(".") else text + "."


def _resolve_org(atlas, query: str, as_of: str):
    """An organization id, a Atlas name, or part of one. Returns (id, None) or (None, why)."""
    from .exposure import NAMES
    from .relations import subsidiaries
    known = {o for c in atlas.true_at(as_of) for o in (c.subject, c.object) if o.startswith("org:")}
    if query in known:
        return query, None
    q = query.lower()
    hits = sorted(o for o in known if q in o.lower() or q in NAMES.get(o, "").lower())
    if len(hits) > 1:
        owned = {c.object for c in atlas.true_at(as_of, predicate="owns") if (c.attr("share") is None or c.attr("share") > 0.5)}
        top = [h for h in hits if h not in owned]
        parents = [h for h in top if subsidiaries(atlas, h, as_of) - {h}]
        hits = top if len(top) == 1 else parents if len(parents) == 1 else hits
    if len(hits) > 1:
        weight = {h: sum(1 for c in atlas.true_at(as_of) if h in (c.subject, c.object)) for h in hits}
        best = max(weight.values())
        leaders = [h for h in hits if weight[h] == best]
        hits = leaders if len(leaders) == 1 else hits
    if len(hits) == 1:
        return hits[0], None
    return None, (f"no organization in the Atlas matches {query!r}" if not hits else f"{query!r} matches several: {', '.join(org_label(h) for h in hits)}. Say which, in more words.")


def _sphere(args) -> int:
    from .exposure import VENDOR_ORG
    from .relations import sphere_of_repo, subsidiaries
    if not os.path.isdir(args.path):
        print(f"living-atlas: not a directory: {args.path}", file=sys.stderr)
        return 2
    atlas = load_atlas()
    org, why = _resolve_org(atlas, args.org, args.as_of)
    if not org:
        print(f"living-atlas: {why}", file=sys.stderr)
        return 2
    result = scan(args.path)
    names = vendors_in(result.evidence)
    ties = sphere_of_repo(atlas, {n: VENDOR_ORG[n] for n in names if n in VENDOR_ORG}, org, args.as_of)
    inside = sorted(subsidiaries(atlas, org, args.as_of) - {org})
    snap = atlas.snapshot()
    if args.json:
        print(_dump({"org": org, "as_of": args.as_of, "snapshot": snap.id, "controls": inside,
                          "ties": [{"vendor": t.vendor, "relationship": t.relationship, "note": t.note, "status": t.status,
                                    "claim": t.claim[:12]} for t in ties]}, indent=2))
        return 0
    print(f"{org_label(org)} across this repository, as of {args.as_of}")
    if inside:
        print("  It controls: " + _end(", ".join(org_label(o) for o in inside)))
    for t in ties:
        note = t.note.replace(t.via, org_label(t.via)) if t.via else t.note
        print(f"  {t.vendor}: {t.relationship}, {note}" + (f" ({t.status})" if t.status else ""))
    if not ties:
        print("  Nothing the Atlas documents ties this repository's providers to it.")
    print(f"  {_credit()}")
    return 0


def _fingerprint_cmd(args) -> int:
    if not os.path.isdir(args.path):
        print(f"living-atlas: not a directory: {args.path}", file=sys.stderr)
        return 2
    atlas = load_atlas()
    result = scan(args.path)
    report = analyze(result.evidence)
    fp = compute_fingerprint(report, result.evidence, atlas, args.as_of)
    if args.json:
        print(_dump({"as_of": fp.as_of, "method": fp.version, "providers": fp.providers, "ultimate_parents": fp.ultimate_parents,
                          "jurisdictions": fp.jurisdictions,
                          "research_coverage": [{"label": l, "done": k, "of": m} for l, k, m in fp.coverage],
                          "dimensions": [{"name": d.label, "score": d.score, "arithmetic": d.why} for d in fp.dimensions]}, indent=2))
        return 0
    print(f"Sovereignty Fingerprint, method {fp.version}, as of {fp.as_of}")
    for d in fp.dimensions:
        print(f"  {d.label:<28}{(str(d.score) + '/100') if d.score is not None else 'not scorable':<14}{d.why}")
    print(f"  Providers {fp.providers}   Ultimate parents {fp.ultimate_parents}   Jurisdictions {fp.jurisdictions}")
    for label, k, m in fp.coverage:
        print(f"  Research coverage, separate from the scores: {k} of {m} {label}")
    print(f"  {_credit()}")
    return 0


def _coverage(args) -> int:
    from . import dossier as dz
    atlas = load_atlas()
    targets = json.load(open(snapshot.targets_path(), encoding="utf-8"))["targets"]
    notes = dz.load()
    names = dz.RELS
    rows, documented, researched, cells = [], 0, 0, 0
    for t in targets:
        st = dz.states(atlas, t["org"], args.as_of, notes.get(t["org"]))
        inherited = bool(t.get("product_of_org"))
        rows.append((t["name"], t["category"], tuple(st[n][0] for n in names), inherited))
        if not inherited:
            cells += 5
            documented += sum(1 for n in names if st[n][0] == "documented")
            researched += sum(1 for n in names if dz.researched(st[n][0]))
    if args.json:
        print(_dump({"as_of": args.as_of, "cells": cells, "documented": documented, "researched": researched,
                          "providers": [{"name": n, "category": c, **dict(zip(names, s))} for n, c, s, _ in rows]}, indent=2))
        return 0
    mark = {"documented": "x", "not_disclosed": "n", "gap": "o", "unresearched": "."}
    print(f"{'provider':<22}{'category':<15}" + "".join(f"{n[:5]:<7}" for n in names))
    for n, c, s, inh in rows:
        print(f"{n:<22}{c:<15}" + "".join(f"{('~' if inh and v == 'documented' else mark[v]):<7}" for v in s))
    own = sum(1 for r in rows if not r[3])
    print("x documented   n researched, the provider does not disclose it   o researched, not yet found   . not researched   ~ parent company only")
    print(f"{documented} of {cells} cells documented across {own} providers that are companies in their own right. The rest are not yet documented.")
    print(_credit())
    return 0


def _dossier(args) -> int:
    from . import dossier as dz
    from .exposure import NAMES
    from .relations import relationships
    atlas = load_atlas()
    org, why = _resolve_org(atlas, args.provider, args.as_of)
    notes = dz.load()
    if not org:
        hit = [o for o, d in notes.items() if args.provider.lower() in d.provider.lower() or args.provider.lower() in o.lower()]
        org, why = (hit[0], None) if len(hit) == 1 else (None, why)
    if not org:
        print(f"living-atlas: {why}", file=sys.stderr)
        return 2
    d = notes.get(org)
    st = dz.states(atlas, org, args.as_of, d)
    rel = relationships(atlas, org, args.as_of)
    snap = atlas.snapshot()
    title = org_label(org)
    if args.json:
        print(_dump({"org": org, "as_of": args.as_of, "snapshot": snap.id,
                          "states": {k: {"state": v[0], "note": v[1]} for k, v in st.items()},
                          "unresolved": list(d.unresolved) if d else []}, indent=2))
        return 0
    def rows(name, direction="behind"):
        out = []
        for r in rel[name]:
            if r.direction != direction:
                continue
            a = dict(r.attrs)
            bits = [r.status, f"since {r.since}"]
            if a.get("share"):
                bits.insert(0, ("roughly " if a.get("precision") == "roughly" else "") + f"{round(a['share'] * 100)}%")
            for k in ("purpose", "scope", "state"):
                if a.get(k):
                    bits.append(str(a[k]))
            if a.get("jurs"):
                bits.append("in " + ", ".join(a["jurs"].split(",")))
            out.append(f"    {org_label(r.other)} ({', '.join(bits)})")
        return out
    print(f"{title}   dossier as of {args.as_of}   {snap.id}")
    sections = [("Corporate structure", "ownership"), ("Governance", "governance"), ("Infrastructure", "infrastructure"),
                ("Subprocessors", "processing")]
    for label, key in sections:
        s, why = st[key]
        print(f"  {label}: {s}" + (f" ({why})" if s != "documented" and why else ""))
        for line in rows(key):
            print(line)
    s, why = st["jurisdiction"]
    print(f"  Jurisdictions: {s}" + (f" ({why})" if s != "documented" and why else ""))
    for r in rel["jurisdiction"]:
        a = dict(r.attrs)
        print(f"    {r.other.split(':', 1)[1]}{' (' + a['state'] + ')' if a.get('state') else ''} ({r.status}, since {r.since})")
    stands = [r for r in rel["ownership"] + rel["infrastructure"] + rel["processing"] if r.direction == "under"]
    if stands:
        print(f"  Others that rely on or are owned by it: {len(stands)}")
    print("  Historical changes:")
    for vf, vt, sub, pred, obj, status, sup in dz.history(atlas, org):
        end = f", until {vt}" if vt else ""
        retired = f", retired {sup[:10]}" if sup else ""
        print(f"    {vf}{end}: {org_label(sub)} {pred.replace('_', ' ')} {org_label(obj) if obj.startswith('org:') else obj} ({status}{retired})")
    print("  Unresolved questions:")
    for q in (d.unresolved if d else ()):
        print(f"    {q}")
    for rname, (state, why) in st.items():
        if state in ("gap", "not_disclosed"):
            print(f"    {rname}: {why}")
    print(f"  {_credit()}")
    return 0


def main(argv=None) -> int:
    if sys.version_info < (3, 11):
        print("living-atlas: this product needs Python 3.11 or newer.", file=sys.stderr)
        return 2
    try:
        return _main(argv)
    except snapshot.SnapshotError as e:
        print(f"living-atlas: {e}", file=sys.stderr)
        print("living-atlas: nothing was read from this snapshot. Reinstall the product, or use a snapshot published by AndMaverick.", file=sys.stderr)
        return 2


def _main(argv=None) -> int:
    def _day(text: str) -> str:
        try:
            date.fromisoformat(text)
        except ValueError:
            raise argparse.ArgumentTypeError(f"{text!r} is not a date; write it as YYYY-MM-DD") from None
        return text
    raw = list(sys.argv[1:] if argv is None else argv)
    at = 2 if raw[:1] == ["--snapshot"] else 0
    if len(raw) > at and raw[at] == "govern":
        from sovereign_map.cli import main as govern_main
        return govern_main(raw[at + 1:] or ["--help"])        # the rule engine parses its own arguments, including --help
    p = argparse.ArgumentParser(prog="living-atlas")
    p.add_argument("--snapshot", metavar="DIR", help="read this signed snapshot folder instead of the one installed with the product")
    sub = p.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("map", help="read a repository and draw where its architecture runs")
    m.add_argument("path"); m.add_argument("--out", help="where to write the HTML page")
    m.add_argument("--json", action="store_true", help="print the findings as JSON instead of text")
    x = sub.add_parser("exposure", help="who owns, hosts and controls the providers a repository uses")
    x.add_argument("path"); x.add_argument("--as-of", type=_day, default=date.today().isoformat(), help="a date, YYYY-MM-DD")
    x.add_argument("--since", type=_day, help="compare with this earlier date instead")
    x.add_argument("--json", action="store_true")
    sp = sub.add_parser("sphere", help="what one organization touches across a repository")
    sp.add_argument("path"); sp.add_argument("org"); sp.add_argument("--as-of", type=_day, default=date.today().isoformat()); sp.add_argument("--json", action="store_true")
    fpc = sub.add_parser("fingerprint", help="the Sovereignty Fingerprint of a repository")
    fpc.add_argument("path"); fpc.add_argument("--as-of", type=_day, default=date.today().isoformat()); fpc.add_argument("--json", action="store_true")
    dsr = sub.add_parser("dossier", help="the standard research dossier for one provider")
    dsr.add_argument("provider"); dsr.add_argument("--as-of", type=_day, default=date.today().isoformat()); dsr.add_argument("--json", action="store_true")
    cd = sub.add_parser("card", help="one shareable image of a repository's Sovereignty Fingerprint")
    cd.add_argument("path"); cd.add_argument("--out", help="where to write the SVG"); cd.add_argument("--as-of", type=_day, default=date.today().isoformat())
    pt = sub.add_parser("portfolio", help="read every repository in a folder and show which companies stand behind all of it")
    pt.add_argument("path"); pt.add_argument("--out", help="where to write the HTML page"); pt.add_argument("--as-of", type=_day, default=date.today().isoformat())
    dr = sub.add_parser("draft", help="turn a scan into a starting architecture and policy for the rule checker")
    dr.add_argument("path"); dr.add_argument("--home", required=True, help="where your own system runs, for example AE or US-East")
    dr.add_argument("--out", default="sovereign-draft", help="folder to write architecture.json and policy.json into"); dr.add_argument("--as-of", type=_day, default=date.today().isoformat())
    gv = sub.add_parser("govern", add_help=False, help="define sovereignty rules and enforce them: check, diff, graph, exposure, egress, paths, fingerprint")
    gv.add_argument("rest", nargs=argparse.REMAINDER, help="arguments for the rule checker, for example: check architecture.json policy.json --lint")
    cv = sub.add_parser("coverage", help="how deeply the first 50 providers are documented")
    cv.add_argument("--as-of", type=_day, default=date.today().isoformat()); cv.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    if args.snapshot is not None:
        snapshot.use(args.snapshot)
    if args.cmd == "draft":
        return _draft(args)
    if args.cmd == "sphere":
        return _sphere(args)
    if args.cmd == "fingerprint":
        return _fingerprint_cmd(args)
    if args.cmd == "coverage":
        return _coverage(args)
    if args.cmd == "dossier":
        return _dossier(args)
    if args.cmd == "map":
        return _map(args)
    if args.cmd == "card":
        return _card(args)
    if args.cmd == "portfolio":
        return _portfolio(args)
    return _exposure(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
