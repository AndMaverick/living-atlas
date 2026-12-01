"""The Sovereignty Card: one 1200 by 630 image of a repository's fingerprint, made to be shared.

Plain SVG, no fonts to fetch, no scripts, no links. It carries the snapshot it was drawn from and says the signature was
verified. A dimension the snapshot cannot score is drawn as an open mark on its axis and named "not scorable", never as zero.
"""
from __future__ import annotations

import html
import math

BG, PANEL, LINE, DIM, TEXT = "#0a0e13", "#111821", "#1f2a37", "#93a1b3", "#e8eef5"
TEAL, AMBER, VIOLET = "#4fd1c0", "#ffb347", "#9d8cf0"
FONT = 'ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif'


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


SHORT = {"geographic": "Geography", "ownership": "Ownership", "infrastructure": "Infrastructure", "jurisdictions": "Jurisdictions", "flows": "Data flow"}


def render(repo: str, headline: str, fp, snapshot_line: str, lead: str = "") -> str:
    cx, cy, R = 905, 335, 150
    dims = list(fp.dimensions)
    n = len(dims)
    ang = [-math.pi / 2 + 2 * math.pi * i / n for i in range(n)]
    pt = lambda i, r: (cx + r * math.cos(ang[i]), cy + r * math.sin(ang[i]))  # noqa: E731
    rings = "".join(
        '<polygon points="' + " ".join(f"{pt(i, R * f)[0]:.1f},{pt(i, R * f)[1]:.1f}" for i in range(n)) + f'" fill="none" stroke="{LINE}" stroke-width="1.4"/>'
        for f in (0.25, 0.5, 0.75, 1.0))
    spokes = "".join(f'<line x1="{cx}" y1="{cy}" x2="{pt(i, R)[0]:.1f}" y2="{pt(i, R)[1]:.1f}" stroke="{LINE}" stroke-width="1.4"/>' for i in range(n))
    scored = [(i, d.score) for i, d in enumerate(dims) if d.score is not None]
    poly = ""
    if len(scored) >= 3:
        # an axis that cannot be scored sits at the centre, so the shape never claims more than the numbers do
        pts = " ".join(f"{pt(i, R * (d.score or 0) / 100)[0]:.1f},{pt(i, R * (d.score or 0) / 100)[1]:.1f}" for i, d in enumerate(dims))
        poly = f'<polygon points="{pts}" fill="{TEAL}" fill-opacity=".18" stroke="{TEAL}" stroke-width="3" stroke-linejoin="round"/>'
    dots, labels = "", ""
    for i, d in enumerate(dims):
        if d.score is None:
            x, y = pt(i, 0)
            dots += f'<circle cx="{pt(i, R)[0]:.1f}" cy="{pt(i, R)[1]:.1f}" r="7" fill="{BG}" stroke="{VIOLET}" stroke-width="2.5"/>'
        else:
            x, y = pt(i, R * d.score / 100)
            dots += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{TEAL}"/>'
        lx, ly = pt(i, R + 34)
        anchor = "middle" if abs(math.cos(ang[i])) < 0.2 else ("start" if math.cos(ang[i]) > 0 else "end")
        val = "not scorable" if d.score is None else f"{d.score}/100"
        colour = VIOLET if d.score is None else TEXT
        labels += (f'<text x="{lx:.0f}" y="{ly - 4:.0f}" text-anchor="{anchor}" font-size="17" font-weight="600" fill="{TEXT}">{_e(SHORT.get(d.key, d.label))}</text>'
                   f'<text x="{lx:.0f}" y="{ly + 16:.0f}" text-anchor="{anchor}" font-size="16" fill="{colour}">{val}</text>')
    head = "".join(f'<text x="64" y="{184 + 46 * k}" font-size="38" font-weight="680" fill="{TEXT}">{_e(t)}</text>'
                   for k, t in enumerate(_wrap(headline, 22, 5)))
    lead_lines = "".join(f'<text x="64" y="{446 + 26 * k}" font-size="19" fill="{DIM}">{_e(t)}</text>' for k, t in enumerate(_wrap(lead, 40, 3))) if lead else ""
    pl = lambda n, one, many: f"{n} {one if n == 1 else many}"  # noqa: E731
    stats = f"{pl(fp.providers, 'provider', 'providers')}   {pl(fp.ultimate_parents, 'ultimate parent', 'ultimate parents')}   {pl(fp.jurisdictions, 'jurisdiction', 'jurisdictions')}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" width="1200" height="630" font-family=\'{FONT}\' role="img" '
            f'aria-label="Sovereignty Fingerprint of {_e(repo)}"><rect width="1200" height="630" fill="{BG}"/>'
            f'<rect x="24" y="24" width="1152" height="582" rx="22" fill="{PANEL}" stroke="{LINE}" stroke-width="1.5"/>'
            f'<text x="64" y="82" font-size="17" font-weight="650" letter-spacing="3.4" fill="{TEXT}">SOVEREIGN.MAP</text>'
            f'<text x="64" y="122" font-size="22" fill="{DIM}">{_e(repo)}</text>'
            f'{head}{lead_lines}'
            f'<text x="64" y="548" font-size="19" fill="{AMBER}">{_e(stats)}</text>'
            f'<text x="64" y="582" font-size="14.5" fill="{DIM}">{_e(snapshot_line)}</text>'
            f'{rings}{spokes}{poly}{dots}{labels}</svg>\n')
