"""What a repository's stack stands on: the providers it calls, the companies they lead back to, where those companies are incorporated.

Everything drawn here is a claim in the signed snapshot. A provider the snapshot cannot say anything about is drawn as a
hollow mark joined to a dashed "nothing documented" mark, never guessed. Ownership, a minority stake and hosting are
different ties and are drawn differently. Every label is escaped. The only script is a fixed string that lights the
connected lines when a name is hovered or focused; the picture is complete without it.
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass

from .exposure import Exposure, jur_label, org_label

MISSING = "none"           # id of the node that holds providers the snapshot cannot back
NO_HOME = "nohome"         # id of the node that holds companies whose domicile is not documented

CSS = """
.chainbox{background:radial-gradient(900px 340px at 52% 0%,#1a1030 0%,transparent 70%),linear-gradient(180deg,#0d0a15,#09070f);
border:1px solid var(--rule);border-radius:16px;padding:8px 10px 6px;box-shadow:inset 0 1px 0 rgba(232,201,135,.12),0 30px 60px -30px #000}
.chain{overflow:visible}
.chain .edge{fill:none;stroke-width:2.2;stroke-linecap:round;opacity:.8;transition:opacity .18s,stroke-width .18s;
stroke-dasharray:1;stroke-dashoffset:1;animation:trace 1.2s cubic-bezier(.3,.6,.2,1) .25s forwards;mix-blend-mode:screen}
.chain .edge.owned{stroke:var(--gold)}.chain .edge.hosted{stroke:var(--crimson)}.chain .edge.both{stroke:#fff3d9}
.chain .edge.stake,.chain .edge.part{stroke-dasharray:1.5 6;stroke-dashoffset:0;animation:none;stroke-width:2.6}
.chain .edge.stake{stroke:var(--gold)}.chain .edge.part{stroke:var(--crimson)}
.chain .edge.home{stroke:#d9d0e8;stroke-width:1.1;opacity:.5}
.chain .edge.gap{stroke:var(--violet);stroke-dasharray:4 7;stroke-dashoffset:0;animation:none;opacity:.6;stroke-width:1.6}
@keyframes trace{to{stroke-dashoffset:0}}
.chain .lbl{fill:var(--text);font:500 15.5px var(--serif);paint-order:stroke;stroke:#09070f;stroke-width:4px;stroke-linejoin:round}
.chain .sub{fill:var(--dim);font:500 10.5px var(--sans);letter-spacing:.14em;text-transform:uppercase}
.chain .num{fill:#1c1305;font:700 14px var(--serif);text-anchor:middle}
.chain .dot{fill:var(--gold);stroke:#fff3d9;stroke-width:1}
.chain .node.gap .dot{fill:#09070f;stroke:var(--violet);stroke-dasharray:2 3}
.chain .node.gap .lbl{fill:var(--dim);font-style:italic}
.chain .ring{fill:none;stroke:#d9d0e8;stroke-width:1.4}
.chain .node{cursor:default;outline:none;transition:opacity .18s}
.chain .node:hover .lbl,.chain .node:focus .lbl{fill:var(--gold)}
.chain .col{fill:var(--gold);opacity:.8;font:600 10.5px var(--sans);letter-spacing:.24em;text-transform:uppercase}
.chain.dim .edge,.chain.dim .node{opacity:.12}
.chain.dim .edge.on{opacity:1;stroke-width:3.6}.chain.dim .node.on{opacity:1}
.chain-note{color:var(--dim);font-size:13px;margin:10px 4px 10px;max-width:90ch}
.chain-lead{font:400 clamp(19px,2.6vw,25px)/1.38 var(--serif);margin:0 0 14px;max-width:62ch;color:var(--text)}
.chain-lead b{font-weight:500;color:var(--gold)}
@media (prefers-reduced-motion:reduce){.chain .edge{animation:none;stroke-dashoffset:0}}
"""

SCRIPT = (
    "(function(){var s=document.getElementById('chain');if(!s)return;"
    "function on(i){s.classList.add('dim');s.querySelectorAll('[data-k]').forEach(function(e){"
    "if((' '+e.getAttribute('data-k')+' ').indexOf(' '+i+' ')>-1)e.classList.add('on')})}"
    "function off(){s.classList.remove('dim');s.querySelectorAll('.on').forEach(function(e){e.classList.remove('on')})}"
    "s.querySelectorAll('.node').forEach(function(n){var i=n.getAttribute('data-id');"
    "n.addEventListener('mouseenter',function(){on(i)});n.addEventListener('mouseleave',off);"
    "n.addEventListener('focus',function(){on(i)});n.addEventListener('blur',off)})})();"
)


@dataclass(frozen=True)
class Chain:
    providers: tuple     # (name, org or "", documented)
    parents: tuple       # org ids, most providers first
    jurs: tuple          # jurisdiction codes
    to_parent: tuple     # (provider name, parent org, kinds, via names)
    to_jur: tuple        # (parent org, jurisdiction code)
    undocumented: tuple  # provider names the snapshot cannot back
    homeless: tuple      # parent orgs whose domicile is not documented
    lead: str            # one plain sentence worth reading first
    reach: str           # where those companies are incorporated, against where the repository places things
    shares: tuple = ()   # (provider, company, percent) for stakes below half
    short: str = ""     # the discovery as a sentence without its explanation
    nature: str = ""    # what the company is to each provider: owner, minority holder, host


_LEGAL = re.compile(r"(?:,?\s+(?:Inc\.?|Corporation|Corp\.?|LLC|L\.L\.C\.|Limited|Ltd\.?|Private|GmbH|B\.V\.|PLC|Co\.))+$")


def co(org: str) -> str:
    """A company as people say it: the legal ending and a trailing .com come off, nothing else changes."""
    name = org_label(org)
    short = _LEGAL.sub("", name).strip()
    short = re.sub(r"\.com$", "", short)
    return short or name


def _e(x) -> str:
    return html.escape(str(x), quote=True)


def _short(text: str, n: int = 27) -> str:
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def _join(items) -> str:
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def build(exp: Exposure, atlas, as_of: str) -> Chain:
    homes: dict = {}
    for c in atlas.true_at(as_of, predicate="domiciled_in"):
        homes.setdefault(c.subject, c.object.split(":", 1)[1])
    edges: dict = {}
    shares: dict = {}
    for v in exp.vendors:
        stake = {o: sh for o, sh, _ in v.stakes}
        for p in v.parents:
            k = edges.setdefault((v.name, p), [set(), []])
            sh = stake.get(p)
            if p == v.org:
                k[0].add("is")
            elif sh is not None and sh < 0.5:
                k[0].add("stake")
                shares[(v.name, p)] = round(sh * 100)
            else:
                k[0].add("owned")
        for h in v.hosts:
            for p in h.parents or (h.org,):
                k = edges.setdefault((v.name, p), [set(), []])
                k[0].add("hosted_part" if h.coverage == "partial" else "hosted")
                if co(h.org) not in k[1]:
                    k[1].append(co(h.org))
    backed = {name for name, _ in edges}
    undocumented = tuple(sorted(set(exp.undocumented) | set(exp.unknown) | {v.name for v in exp.vendors if v.name not in backed}))
    deg: dict = {}
    for (_, p) in edges:
        deg[p] = deg.get(p, 0) + 1
    parents = tuple(sorted(deg, key=lambda p: (-deg[p], co(p))))
    to_jur = tuple((p, homes[p]) for p in parents if p in homes)
    homeless = tuple(p for p in parents if p not in homes)
    jdeg: dict = {}
    for parent, j in to_jur:
        jdeg[j] = jdeg.get(j, 0) + deg[parent]
    jurs = tuple(sorted(jdeg, key=lambda j: (-jdeg[j], jur_label(j))))
    first = {}
    for name in (v.name for v in exp.vendors):
        idx = [parents.index(p) for (n, p) in edges if n == name]
        first[name] = min(idx) if idx else 999
    docs = sorted((v.name for v in exp.vendors if v.name in backed), key=lambda n: (first[n], n))
    providers = tuple((n, "", True) for n in docs) + tuple((n, "", False) for n in undocumented)
    to_parent = tuple((n, p, tuple(sorted(k[0])), tuple(k[1])) for (n, p), k in sorted(edges.items()))
    total = len(providers)
    lead = short = nature = ""
    if parents:
        top = parents[0]
        if deg[top] >= 2:
            short = f"{co(top)} reaches into {deg[top]} of your {total} providers"
            nature = _nature(top, to_parent, shares)
            lead = f"{short}: {nature}."
        else:
            short = f"Your {total} provider{'s' if total != 1 else ''} lead back to {len(parents)} compan{'ies' if len(parents) != 1 else 'y'}, none shared"
            lead = short + "."
    reach = ""
    if jurs:
        names = [jur_label(j) for j in jurs]
        if len(jurs) == 1:
            reach = f"Every company the snapshot can trace is incorporated in {names[0]}."
        else:
            reach = f"The companies the snapshot can trace are incorporated in {len(jurs)} jurisdictions: {', '.join(names[:-1])} and {names[-1]}."
        reach += " That is where they are based, not where your data is processed or which law governs it."
        if exp.placed and exp.outside:
            reach += f" Your repository places nothing in {', '.join(jur_label(j) for j in exp.outside)}."
    return Chain(providers, parents, jurs, to_parent, to_jur, undocumented, homeless, lead, reach, tuple(sorted((n, p, pct) for (n, p), pct in shares.items())), short, nature)


def _nature(top: str, to_parent: tuple, shares: dict) -> str:
    """What the company is to each provider, in words that keep ownership, a minority stake and hosting apart."""
    own, stake, selfs, host, part = [], [], [], [], []
    for n, p, kinds, via in to_parent:
        if p != top:
            continue
        if "owned" in kinds:
            own.append(n)
        if "stake" in kinds:
            stake.append(f"about {shares[(n, p)]}% of {n}")
        if "is" in kinds:
            selfs.append(n)
        if "hosted" in kinds:
            host.append(n)
        if "hosted_part" in kinds:
            part.append(n)
    bits = []
    if own:
        bits.append(f"it owns {_join(own)}")
    if selfs:
        bits.append(f"it is {_join(selfs)}")
    if stake:
        bits.append(f"it holds {_join(stake)}")
    if host:
        bits.append(f"it is one of the documented hosts of {_join(host)}")
    if part:
        bits.append(f"it hosts part of {_join(part)}")
    return "; ".join(bits) if len(bits) > 1 else (bits[0] if bits else "see the lines")


def _lit(ch: Chain) -> dict:
    """node id -> the node ids and edge ids that light up when it is hovered."""
    pid = {n: f"p{i}" for i, (n, _, _) in enumerate(ch.providers)}
    qid = {p: f"q{i}" for i, p in enumerate(ch.parents)}
    jid = {j: f"j{i}" for i, j in enumerate(ch.jurs)}
    up: dict = {}      # provider -> parents
    down: dict = {}    # parent -> providers
    for n, p, _, _ in ch.to_parent:
        up.setdefault(n, set()).add(p)
        down.setdefault(p, set()).add(n)
    jur_of = {p: j for p, j in ch.to_jur}
    parents_of_j: dict = {}
    for p, j in ch.to_jur:
        parents_of_j.setdefault(j, set()).add(p)
    lit: dict = {}
    for n in pid:
        ps = up.get(n, set())
        lit[pid[n]] = {pid[n]} | {qid[p] for p in ps} | {jid[jur_of[p]] for p in ps if p in jur_of}
    for p in qid:
        lit[qid[p]] = {qid[p]} | {pid[n] for n in down.get(p, set()) if n in pid} | ({jid[jur_of[p]]} if p in jur_of else set())
    for j in jid:
        ps = parents_of_j.get(j, set())
        lit[jid[j]] = {jid[j]} | {qid[p] for p in ps} | {pid[n] for p in ps for n in down.get(p, set()) if n in pid}
    return lit


def _keys(lit: dict, a: str, b: str) -> str:
    return " ".join(sorted(k for k, s in lit.items() if a in s and b in s))


def degrees(ch: Chain) -> dict:
    """company -> how many of the providers lead back to it."""
    deg: dict = {}
    for _, p, _, _ in ch.to_parent:
        deg[p] = deg.get(p, 0) + 1
    return deg


def _edge_class(kinds: tuple) -> str:
    own = bool(set(kinds) & {"owned", "is"})
    stk = "stake" in kinds
    host = bool(set(kinds) & {"hosted", "hosted_part"})
    if (own or stk) and host:
        return "both"
    if own:
        return "owned"
    if stk:
        return "stake"
    return "hosted" if "hosted" in kinds else "part"


def svg(ch: Chain) -> str:
    if not ch.providers:
        return ""
    pitch, W = 70, 1040
    xp, xq, xj = 232, 545, 880
    qlist = list(ch.parents) + ([MISSING] if ch.undocumented else [])
    jlist = list(ch.jurs) + ([NO_HOME] if ch.homeless else [])
    rows = max(len(ch.providers), len(qlist), len(jlist), 1)
    H = 56 + (rows - 1) * pitch + 58

    def ys(n: int) -> list:
        top = 56 + (rows - n) * pitch / 2
        return [top + i * pitch for i in range(n)]

    py = dict(zip([p[0] for p in ch.providers], ys(len(ch.providers))))
    qy = dict(zip(qlist, ys(len(qlist))))
    jy = dict(zip(jlist, ys(len(jlist))))
    lit = _lit(ch)
    pid = {n: f"p{i}" for i, (n, _, _) in enumerate(ch.providers)}
    qid = {p: f"q{i}" for i, p in enumerate(ch.parents)}
    jid = {j: f"j{i}" for i, j in enumerate(ch.jurs)}
    deg = degrees(ch)
    total = len(ch.providers)
    radius = {p: min(24, 12 + 4 * (deg[p] - 1)) for p in ch.parents}
    radius[MISSING] = 12

    def curve(x1, y1, x2, y2):
        mx = (x1 + x2) / 2
        return f"M{x1:.0f} {y1:.0f} C{mx:.0f} {y1:.0f} {mx:.0f} {y2:.0f} {x2:.0f} {y2:.0f}"

    edges, nodes = [], []
    for n, p, kinds, via in ch.to_parent:
        cls = _edge_class(kinds)
        what = []
        pct = dict(((a, b), c) for a, b, c in ch.shares).get((n, p))
        if "owned" in kinds:
            what.append(f"{n} is owned by {co(p)}")
        if "is" in kinds:
            what.append(f"{n} is {co(p)}")
        if "stake" in kinds:
            what.append(f"{co(p)} holds about {pct}% of {n}, a minority stake")
        if "hosted" in kinds:
            what.append(f"{n} runs on {', '.join(via)}, part of {co(p)}" if via and via != (co(p),) else f"{n} runs on {co(p)}")
        if "hosted_part" in kinds:
            what.append(f"part of {n} runs on {', '.join(via)}, part of {co(p)}" if via and via != (co(p),) else f"part of {n} runs on {co(p)}")
        pl = "" if cls in ("stake", "part") else ' pathLength="1"'
        edges.append(f'<path class="edge {cls}"{pl} filter="url(#cg-glow)" d="{curve(xp + 8, py[n], xq - radius[p], qy[p])}" '
                     f'data-k="{_e(_keys(lit, pid[n], qid[p]))}"><title>{_e("; ".join(what))}</title></path>')
    for n, _, doc in ch.providers:
        if not doc:
            edges.append(f'<path class="edge gap" d="{curve(xp + 8, py[n], xq - radius[MISSING], qy[MISSING])}">'
                         f'<title>{_e(n)}: nothing is documented to the evidence standard yet</title></path>')
    for p, j in ch.to_jur:
        edges.append(f'<path class="edge home" pathLength="1" d="{curve(xq + radius[p], qy[p], xj - 13, jy[j])}" '
                     f'data-k="{_e(_keys(lit, qid[p], jid[j]))}"><title>{_e(co(p))} is incorporated in {_e(jur_label(j))}</title></path>')
    for p in ch.homeless:
        edges.append(f'<path class="edge gap" d="{curve(xq + radius[p], qy[p], xj - 13, jy[NO_HOME])}">'
                     f'<title>{_e(co(p))}: place of incorporation not documented</title></path>')

    def keys_of(i):
        return " ".join(sorted(k for k, members in lit.items() if i in members)) or i

    for n, _, doc in ch.providers:
        i, y = pid[n], py[n]
        sub = "" if doc else f'<text class="sub" x="{xp - 18}" y="{y + 17:.0f}" text-anchor="end">nothing documented</text>'
        nodes.append(f'<g class="node{"" if doc else " gap"}" data-id="{i}" data-k="{_e(keys_of(i))}" tabindex="0">'
                     f'<rect x="0" y="{y - 30:.0f}" width="{xp + 14}" height="60" fill="transparent"/>'
                     f'<circle class="dot" cx="{xp}" cy="{y:.0f}" r="6"/>'
                     f'<text class="lbl" x="{xp - 18}" y="{y + (0 if doc else -2) + 5:.0f}" text-anchor="end">{_e(_short(n, 26))}</text>{sub}<title>{_e(n)}</title></g>')
    for p in ch.parents:
        i, y, r = qid[p], qy[p], radius[p]
        nodes.append(f'<g class="node" data-id="{i}" data-k="{_e(keys_of(i))}" tabindex="0">'
                     f'<rect x="{xq - 70}" y="{y - 32:.0f}" width="140" height="64" fill="transparent"/>'
                     f'<circle cx="{xq}" cy="{y:.0f}" r="{r + 12}" fill="url(#cg-halo)"/>'
                     f'<circle cx="{xq}" cy="{y:.0f}" r="{r}" fill="url(#cg-sun)"/>'
                     f'<text class="num" x="{xq}" y="{y + 5:.0f}">{deg[p]}</text>'
                     f'<text class="lbl" x="{xq}" y="{y + r + 17:.0f}" text-anchor="middle">{_e(_short(co(p), 22))}</text>'
                     f'<title>{_e(co(p))}: reaches into {deg[p]} of {total} providers</title></g>')
    if ch.undocumented:
        y = qy[MISSING]
        nodes.append(f'<g class="node gap" data-id="none" data-k="none" tabindex="0"><rect x="{xq - 70}" y="{y - 30:.0f}" width="140" height="60" fill="transparent"/>'
                     f'<circle class="dot" cx="{xq}" cy="{y:.0f}" r="12"/><text class="lbl" x="{xq}" y="{y + 31:.0f}" text-anchor="middle">Nothing documented</text>'
                     f'<title>{len(ch.undocumented)} provider{"s" if len(ch.undocumented) != 1 else ""} the snapshot cannot back yet</title></g>')
    for j in ch.jurs:
        k = sum(1 for p, jj in ch.to_jur if jj == j)
        y = jy[j]
        nodes.append(f'<g class="node" data-id="{jid[j]}" data-k="{_e(keys_of(jid[j]))}" tabindex="0">'
                     f'<rect x="{xj - 20}" y="{y - 30:.0f}" width="160" height="60" fill="transparent"/>'
                     f'<circle class="ring" cx="{xj}" cy="{y:.0f}" r="12"/><circle cx="{xj}" cy="{y:.0f}" r="3.6" fill="#fff3d9"/>'
                     f'<text class="lbl" x="{xj + 22}" y="{y + 1:.0f}">{_e(_short(jur_label(j), 17))}</text>'
                     f'<text class="sub" x="{xj + 22}" y="{y + 17:.0f}">{k} compan{"ies" if k != 1 else "y"}</text>'
                     f'<title>{_e(jur_label(j))}: {k} compan{"ies" if k != 1 else "y"} incorporated here</title></g>')
    if ch.homeless:
        y = jy[NO_HOME]
        nodes.append(f'<g class="node gap" data-id="nohome" data-k="nohome" tabindex="0"><rect x="{xj - 20}" y="{y - 30:.0f}" width="160" height="60" fill="transparent"/>'
                     f'<circle class="dot" cx="{xj}" cy="{y:.0f}" r="10"/>'
                     f'<text class="lbl" x="{xj + 22}" y="{y + 1:.0f}">Not documented</text>'
                     f'<text class="sub" x="{xj + 22}" y="{y + 17:.0f}">{len(ch.homeless)} compan{"ies" if len(ch.homeless) != 1 else "y"}</text>'
                     f'<title>Place of incorporation not documented</title></g>')
    cols = (f'<text class="col" x="{xp}" y="20" text-anchor="end">Your providers</text>'
            f'<text class="col" x="{xq}" y="20" text-anchor="middle">Who they lead back to</text>'
            f'<text class="col" x="{xj - 12}" y="20">Incorporated in</text>')
    defs = (f'<defs><filter id="cg-glow" filterUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><feGaussianBlur in="SourceGraphic" stdDeviation="3.4" result="b"/>'
            f'<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            f'<radialGradient id="cg-sun" cx=".38" cy=".34" r=".75"><stop offset="0" stop-color="#fffaf0"/><stop offset=".45" stop-color="#e8c987"/><stop offset="1" stop-color="#8c6a2c"/></radialGradient>'
            f'<radialGradient id="cg-halo"><stop offset=".45" stop-color="#e8c987" stop-opacity=".34"/><stop offset="1" stop-color="#e8c987" stop-opacity="0"/></radialGradient></defs>')
    return (f'<svg id="chain" class="chain" viewBox="0 0 {W} {H}" role="img" aria-label="{_e(ch.lead or "Providers, the companies they lead back to and where those companies are incorporated")}">'
            f'{defs}{cols}{"".join(edges)}{"".join(nodes)}</svg>')


def section(ch: Chain) -> str:
    """The report section. Empty when there is nothing to draw."""
    body = svg(ch)
    if not body:
        return ""
    lead = f'<p class="chain-lead"><b>{_e(ch.lead)}</b> {_e(ch.reach)}</p>' if (ch.lead or ch.reach) else ""
    return (f'<h2>What your stack stands on</h2>{lead}<div class="chainbox">{body}</div>'
            f'<p class="chain-note">Hover or tab to a name to follow its thread. Gold lines are ownership, and dotted gold is a minority stake. Crimson lines are documented hosting, '
            f'and dotted crimson is part of a service. Pale lines are both. Violet dashes mean the snapshot has no documented answer, which is not the same as no answer. '
            f'The number inside a company is how many of your providers lead back to it. Data processors are not drawn here; the dossiers list them. '
            f'Each line is a sourced claim and records a tie, not what any law requires.</p>'
            f"<script>{SCRIPT}</script>")
