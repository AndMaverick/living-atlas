"""A folder of repositories, read as one estate: which companies stand behind all of it.

Reads each immediate subfolder with the same scanner as `map`, then joins the results. Nothing is uploaded.
Every repository name comes from the file system and is escaped before it is drawn.
"""
from __future__ import annotations

import html
import os
from dataclasses import dataclass
from datetime import date

from . import chain as chainmod
from .exposure import build as build_exposure, jur_label, load_atlas, placed_by_vendor, placed_jurisdictions, vendors_in
from .extract import scan
from .findings import analyze
from .sovereignty import compute as compute_fingerprint, category_of

SAMPLE_MARK = "Invented for the sovereign.map samples"


def is_sample(path: str) -> bool:
    """True for the invented apps that ship in the box, which say so in their README."""
    try:
        with open(os.path.join(path, "README.md"), encoding="utf-8") as f:
            return SAMPLE_MARK in f.read(2000)
    except OSError:
        return False


SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", "target", "vendor"}


@dataclass(frozen=True)
class Repo:
    name: str
    path: str
    files: int
    headline: str
    fp: object
    exp: object
    chain: object
    providers: tuple
    sample: bool = False


def read_repo(path: str, atlas, as_of: str) -> Repo:
    result = scan(path)
    report = analyze(result.evidence)
    names = vendors_in(result.evidence)
    exp = build_exposure(names, atlas, as_of, placed_jurisdictions(report), placed_by_vendor(report),
                         {v: category_of(v, result.evidence) for v in names})
    fp = compute_fingerprint(report, result.evidence, atlas, as_of)
    ch = chainmod.build(exp, atlas, as_of)
    head = report.findings[0].headline if report.findings else "Nothing in this repository points outside it."
    return Repo(os.path.basename(os.path.abspath(path)), path, result.files_scanned, head, fp, exp, ch, tuple(names), is_sample(path))


def find_repos(root: str) -> list:
    out = []
    for name in sorted(os.listdir(root)):
        p = os.path.join(root, name)
        if name.startswith(".") or name in SKIP or os.path.islink(p) or not os.path.isdir(p):
            continue
        out.append(p)
    return out


def read_all(root: str, atlas, as_of: str) -> list:
    return [r for r in (read_repo(p, atlas, as_of) for p in find_repos(root)) if r.providers]


def _e(x) -> str:
    return html.escape(str(x), quote=True)


def estate(repos: list) -> dict:
    """Join the repositories: companies by how many providers and repositories lead back to them, providers by how many repositories use them."""
    by_parent: dict = {}
    by_vendor: dict = {}
    jurs: dict = {}
    for r in repos:
        for n, p, _, _ in r.chain.to_parent:
            by_parent.setdefault(p, {"providers": set(), "repos": set()})
            by_parent[p]["providers"].add((r.name, n))
            by_parent[p]["repos"].add(r.name)
        for p, j in r.chain.to_jur:
            jurs.setdefault(j, set()).add(r.name)
        for n in r.providers:
            by_vendor.setdefault(n, set()).add(r.name)
    companies = sorted(by_parent.items(), key=lambda kv: (-len(kv[1]["repos"]), -len(kv[1]["providers"]), chainmod.co(kv[0])))
    vendors = sorted(by_vendor.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    return {"companies": companies, "vendors": vendors, "jurs": sorted(jurs.items(), key=lambda kv: (-len(kv[1]), jur_label(kv[0])))}


CSS = """
.flowbox{background:radial-gradient(900px 380px at 80% 0%,#1a1030 0%,transparent 70%),linear-gradient(180deg,#0d0a15,#09070f);border:1px solid var(--rule);
border-radius:16px;padding:10px 12px 6px;box-shadow:inset 0 1px 0 rgba(232,201,135,.12),0 30px 60px -30px #000}
.flow .rb{fill:none;opacity:.5;mix-blend-mode:screen;transition:opacity .18s}
.flow .rl{fill:var(--text);font:500 14.5px var(--serif);paint-order:stroke;stroke:#09070f;stroke-width:4px;stroke-linejoin:round}
.flow .rl.off{fill:var(--dim);font-style:italic}
.flow .co{fill:var(--text);font:500 21px var(--serif);paint-order:stroke;stroke:#09070f;stroke-width:5px;stroke-linejoin:round}
.flow .cs{fill:var(--dim);font:500 10.5px var(--sans);letter-spacing:.16em;text-transform:uppercase}
.flow .hd{fill:var(--gold);opacity:.8;font:600 10.5px var(--sans);letter-spacing:.24em;text-transform:uppercase}
.flow .g{cursor:default}
.flow:has(.g:hover) .rb{opacity:.07}.flow:has(.g:hover) .g:hover .rb{opacity:.95}
.flow:has(.hc0:hover) .rb:not(.c0){opacity:.06}.flow:has(.hc0:hover) .rb.c0{opacity:.95}
.flow:has(.hc1:hover) .rb:not(.c1){opacity:.06}.flow:has(.hc1:hover) .rb.c1{opacity:.95}
.flow:has(.hc2:hover) .rb:not(.c2){opacity:.06}.flow:has(.hc2:hover) .rb.c2{opacity:.95}
.flow:has(.hc3:hover) .rb:not(.c3){opacity:.06}.flow:has(.hc3:hover) .rb.c3{opacity:.95}
.flow:has(.hc4:hover) .rb:not(.c4){opacity:.06}.flow:has(.hc4:hover) .rb.c4{opacity:.95}
.est{display:grid;gap:11px;margin:16px 0 6px}
.est .row{display:grid;grid-template-columns:minmax(120px,240px) 1fr 70px;gap:14px;align-items:center;font:500 15.5px var(--serif)}
.est .bar2{height:6px;border-radius:4px;background:var(--line);overflow:hidden}
.est .bar2 i{display:block;height:100%;background:linear-gradient(90deg,#b8975a,#fff3d9)}
.est .num{color:var(--dim);text-align:right;font:500 12.5px var(--sans);font-variant-numeric:tabular-nums;letter-spacing:.06em}
.repos{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:12px}
.rp{background:linear-gradient(180deg,#110d1b,#0b0812);border:1px solid var(--line);border-radius:14px;padding:14px 18px}
.rp h3{margin:0 0 4px;font:500 19px var(--serif)}.rp p{margin:4px 0;color:var(--dim);font-size:13.5px}
.rp .mini{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:10px 0 2px}
.rp .mini div{font-size:10px;color:var(--gold);letter-spacing:.14em;text-transform:uppercase}
.rp .mini b{display:block;font:400 22px var(--serif);color:var(--text);letter-spacing:0;text-transform:none}
.rp .mini .ns b{font-size:13px;color:var(--violet);padding-top:7px;font-style:italic}
@media (max-width:560px){.est .row{grid-template-columns:1fr 60px}.est .row .bar2{grid-column:1/3}.rp .mini{grid-template-columns:repeat(3,1fr)}.repos{grid-template-columns:1fr}}
"""

PALETTE = ("#e8c987", "#ff3b66", "#9b7bff", "#fff3d9", "#c98a5a")


def _join_names(names: list) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _giants(repos: list, est: dict) -> list:
    """The companies worth drawing: those that reach into two or more repositories, at most five, never fewer than three if they exist."""
    comps = [c for c, _ in est["companies"]]
    big = [c for c, v in est["companies"] if len(v["repos"]) >= 2][:5]
    return big if len(big) >= min(3, len(comps)) else comps[: min(3, len(comps))]


def flow(repos: list, est: dict, big: list) -> str:
    """Every repository on the left, the companies on the right, a ribbon for each company a repository leads back to."""
    if not big:
        return ""
    cidx = {c: i for i, c in enumerate(big)}
    ties: dict = {}
    for r in repos:
        for n, p, _, _ in r.chain.to_parent:
            if p in cidx:
                ties[(r.name, p)] = ties.get((r.name, p), 0) + 1

    def lead_company(r):
        got = [(ties[(r.name, c)], -cidx[c], c) for c in big if (r.name, c) in ties]
        return max(got)[2] if got else None

    order = sorted(repos, key=lambda r: ((cidx[lead_company(r)] if lead_company(r) else 99), -sum(ties.get((r.name, c), 0) for c in big), r.name.lower()))
    U, pitch, W = 2.6, 34, 1040
    xl, xr = 372, 690
    n = len(order)
    left_h = n * pitch
    csum = {c: sum(ties.get((r.name, c), 0) for r in order) * U for c in big}
    gap = 40
    right_h = sum(csum.values()) + gap * (len(big) - 1)
    H = int(max(left_h, right_h) + 70)
    top_l = 44 + (H - 70 - left_h) / 2
    top_r = 44 + (H - 70 - right_h) / 2
    cy, cur = {}, top_r
    for c in big:
        cy[c] = [cur, cur]          # bar top, running cursor
        cur += csum[c] + gap
    rib, nodes, labs = [], [], []
    for i, r in enumerate(order):
        yc = top_l + i * pitch + pitch / 2
        mine = [(c, ties[(r.name, c)]) for c in big if (r.name, c) in ties]
        nh = max(6.0, sum(t for _, t in mine) * U)
        yo = yc - nh / 2
        paths = []
        for c, t in mine:
            w = t * U
            y1 = yo + w / 2
            yo += w
            y2 = cy[c][1] + w / 2
            cy[c][1] += w
            mx = (xl + xr) / 2
            noun = "provider leads" if t == 1 else "providers lead"
            paths.append(f'<path class="rb c{cidx[c]}" d="M{xl + 6} {y1:.1f}C{mx:.0f} {y1:.1f} {mx:.0f} {y2:.1f} {xr} {y2:.1f}" stroke="{PALETTE[cidx[c]]}" stroke-width="{w:.1f}">'
                         f'<title>{_e(r.name)}: {t} {noun} back to {_e(chainmod.co(c))}</title></path>')
        if mine:
            nodes.append(f'<g class="g">{"".join(paths)}<rect x="{xl}" y="{yc - nh / 2:.1f}" width="6" height="{nh:.1f}" rx="2" fill="#f4ecdc"/>'
                         f'<rect x="0" y="{yc - pitch / 2:.1f}" width="{xl + 8}" height="{pitch}" fill="transparent"/>'
                         f'<text class="rl" x="{xl - 14}" y="{yc + 5:.1f}" text-anchor="end">{_e(_short_name(r.name))}</text></g>')
        else:
            nodes.append(f'<g class="g"><circle cx="{xl + 3}" cy="{yc:.1f}" r="3.6" fill="none" stroke="#9b7bff"/>'
                         f'<text class="rl off" x="{xl - 14}" y="{yc + 5:.1f}" text-anchor="end">{_e(_short_name(r.name))}</text>'
                         f'<title>{_e(r.name)}: nothing the snapshot can trace to these companies</title></g>')
    for c in big:
        top, _ = cy[c]
        h = csum[c]
        yc = top + h / 2
        k = len(est["companies"][[x for x, _ in est["companies"]].index(c)][1]["repos"])
        labs.append(f'<g class="hc{cidx[c]}"><rect x="{xr}" y="{top:.1f}" width="8" height="{h:.1f}" rx="2" fill="{PALETTE[cidx[c]]}"/>'
                    f'<rect x="{xr - 4}" y="{top - 8:.1f}" width="330" height="{h + 16:.1f}" fill="transparent"/>'
                    f'<text class="co" x="{xr + 24}" y="{yc + 1:.1f}">{_e(chainmod.co(c))}</text>'
                    f'<text class="cs" x="{xr + 24}" y="{yc + 21:.1f}">{k} of {len(repos)} repositories</text>'
                    f'<title>{_e(chainmod.co(c))}: {k} of {len(repos)} repositories lead back to it</title></g>')
    head = (f'<text class="hd" x="{xl - 14}" y="22" text-anchor="end">Your repositories</text><text class="hd" x="{xr + 24}" y="22">Where they converge</text>')
    return (f'<svg class="flow" viewBox="0 0 {W} {H}" role="img" aria-label="{n} repositories flowing into {_e(_join_names([chainmod.co(c) for c in big]))}">'
            f'{head}{"".join(nodes)}{"".join(labs)}</svg>')


def _short_name(name: str, n: int = 36) -> str:
    return name if len(name) <= n else name[: n - 1] + "…"


def _tie_kinds(repos: list, big: list) -> tuple:
    own = stake = host = total = 0
    for r in repos:
        for _, p, kinds, _ in r.chain.to_parent:
            if p in big:
                total += 1
                own += bool(set(kinds) & {"owned", "is"})
                stake += "stake" in kinds
                host += bool(set(kinds) & {"hosted", "hosted_part"})
    return total, own, stake, host


def render(repos: list, root: str, snapshot_line: str, as_of: str) -> str:
    from .render import CSS as BASE
    est = estate(repos)
    total = len(repos)
    big = _giants(repos, est)
    top = est["companies"][0] if est["companies"] else None
    sub = ""
    if len(big) >= 2:
        covered = sum(1 for r in repos if any(p in big for _, p, _, _ in r.chain.to_parent))
        names = _join_names([chainmod.co(c) for c in big[:3]])
        title = (f"Every one of your {total} repositories leads back to at least one of {names}." if covered == total and total > 1
                 else f"{covered} of your {total} repositories lead back to at least one of {names}.")
        n_ties, own, stake, host = _tie_kinds(repos, big[:3])
        bits = [f"{own} ownership" if own else "", f"{stake} minority stake{'s' if stake != 1 else ''}" if stake else "", f"{host} documented hosting" if host else ""]
        bits = [b for b in bits if b]
        if bits:
            sub = (f"Between them, {n_ties} provider links, of which {_join_names(bits)}. A link that is both ownership and hosting is counted in each. "
                   f"These are different kinds of dependence, so open a single repository to see which is which.")
    elif top and len(top[1]["repos"]) >= 2:
        title = f"{chainmod.co(top[0])} sits behind {len(top[1]['providers'])} providers across {len(top[1]['repos'])} of your {total} repositories."
    elif top:
        title = f"{total} repositor{'ies' if total != 1 else 'y'} read. No single company stands behind more than one of them."
    else:
        title = "Nothing in this folder points at a provider the snapshot can follow."
    lede = sub or ("This is the estate view: every repository read the same way, then joined. "
                   "Where one company appears under many of them, that is concentration you would not see from any single repository.")

    def bars(rows, count, label, cap):
        out = []
        for key, val in rows[:cap]:
            k = count(val)
            out.append(f'<div class="row"><span>{_e(label(key))}</span><div class="bar2"><i style="width:{round(100 * k / total)}%"></i></div>'
                       f'<span class="num">{k} of {total}</span></div>')
        return '<div class="est">' + "".join(out) + "</div>"

    comp = bars(est["companies"], lambda v: len(v["repos"]), chainmod.co, 8)
    vend = bars(est["vendors"], len, lambda k: k, 8)
    jur = bars(est["jurs"], len, jur_label, 6)
    cards = []
    for r in sorted(repos, key=lambda r: (r.name.lower())):
        dims = []
        for d in r.fp.dimensions:
            if d.score is None:
                dims.append(f'<div class="ns">{_e(d.label)}<b>not scorable</b></div>')
            else:
                dims.append(f'<div>{_e(d.label)}<b>{d.score}</b></div>')
        cards.append(f'<div class="rp"><h3>{_e(r.name)}</h3><p>{_e(r.headline)}</p>'
                     f'<p>{len(r.providers)} provider{"s" if len(r.providers) != 1 else ""}: {_e(", ".join(r.providers))}. {_e(r.chain.lead)}</p>'
                     f'<div class="mini">{"".join(dims)}</div></div>')
    shown = flow(repos, est, big)
    body = (f'<div class="wrap"><div class="bar"><span><b>sovereign.map</b> &nbsp; estate view, {_e(os.path.basename(os.path.abspath(root)))}</span>'
            f'<span>{total} repositories, as of {_e(as_of)}</span></div>'
            f'<div class="kicker">Estate briefing{" &middot; invented sample apps, not real companies" if any(r.sample for r in repos) else ""}</div><h1>{_e(title)}</h1><p class="lede">{_e(lede)}</p>'
            + (f'<div class="flowbox">{shown}</div><p class="chain-note">A ribbon is wider the more of a repository\'s providers lead back to that company. Hover a repository or a company to follow its ribbons. '
               f'Ribbons join repositories to companies, not to data volume.</p>' if shown else "")
            + f'<h2>Companies behind your estate</h2>{comp}'
            f'<h2>Providers you use most</h2>{vend}'
            f'<h2>Where those companies are incorporated</h2>{jur}'
            f'<p class="read">Incorporation says where a company is based. It does not say where your data is processed or which law governs it.</p>'
            f'<h2>Repository by repository</h2><div class="repos">{"".join(cards)}</div>'
            f'<div class="sig"><b>sovereign.map</b> by AndMaverick. Read only: every repository was read as text and nothing left this machine.<br>'
            f'{_e(snapshot_line)}<br>Scores are the Sovereignty Fingerprint, method {_e(repos[0].fp.version)}. A bar counts repositories, not volume of data. '
            f'This records ties, not what any law requires.</div></div>')
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>sovereign.map estate view</title><style>{BASE}{chainmod.CSS}{CSS}</style></head><body>{body}</body></html>")
