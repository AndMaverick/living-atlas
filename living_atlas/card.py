"""The Sovereignty Card: one 1200 by 630 image of a repository, drawn as an intelligence brief and made to be shared.

Plain SVG, no fonts to fetch, no scripts, no links. The centre of the card is the discovery: the company that reaches
into the most of the repository's providers, with those providers around it and the kind of tie drawn on each line.
Below it, five meters say what each score measures and show the evidence behind it. A dimension the snapshot cannot
score is an open dashed meter marked "not scorable", never a zero. The card names the snapshot it was drawn from.
"""
from __future__ import annotations

import html
import math
import re

from .chain import _LEGAL, co, degrees, _edge_class

INK, LINE, DIM, TEXT = "#07060b", "#2a2340", "#a79fb8", "#f4ecdc"
GOLD, CRIMSON, VIOLET, PALE = "#e8c987", "#ff3b66", "#9b7bff", "#fff3d9"
SERIF = "'Iowan Old Style','Palatino Linotype',Palatino,'Book Antiqua',Georgia,serif"
SANS = "ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
EDGE = {"owned": GOLD, "stake": GOLD, "hosted": CRIMSON, "part": CRIMSON, "both": PALE}
SHORT = {"geographic": "Geography", "ownership": "Ownership", "infrastructure": "Infrastructure", "jurisdictions": "Jurisdictions", "flows": "Data flow"}


def _e(x) -> str:
    return html.escape(str(x), quote=True)


def _wrap(text: str, width: int, lines: int) -> list:
    words, out, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) > width and cur:
            out.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1].rstrip(" .,;:") + "…"
    return out


def _trim(text: str, n: int) -> str:
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def phrase(d) -> str:
    """What stands behind a meter, in a few words, taken from the arithmetic the fingerprint already carries."""
    if d.score is None:
        return "not scorable"
    w = d.why
    if d.key == "geographic":
        m = re.match(r"(\d+) of (\d+)", w)
        if m:
            return f"{m.group(1)} of {m.group(2)} say where they run"
    if d.key == "ownership":
        m = re.match(r"of (\d+) providers? with researched ownership, (\d+)", w)
        if m:
            return f"{m.group(2)} of {m.group(1)} have named owners"
    if d.key == "infrastructure":
        m = re.match(r"(\d+) of (\d+) providers with known infrastructure rest on (.+)", w)
        if m:
            return f"{m.group(1)} of {m.group(2)} rest on {re.sub(r'[.]com$', '', _LEGAL.sub('', m.group(3)).strip())}"
    if d.key == "jurisdictions":
        m = re.search(r"under (\d+) jurisdiction", w)
        if m:
            return ("all in 1 jurisdiction" if m.group(1) == "1" else f"spread over {m.group(1)} jurisdictions")
    if d.key == "flows":
        m = re.match(r"placed providers carry ([\d.]+) of ([\d.]+)", w)
        if m:
            return f"{m.group(1)} of {m.group(2)} weight placed"
    return w


def _orbit(cx: float, cy: float, R: float, ch, fp) -> str:
    out = []
    top = ch.parents[0] if ch is not None and ch.parents else None
    ties = {n: kinds for n, p, kinds, _ in (ch.to_parent if ch is not None else ()) if p == top}
    provs = [(n, doc) for n, _, doc in ch.providers] if ch is not None else [(n, True) for n in fp.names]
    provs.sort(key=lambda t: (t[0] not in ties, t[0]))
    extra = max(0, len(provs) - 10)
    provs = provs[:10]
    n = len(provs)
    for f in (0.42, 0.72, 1.0):
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{R * f:.0f}" fill="none" stroke="{GOLD}" stroke-opacity="{.07 + .07 * f:.2f}" stroke-width="1"/>')
    for k in range(24):
        a = 2 * math.pi * k / 24
        out.append(f'<line x1="{cx + R * 1.03 * math.cos(a):.1f}" y1="{cy + R * 1.03 * math.sin(a):.1f}" x2="{cx + R * 1.08 * math.cos(a):.1f}" y2="{cy + R * 1.08 * math.sin(a):.1f}" stroke="{GOLD}" stroke-opacity=".3"/>')
    lines, dots, labels = [], [], []
    for i, (name, doc) in enumerate(provs):
        a = -math.pi / 2 + 2 * math.pi * (i + 0.5) / max(n, 1)
        x, y = cx + R * math.cos(a), cy + R * math.sin(a)
        kinds = ties.get(name)
        if kinds:
            cls = _edge_class(tuple(kinds))
            dash = ' stroke-dasharray="1.5 6" stroke-linecap="round"' if cls in ("stake", "part") else ""
            lines.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="{EDGE[cls]}" stroke-width="{2.6 if dash else 2}"{dash} filter="url(#kc-glow)"/>')
            dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{GOLD}" stroke="{PALE}" stroke-width="1.2"/>')
            colour = TEXT
        else:
            dash = ' stroke-dasharray="2 3"' if not doc else ""
            dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{INK}" stroke="{VIOLET if not doc else DIM}" stroke-width="1.6"{dash}/>')
            colour = DIM
        c = math.cos(a)
        anchor = "middle" if abs(c) < 0.25 else ("start" if c > 0 else "end")
        lx, ly = cx + (R + 20) * c, cy + (R + 20) * math.sin(a)
        dy = 4 if abs(c) >= 0.25 else (-2 if math.sin(a) < 0 else 14)
        labels.append(f'<text x="{lx:.1f}" y="{ly + dy:.1f}" text-anchor="{anchor}" font-family="{SERIF}" font-size="15.5" fill="{colour}" '
                      f'stroke="{INK}" stroke-width="4" paint-order="stroke">{_e(_trim(name, 18))}</text>')
    out += lines
    if top:
        k = degrees(ch)[top]
        r = 30
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{r + 34}" fill="url(#kc-halo)"/><circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#kc-sun)"/>'
                   f'<text x="{cx}" y="{cy + 11}" text-anchor="middle" font-family="{SERIF}" font-size="34" font-weight="700" fill="#1c1305">{k}</text>')
    else:
        out.append(f'<circle cx="{cx}" cy="{cy}" r="26" fill="{INK}" stroke="{VIOLET}" stroke-width="2" stroke-dasharray="3 4"/>'
                   f'<text x="{cx}" y="{cy + 9}" text-anchor="middle" font-family="{SERIF}" font-size="26" font-style="italic" fill="{VIOLET}">?</text>')
    out += dots + labels
    if extra:
        out.append(f'<text x="{cx}" y="{cy + R + 52}" text-anchor="middle" font-family="{SANS}" font-size="11" letter-spacing="2" fill="{DIM}">+ {extra} MORE PROVIDERS</text>')
    return "".join(out)


CONC = ("infrastructure", "jurisdictions")


def render(repo: str, headline: str, fp, snapshot_line: str, lead: str = "", ch=None, sample: bool = False) -> str:
    dims = list(fp.dimensions)
    shared = ch is not None and bool(ch.nature) and bool(ch.parents)
    if shared:
        discovery, finding = ch.short + ".", ch.nature[0].upper() + ch.nature[1:] + "."
        owner = co(ch.parents[0]).upper()
    else:
        discovery = headline
        finding = (ch.lead if ch is not None and ch.lead else lead) or ""
        owner = "NO SHARED COMPANY" if ch is not None and ch.parents else "NOT TRACED"
    head_lines = _wrap(discovery, 24, 3)
    head = "".join(f'<text x="64" y="{196 + 58 * k}" font-family="{SERIF}" font-size="50" fill="{TEXT}">{_e(t)}</text>' for k, t in enumerate(head_lines))
    rule_y = 196 + 58 * (len(head_lines) - 1) + 30
    fl = _wrap(finding, 50, 4)
    find = "".join(f'<text x="64" y="{rule_y + 38 + 27 * k}" font-family="{SERIF}" font-size="19.5" font-style="italic" fill="{DIM}">{_e(t)}</text>' for k, t in enumerate(fl))

    cells = []
    colw = 1072 / len(dims)
    tag = "INVENTED SAMPLE, NOT A REAL COMPANY" if sample else "PRIVATE BRIEFING"
    for i, d in enumerate(dims):
        x = 64 + colw * i
        bw = colw - 34
        conc = d.key in CONC
        grad = "kc-conc" if conc else "kc-gold"
        label = (f'<text x="{x:.0f}" y="482" font-family="{SANS}" font-size="10.5" font-weight="600" letter-spacing="3" fill="{GOLD}">{_e(SHORT.get(d.key, d.label).upper())}</text>'
                 f'<text x="{x:.0f}" y="495" font-family="{SANS}" font-size="8.5" letter-spacing="2.4" fill="{VIOLET if conc else DIM}">{"CONCENTRATION" if conc else "EVIDENCE"}</text>')
        if d.score is None:
            cells.append(label + f'<text x="{x:.0f}" y="516" font-family="{SERIF}" font-size="22" font-style="italic" fill="{VIOLET}">not scorable</text>'
                         f'<rect x="{x:.0f}" y="526" width="{bw:.0f}" height="4" rx="2" fill="none" stroke="{VIOLET}" stroke-width="1" stroke-dasharray="3 3"/>'
                         f'<text x="{x:.0f}" y="550" font-family="{SANS}" font-size="12.5" fill="{DIM}">too little to compute</text>')
        else:
            cells.append(label + f'<text x="{x:.0f}" y="522" font-family="{SERIF}" font-size="32" fill="{TEXT}">{d.score}</text>'
                         f'<rect x="{x + 52:.0f}" y="512" width="{bw - 52:.0f}" height="4" rx="2" fill="{LINE}"/>'
                         f'<rect x="{x + 52:.0f}" y="512" width="{max(2, (bw - 52) * d.score / 100):.0f}" height="4" rx="2" fill="url(#{grad})"/>'
                         f'<text x="{x:.0f}" y="548" font-family="{SANS}" font-size="12.5" fill="{DIM}">{_e(_trim(phrase(d), 30))}</text>')
    pl = lambda n, one, many: f"{n} {one if n == 1 else many}"  # noqa: E731
    stats = f"{pl(fp.providers, 'provider', 'providers')}  ·  {pl(fp.ultimate_parents, 'ultimate parent', 'ultimate parents')}  ·  {pl(fp.jurisdictions, 'jurisdiction', 'jurisdictions')}"
    key = (f'<g font-family="{SANS}" font-size="10" letter-spacing="2" fill="{DIM}">'
           f'<line x1="700" y1="452" x2="722" y2="452" stroke="{GOLD}" stroke-width="2"/><text x="730" y="456">OWNERSHIP</text>'
           f'<line x1="826" y1="452" x2="848" y2="452" stroke="{CRIMSON}" stroke-width="2"/><text x="856" y="456">HOSTING</text>'
           f'<line x1="928" y1="452" x2="950" y2="452" stroke="{PALE}" stroke-width="1.5" stroke-dasharray="1.5 5" stroke-linecap="round"/><text x="958" y="456">MINORITY OR PART</text></g>')
    defs = (f'<defs><filter id="kc-glow" filterUnits="userSpaceOnUse" x="0" y="0" width="1200" height="630"><feGaussianBlur in="SourceGraphic" stdDeviation="3" result="b"/>'
            f'<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            f'<radialGradient id="kc-sun" cx=".38" cy=".34" r=".75"><stop offset="0" stop-color="#fffaf0"/><stop offset=".45" stop-color="{GOLD}"/><stop offset="1" stop-color="#8c6a2c"/></radialGradient>'
            f'<radialGradient id="kc-halo"><stop offset=".4" stop-color="{GOLD}" stop-opacity=".38"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="kc-v" cx=".78" cy=".1" r=".7"><stop offset="0" stop-color="#2a1a55"/><stop offset="1" stop-color="{INK}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="kc-c" cx=".05" cy=".95" r=".6"><stop offset="0" stop-color="#4a0f27"/><stop offset="1" stop-color="{INK}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="kc-conc" x1="0" x2="1"><stop offset="0" stop-color="{VIOLET}"/><stop offset="1" stop-color="{CRIMSON}"/></linearGradient>'
            f'<linearGradient id="kc-gold" x1="0" x2="1"><stop offset="0" stop-color="#b8975a"/><stop offset="1" stop-color="{PALE}"/></linearGradient>'
            f'<linearGradient id="kc-rule" x1="0" x2="1"><stop offset="0" stop-color="{GOLD}"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></linearGradient></defs>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" width="1200" height="630" role="img" '
            f'aria-label="Sovereignty Card for {_e(repo)}: {_e(discovery)}">{defs}'
            f'<rect width="1200" height="630" fill="{INK}"/><rect width="1200" height="630" fill="url(#kc-v)"/><rect width="1200" height="630" fill="url(#kc-c)"/>'
            f'<rect x="20" y="20" width="1160" height="590" rx="18" fill="none" stroke="{GOLD}" stroke-opacity=".38" stroke-width="1.2"/>'
            f'<rect x="28" y="28" width="1144" height="574" rx="12" fill="none" stroke="{GOLD}" stroke-opacity=".12"/>'
            f'<g transform="translate(70 70) rotate(45)"><rect x="-5" y="-5" width="10" height="10" fill="{GOLD}"/></g>'
            f'<text x="92" y="76" font-family="{SANS}" font-size="14" font-weight="600" letter-spacing="6.5" fill="{GOLD}">SOVEREIGN.MAP</text>'
            f'<text x="1136" y="76" text-anchor="end" font-family="{SANS}" font-size="11" letter-spacing="4" fill="{DIM}">{tag}  ·  {_e(fp.as_of)}</text>'
            f'<text x="64" y="118" font-family="{MONO}" font-size="16" fill="{DIM}">{_e(_trim(repo, 40))}</text>'
            f'{head}<rect x="64" y="{rule_y}" width="260" height="2" fill="url(#kc-rule)"/>{find}'
            f'<text x="915" y="112" text-anchor="middle" font-family="{SANS}" font-size="12" font-weight="600" letter-spacing="5" fill="{GOLD}">{_e(owner)}</text>'
            f'{_orbit(915, 268, 124, ch, fp)}{key}'
            f'<line x1="64" y1="466" x2="1136" y2="466" stroke="{GOLD}" stroke-opacity=".22"/>'
            f'{"".join(cells)}'
            f'<text x="64" y="574" font-family="{SERIF}" font-size="13" font-style="italic" fill="{DIM}">Meters show what this repository states and what the snapshot documents. A low meter means thin evidence or heavy concentration, not a verdict on the design.</text>'
            f'<text x="64" y="594" font-family="{SANS}" font-size="11.5" fill="{DIM}" opacity=".9">{_e(snapshot_line)}</text>'
            f'<text x="1136" y="594" text-anchor="end" font-family="{SANS}" font-size="11.5" letter-spacing="1.5" fill="{GOLD}">{_e(stats)}</text></svg>\n')
