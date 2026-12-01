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
from .exposure import build as build_exposure, jur_label, load_atlas, org_label, placed_by_vendor, placed_jurisdictions, vendors_in
from .extract import scan
from .findings import analyze
from .sovereignty import compute as compute_fingerprint, category_of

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


def read_repo(path: str, atlas, as_of: str) -> Repo:
    result = scan(path)
    report = analyze(result.evidence)
    names = vendors_in(result.evidence)
    exp = build_exposure(names, atlas, as_of, placed_jurisdictions(report), placed_by_vendor(report),
                         {v: category_of(v, result.evidence) for v in names})
    fp = compute_fingerprint(report, result.evidence, atlas, as_of)
    ch = chainmod.build(exp, atlas, as_of)
    head = report.findings[0].headline if report.findings else "Nothing in this repository points outside it."
    return Repo(os.path.basename(os.path.abspath(path)), path, result.files_scanned, head, fp, exp, ch, tuple(names))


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
    companies = sorted(by_parent.items(), key=lambda kv: (-len(kv[1]["repos"]), -len(kv[1]["providers"]), org_label(kv[0])))
    vendors = sorted(by_vendor.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    return {"companies": companies, "vendors": vendors, "jurs": sorted(jurs.items(), key=lambda kv: (-len(kv[1]), jur_label(kv[0])))}


CSS = """
.est{display:grid;gap:10px;margin:0 0 6px}
.est .row{display:grid;grid-template-columns:minmax(120px,240px) 1fr 70px;gap:12px;align-items:center;font-size:14.5px}
.est .bar2{height:12px;border-radius:7px;background:#0c1219;border:1px solid var(--line);overflow:hidden}
.est .bar2 i{display:block;height:100%;background:linear-gradient(90deg,var(--stay),#7fe3d5)}
.est .num{color:var(--dim);text-align:right;font-variant-numeric:tabular-nums}
.repos{display:grid;gap:12px}
.rp{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 18px}
.rp h3{margin:0 0 4px;font-size:17px;font-weight:620}.rp p{margin:4px 0;color:var(--dim);font-size:14.5px}
.rp .mini{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:10px 0 2px}
.rp .mini div{font-size:11px;color:var(--dim);letter-spacing:.06em;text-transform:uppercase}
.rp .mini b{display:block;font-size:20px;color:var(--text);letter-spacing:0;text-transform:none}
.rp .mini .ns b{font-size:13px;color:var(--fog);padding-top:5px}
@media (max-width:560px){.est .row{grid-template-columns:1fr 60px}.est .row .bar2{grid-column:1/3}.rp .mini{grid-template-columns:repeat(3,1fr)}}
"""


def render(repos: list, root: str, snapshot_line: str, as_of: str) -> str:
    from .render import CSS as BASE
    est = estate(repos)
    total = len(repos)
    top = est["companies"][0] if est["companies"] else None
    if top and len(top[1]["repos"]) >= 2:
        title = f"{org_label(top[0])} sits behind {len(top[1]['providers'])} providers across {len(top[1]['repos'])} of your {total} repositories."
    elif top:
        title = f"{total} repositor{'ies' if total != 1 else 'y'} read. No single company stands behind more than one of them."
    else:
        title = "Nothing in this folder points at a provider the snapshot can follow."
    lede = ("This is the estate view: every repository read the same way, then joined. "
            "Where one company appears under many of them, that is concentration you would not see from any single repository.")

    def bars(rows, count, label, cap):
        out = []
        for key, val in rows[:cap]:
            n = count(val)
            out.append(f'<div class="row"><span>{_e(label(key))}</span><div class="bar2"><i style="width:{round(100 * n / total)}%"></i></div>'
                       f'<span class="num">{n} of {total}</span></div>')
        return '<div class="est">' + "".join(out) + "</div>"

    comp = bars(est["companies"], lambda v: len(v["repos"]), org_label, 8)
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
    body = (f'<div class="wrap"><div class="bar"><span><b>sovereign.map</b> &nbsp; estate view, {_e(os.path.basename(os.path.abspath(root)))}</span>'
            f'<span>{total} repositories, as of {_e(as_of)}</span></div>'
            f'<h1>{_e(title)}</h1><p class="lede">{_e(lede)}</p>'
            f'<h2>Companies behind your estate</h2>{comp}'
            f'<h2>Providers you use most</h2>{vend}'
            f'<h2>Where the estate answers</h2>{jur}'
            f'<h2>Repository by repository</h2><div class="repos">{"".join(cards)}</div>'
            f'<div class="sig"><b>sovereign.map</b> by AndMaverick. Read only: every repository was read as text and nothing left this machine.<br>'
            f'{_e(snapshot_line)}<br>Scores are the Sovereignty Fingerprint, method {_e(repos[0].fp.version)}. A bar counts repositories, not volume of data. '
            f'This records ties, not what any law requires.</div></div>')
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>sovereign.map estate view</title><style>{BASE}{CSS}</style></head><body>{body}</body></html>")
