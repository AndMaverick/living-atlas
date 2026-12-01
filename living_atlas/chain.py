"""What a repository's stack stands on: the providers it calls, the companies behind them, the jurisdictions those companies answer to.

Everything drawn here is a claim in the signed snapshot. A provider the snapshot cannot say anything about is drawn as a
hollow node joined to a dashed "nothing documented" node, never guessed. Every label is escaped. The only script is a
fixed string that lights the connected lines when a node is hovered or focused; the picture is complete without it.
"""
from __future__ import annotations

import html
from dataclasses import dataclass

from .exposure import Exposure, jur_label, org_label

MISSING = "none"           # id of the node that holds providers the snapshot cannot back
NO_HOME = "nohome"         # id of the node that holds companies whose domicile is not documented

CSS = """
.chainbox{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:6px 8px 4px}
.chain svg{overflow:visible}
.chain .edge{fill:none;stroke-width:2.2;stroke-linecap:round;opacity:.62;transition:opacity .18s,stroke-width .18s;
stroke-dasharray:1;stroke-dashoffset:1;animation:trace 1.1s ease-out .3s forwards}
.chain .edge.owned{stroke:var(--cross)}.chain .edge.hosted{stroke:var(--stay)}.chain .edge.both{stroke:var(--home)}
.chain .edge.home{stroke:var(--fog)}.chain .edge.gap{stroke:var(--fog);stroke-dasharray:5 6;stroke-dashoffset:0;animation:none;opacity:.5}
@keyframes trace{to{stroke-dashoffset:0}}
.chain .node rect{fill:#0c1219;stroke:var(--line);stroke-width:1.2;transition:stroke .18s,fill .18s}
.chain .node.gap rect{stroke-dasharray:4 5;fill:transparent}
.chain .node text{fill:var(--text);font:600 13.5px ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.chain .node text.sub{fill:var(--dim);font-weight:450;font-size:11.5px}
.chain .node{cursor:default;outline:none}
.chain .node:hover rect,.chain .node:focus rect{stroke:var(--home);fill:#131c27}
.chain .col{fill:var(--dim);font:600 11px ui-sans-serif,system-ui,sans-serif;letter-spacing:.14em;text-transform:uppercase}
.chain.dim .edge,.chain.dim .node{opacity:.14}
.chain.dim .edge.on{opacity:1;stroke-width:3.4}.chain.dim .node.on{opacity:1}
.chain-note{color:var(--dim);font-size:13px;margin:8px 4px 10px}
.chain-lead{font-size:19px;line-height:1.4;margin:0 0 12px;max-width:60ch;color:var(--text)}
.chain-lead b{font-weight:650}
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
    reach: str           # where the stack answers to, against where the repository places things


def _e(x) -> str:
    return html.escape(str(x), quote=True)


def _short(text: str, n: int = 27) -> str:
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def build(exp: Exposure, atlas, as_of: str) -> Chain:
    homes: dict = {}
    for c in atlas.true_at(as_of, predicate="domiciled_in"):
        homes.setdefault(c.subject, c.object.split(":", 1)[1])
    edges: dict = {}
    for v in exp.vendors:
        for p in v.parents:
            k = edges.setdefault((v.name, p), [set(), []])
            k[0].add("is" if p == v.org else "owned")
        for h in v.hosts:
            for p in h.parents or (h.org,):
                k = edges.setdefault((v.name, p), [set(), []])
                k[0].add("hosted")
                if org_label(h.org) not in k[1]:
                    k[1].append(org_label(h.org))
    backed = {name for name, _ in edges}
    undocumented = tuple(sorted(set(exp.undocumented) | set(exp.unknown) | {v.name for v in exp.vendors if v.name not in backed}))
    deg: dict = {}
    for (_, p) in edges:
        deg[p] = deg.get(p, 0) + 1
    parents = tuple(sorted(deg, key=lambda p: (-deg[p], org_label(p))))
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
    lead = ""
    if parents:
        top = parents[0]
        if deg[top] >= 2:
            lead = f"{org_label(top)} stands behind {deg[top]} of your {total} providers."
        else:
            lead = f"Your {total} provider{'s' if total != 1 else ''} lead back to {len(parents)} compan{'ies' if len(parents) != 1 else 'y'}, none shared."
    reach = ""
    if jurs:
        names = [jur_label(j) for j in jurs]
        if len(jurs) == 1:
            reach = f"Everything the snapshot can trace answers to {names[0]}."
        else:
            reach = f"What the snapshot can trace answers to {len(jurs)} jurisdictions: {', '.join(names[:-1])} and {names[-1]}."
        if exp.placed and exp.outside:
            reach += f" Your repository places nothing in {', '.join(jur_label(j) for j in exp.outside)}."
    return Chain(providers, parents, jurs, to_parent, to_jur, undocumented, homeless, lead, reach)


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


def svg(ch: Chain) -> str:
    if not ch.providers:
        return ""
    pitch, nh, W = 58, 42, 1000
    xs = (0, 390, 780)
    nw = 220
    rows = max(len(ch.providers), len(ch.parents) + (1 if ch.undocumented else 0), len(ch.jurs) + (1 if ch.homeless else 0), 1)
    H = rows * pitch + 46

    def ys(n: int) -> list:
        top = 38 + (rows - n) * pitch / 2
        return [top + i * pitch for i in range(n)]

    py = dict(zip([p[0] for p in ch.providers], ys(len(ch.providers))))
    qlist = list(ch.parents) + ([MISSING] if ch.undocumented else [])
    qy = dict(zip(qlist, ys(len(qlist))))
    jlist = list(ch.jurs) + ([NO_HOME] if ch.homeless else [])
    jy = dict(zip(jlist, ys(len(jlist))))
    lit = _lit(ch)
    pid = {n: f"p{i}" for i, (n, _, _) in enumerate(ch.providers)}
    qid = {p: f"q{i}" for i, p in enumerate(ch.parents)}
    jid = {j: f"j{i}" for i, j in enumerate(ch.jurs)}
    deg: dict = {}
    for _, p, _, _ in ch.to_parent:
        deg[p] = deg.get(p, 0) + 1
    total = len(ch.providers)

    def curve(x1, y1, x2, y2):
        mx = (x1 + x2) / 2
        return f"M{x1:.0f} {y1:.0f} C{mx:.0f} {y1:.0f} {mx:.0f} {y2:.0f} {x2:.0f} {y2:.0f}"

    edges, nodes = [], []
    for n, p, kinds, via in ch.to_parent:
        cls = "both" if len(kinds) > 1 else ("hosted" if kinds[0] == "hosted" else "owned" if kinds[0] == "owned" else "owned")
        what = []
        if "owned" in kinds:
            what.append(f"{n} is owned by {org_label(p)}")
        if "is" in kinds:
            what.append(f"{n} is {org_label(p)}")
        if "hosted" in kinds:
            what.append(f"{n} runs on {', '.join(via)}, part of {org_label(p)}" if via and via != (org_label(p),) else f"{n} runs on {org_label(p)}")
        edges.append(f'<path class="edge {cls}" pathLength="1" d="{curve(xs[0] + nw, py[n] + nh / 2, xs[1], qy[p] + nh / 2)}" '
                     f'data-k="{_e(_keys(lit, pid[n], qid[p]))}"><title>{_e("; ".join(what))}</title></path>')
    for n, _, doc in ch.providers:
        if not doc:
            edges.append(f'<path class="edge gap" pathLength="1" d="{curve(xs[0] + nw, py[n] + nh / 2, xs[1], qy[MISSING] + nh / 2)}">'
                         f'<title>{_e(n)}: nothing is documented to the evidence standard yet</title></path>')
    for p, j in ch.to_jur:
        edges.append(f'<path class="edge home" pathLength="1" d="{curve(xs[1] + nw, qy[p] + nh / 2, xs[2], jy[j] + nh / 2)}" '
                     f'data-k="{_e(_keys(lit, qid[p], jid[j]))}"><title>{_e(org_label(p))} is domiciled in {_e(jur_label(j))}</title></path>')
    for p in ch.homeless:
        edges.append(f'<path class="edge gap" pathLength="1" d="{curve(xs[1] + nw, qy[p] + nh / 2, xs[2], jy[NO_HOME] + nh / 2)}">'
                     f'<title>{_e(org_label(p))}: domicile not documented</title></path>')

    def node(i, x, y, title, sub, gap=False):
        lines = [f'<text x="{x + 14}" y="{y + (18 if sub else 26):.0f}">{_e(_short(title))}</text>']
        if sub:
            lines.append(f'<text class="sub" x="{x + 14}" y="{y + 33:.0f}">{_e(sub)}</text>')
        keys = " ".join(sorted(k for k, members in lit.items() if i in members)) or i
        return (f'<g class="node{" gap" if gap else ""}" data-id="{i}" data-k="{_e(keys)}" tabindex="0">'
                f'<rect x="{x}" y="{y:.0f}" width="{nw}" height="{nh}" rx="9"/>{"".join(lines)}<title>{_e(title)}</title></g>')

    for n, _, doc in ch.providers:
        nodes.append(node(pid[n], xs[0], py[n], n, "" if doc else "nothing documented yet", gap=not doc))
    for p in ch.parents:
        sub = f"behind {deg[p]} of {total}" if deg[p] > 1 else "behind 1"
        nodes.append(node(qid[p], xs[1], qy[p], org_label(p), sub))
    if ch.undocumented:
        nodes.append(node("none", xs[1], qy[MISSING], "Nothing documented", f"{len(ch.undocumented)} provider{'s' if len(ch.undocumented) != 1 else ''}", gap=True))
    for j in ch.jurs:
        k = sum(1 for p, jj in ch.to_jur if jj == j)
        nodes.append(node(jid[j], xs[2], jy[j], jur_label(j), f"{k} compan{'ies' if k != 1 else 'y'} domiciled here"))
    if ch.homeless:
        nodes.append(node("nohome", xs[2], jy[NO_HOME], "Domicile not documented", f"{len(ch.homeless)} compan{'ies' if len(ch.homeless) != 1 else 'y'}", gap=True))
    cols = (f'<text class="col" x="{xs[0]}" y="16">Your providers</text><text class="col" x="{xs[1]}" y="16">The company behind them</text>'
            f'<text class="col" x="{xs[2]}" y="16">Where it answers</text>')
    return (f'<svg id="chain" class="chain" viewBox="0 0 {W} {H}" role="img" aria-label="{_e(ch.lead or "Providers, the companies behind them and their jurisdictions")}">'
            f'{cols}{"".join(edges)}{"".join(nodes)}</svg>')


def section(ch: Chain) -> str:
    """The report section. Empty when there is nothing to draw."""
    body = svg(ch)
    if not body:
        return ""
    lead = f'<p class="chain-lead"><b>{_e(ch.lead)}</b> {_e(ch.reach)}</p>' if (ch.lead or ch.reach) else ""
    return (f'<h2>What your stack stands on</h2>{lead}<div class="chainbox">{body}</div>'
            f'<p class="chain-note">Hover or tab to a name to follow its thread. Amber lines are ownership, teal lines are hosting, white lines are both. '
            f'Dashed lines mean the snapshot has no documented answer, which is not the same as no answer. Each line is a sourced claim; this records ties, not what any law requires.</p>'
            f"<script>{SCRIPT}</script>")
