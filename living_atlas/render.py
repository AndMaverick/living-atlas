"""One self contained HTML page: the map, the opening discovery, and the evidence behind it.

One fixed inline script that lights connected lines on hover; no fonts, no network. Every string that came from a repository is escaped.
"""
from __future__ import annotations

import html
import math

from .catalog import catalog
from .exposure import gaps_text
from .findings import Report
from .worldmap import arc_paths, mask, project
from .chain import CSS as CHAIN_CSS

GROUND = "#07060b"
CSS = """
:root{--ground:#07060b;--panel:#0d0a15;--line:#2a2340;--rule:rgba(232,201,135,.22);--text:#f4ecdc;--dim:#a79fb8;
--home:#fff3d9;--gold:#e8c987;--crimson:#ff3b66;--violet:#9b7bff;--cross:var(--crimson);--stay:var(--gold);--fog:var(--violet);--ok:var(--gold);
--serif:"Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",Georgia,serif;
--sans:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
*{box-sizing:border-box}
html{background:var(--ground)}
body{margin:0;color:var(--text);font:16px/1.55 var(--sans);-webkit-font-smoothing:antialiased;min-height:100vh;
background:radial-gradient(1100px 620px at 78% -8%,#1d1237 0%,transparent 62%),radial-gradient(900px 520px at -8% 6%,#2b0c1c 0%,transparent 58%),var(--ground)}
.wrap{max-width:1060px;margin:0 auto;padding:0 18px 56px}
.bar{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:22px 0 14px;color:var(--dim);font-size:12.5px;letter-spacing:.06em;border-bottom:1px solid var(--rule)}
.bar b{color:var(--gold);letter-spacing:.3em;text-transform:uppercase;font-weight:600;font-size:12px}
.bar b:before{content:"";display:inline-block;width:7px;height:7px;background:var(--gold);transform:rotate(45deg);margin-right:12px;vertical-align:1px;box-shadow:0 0 12px var(--gold)}
.kicker{margin:34px 0 0;color:var(--gold);font-size:11.5px;letter-spacing:.32em;text-transform:uppercase;font-weight:600}
h1{font:400 clamp(30px,5.6vw,56px)/1.08 var(--serif);margin:12px 0 14px;letter-spacing:-.012em;max-width:22ch;text-wrap:balance;color:var(--text)}
.lede{color:var(--dim);max-width:62ch;margin:0 0 22px;font-size:17px}
.counts{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 16px}
.counts span{border:1px solid var(--rule);border-radius:999px;padding:3px 14px;font-size:12.5px;color:var(--dim);letter-spacing:.04em}
.counts b{color:var(--gold);font-weight:600}
.strip{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:0 0 14px}
.strip div{background:linear-gradient(180deg,#120e1d,#0b0812);border:1px solid var(--rule);border-radius:14px;padding:14px 18px;box-shadow:inset 0 1px 0 rgba(232,201,135,.1)}
.strip b{display:block;font:400 clamp(30px,5.4vw,46px)/1.05 var(--serif);color:var(--gold)}
.strip span{font-size:10.5px;letter-spacing:.24em;text-transform:uppercase;color:var(--dim)}
.strip .warn b{color:var(--violet)}
.facets{margin:12px 0 2px;display:grid;gap:5px;font-size:13.5px}
.facets div{display:grid;grid-template-columns:118px 1fr;gap:10px}
.facets dt{color:var(--dim);margin:0}.facets dd{margin:0;color:var(--text)}
@media (max-width:560px){.facets div{grid-template-columns:1fr;gap:0}.strip{gap:6px}.strip div{padding:10px 12px}}
.map{background:#07060b;border:1px solid var(--rule);border-radius:16px;overflow:hidden;box-shadow:0 40px 80px -40px #000,0 0 0 1px rgba(155,123,255,.07)}
svg{display:block;width:100%;height:auto}
.legend{display:flex;gap:20px;flex-wrap:wrap;padding:12px 18px 16px;color:var(--dim);font-size:12px;letter-spacing:.05em;border-top:1px solid rgba(232,201,135,.12)}
.legend i{display:inline-block;width:24px;height:0;border-top:2px solid;vertical-align:middle;margin-right:8px}
.legend i.dash{border-top-style:dashed}
.arc{fill:none;stroke-width:2.2;stroke-linecap:round;stroke-dasharray:var(--len,900);stroke-dashoffset:var(--len,900);animation:draw 1.5s cubic-bezier(.3,.6,.2,1) .2s forwards}
.arc.glow{stroke-width:7;opacity:.5}
.arc.dashed{stroke-dasharray:7 7;stroke-dashoffset:0;animation:none;opacity:.9}
.arc.glow.dashed{opacity:.3}
@keyframes draw{to{stroke-dashoffset:0}}
.pulse{animation:pulse 2.8s ease-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes pulse{0%{opacity:.7;transform:scale(.5)}100%{opacity:0;transform:scale(2.8)}}
.trav{opacity:.95}
.mt{font:600 9.5px var(--sans);letter-spacing:.22em;text-transform:uppercase}
@media (prefers-reduced-motion:reduce){.arc{animation:none;stroke-dashoffset:0}.pulse{animation:none;opacity:0}.trav{display:none}}
h2{display:flex;align-items:center;gap:16px;font:600 11.5px var(--sans);letter-spacing:.3em;text-transform:uppercase;color:var(--gold);margin:46px 0 16px}
h2:after{content:"";flex:1;height:1px;background:linear-gradient(90deg,var(--rule),transparent)}
.card{background:linear-gradient(180deg,#110d1b,#0b0812);border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin:0 0 14px}
.card.first{border-color:rgba(232,201,135,.45);box-shadow:0 0 40px -18px rgba(232,201,135,.35)}
.card h3{margin:0 0 6px;font:500 21px/1.3 var(--serif)}
.card p{margin:6px 0;color:var(--dim)}
.tag{display:inline-block;font-size:10.5px;letter-spacing:.28em;text-transform:uppercase;color:var(--gold);margin-bottom:8px}
.fix{color:var(--text)!important}
.fix b{color:var(--gold);font-weight:600}
.ev{margin:10px 0 4px;display:grid;gap:6px}
.ev div{font:12.5px/1.45 var(--mono);background:#08060d;border:1px solid var(--line);border-radius:8px;padding:7px 10px;overflow-x:auto;white-space:pre;color:#d8cfe8}
.ev em{font-style:normal;color:var(--crimson);margin-right:10px}
.dims{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px 14px;margin:12px 0 2px;font-size:12px;color:var(--dim)}
.dims span{display:block}.dims u{display:block;height:3px;border-radius:3px;background:var(--line);margin-top:4px;text-decoration:none;overflow:hidden}
.dims u i{display:block;height:100%;background:var(--gold)}
.why{font-size:13px;color:var(--dim)}
.sig{margin-top:44px;border-top:1px solid var(--rule);padding-top:18px;color:var(--dim);font-size:12.5px;line-height:1.7}
.sig code{font:12px var(--mono);color:#d8cfe8;word-break:break-all}
.sig b{color:var(--gold);letter-spacing:.24em;text-transform:uppercase;font-weight:600}
.fp{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin:0 0 12px}
.fp div{background:linear-gradient(180deg,#110d1b,#0b0812);border:1px solid var(--line);border-radius:14px;padding:14px 14px 12px}
.fp b{display:block;font:400 clamp(26px,4vw,38px)/1.05 var(--serif);color:var(--text)}
.fp b small{font:500 13px var(--sans);color:var(--dim)}
.fp span{display:block;font-size:10.5px;letter-spacing:.18em;text-transform:uppercase;color:var(--gold);margin-top:4px}
.fp u{display:block;height:3px;border-radius:3px;background:var(--line);margin:10px 0 8px;overflow:hidden;text-decoration:none}
.fp u i{display:block;height:100%;background:linear-gradient(90deg,var(--gold),#fff3d9)}
.fp em{display:block;font-style:normal;font-size:12px;color:var(--dim);line-height:1.45}
.fp .ns b{color:var(--violet)}.fp .ns b small{color:var(--violet);font-size:15px;font-family:var(--serif);font-style:italic}
.fp i.kind{display:block;font-style:normal;font-size:9.5px;letter-spacing:.22em;text-transform:uppercase;color:var(--dim);margin-top:2px}
.fp .conc i.kind{color:var(--violet)}.fp .conc u i{background:linear-gradient(90deg,var(--violet),var(--crimson))}
.fpc{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 10px}
.fpc span{border:1px solid var(--rule);border-radius:999px;padding:3px 14px;font-size:12.5px;color:var(--dim)}
.fpc b{color:var(--gold);font-weight:600}
.read{font-size:13.5px;color:var(--dim);max-width:88ch;margin:4px 0 8px;padding-left:14px;border-left:2px solid var(--violet)}
@media (max-width:760px){.fp{grid-template-columns:1fr 1fr}}
@media (max-width:420px){.fp{grid-template-columns:1fr}}
.behind{background:linear-gradient(180deg,#110d1b,#0b0812);border:1px solid var(--line);border-radius:14px;padding:18px 20px}
.behind p{margin:0 0 9px;color:var(--text)}
.behind p.lin{color:var(--dim);font-size:14px;margin:0 0 5px}
.behind p.note{color:var(--dim);font-size:13px;margin:12px 0 0}
@media (max-width:560px){.lede{font-size:16px}.card{padding:14px}.behind{padding:14px}}
"""


def _e(x) -> str:
    return html.escape(str(x), quote=True)


def _land_path(m: dict) -> str:
    step = m["step"]
    parts = []
    for gy, runs in enumerate(m["rows"]):
        y = gy * step + step / 2
        for start, length in runs:
            for gx in range(start, start + length):
                parts.append(f"M{gx * step + step / 2:g} {y:g}h0")
    return "".join(parts)


def _path_d(seg: list) -> str:
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in seg)


def _length(seg: list) -> int:
    return int(sum(((seg[i + 1][0] - seg[i][0]) ** 2 + (seg[i + 1][1] - seg[i][1]) ** 2) ** 0.5 for i in range(len(seg) - 1))) + 10


def _fog_slots(n: int, width: int = 1000) -> list:
    if n == 0:
        return []
    left, right = 150, width - 70
    if n == 1:
        return [(left + right) / 2]
    return [left + (right - left) * i / (n - 1) for i in range(n)]


def _graticule(w: int, h: int) -> str:
    """Faint latitude and longitude lines with a few degree marks: the cartographer's grid under the dots."""
    out = []
    for lat in (-60, -30, 0, 30, 60):
        seg, parts = [], []
        for lon in range(-180, 181, 6):
            pt = project(lon, lat)
            if seg and abs(pt[0] - seg[-1][0]) > w / 2:
                parts.append(seg)
                seg = []
            seg.append(pt)
        parts.append(seg)
        for sg in parts:
            if len(sg) > 1:
                out.append(f'<path d="{_path_d(sg)}" fill="none" stroke="#6a5a9a" stroke-width="{1.1 if lat == 0 else .7}" opacity="{.42 if lat == 0 else .26}"/>')
        y = project(0, lat)[1]
        tag = "EQUATOR" if lat == 0 else f"{abs(lat)}°{'N' if lat > 0 else 'S'}"
        out.append(f'<text x="14" y="{y - 4:.0f}" class="mt" fill="#8f82b8" opacity=".6">{tag}</text>')
    for lon in range(-180, 180, 30):
        sg = [project(lon, lat) for lat in range(-80, 81, 5)]
        out.append(f'<path d="{_path_d(sg)}" fill="none" stroke="#6a5a9a" stroke-width=".7" opacity=".22"/>')
    return "".join(out)


def _map_svg(report: Report) -> str:
    m = mask()
    w, h = m["width"], m["height"]
    home = report.home
    home_pt = home.point if home else None
    lane_y = h - 64
    hx, hy = project(home_pt[1], home_pt[0]) if home_pt else (w * 0.5, lane_y)
    fog_places = [p for p in report.places if p.fog and p.kind == "vendor"]
    slots = _fog_slots(len(fog_places) if home else len(fog_places) + 1)

    out = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{_e(_alt(report))}" xmlns="http://www.w3.org/2000/svg">']
    defs = [
        f'<radialGradient id="mg-sea" gradientUnits="userSpaceOnUse" cx="{hx:.0f}" cy="{min(hy, h * .6):.0f}" r="{w * .62:.0f}">'
        '<stop offset="0" stop-color="#241548"/><stop offset=".45" stop-color="#120c25"/><stop offset="1" stop-color="#06050a"/></radialGradient>',
        f'<linearGradient id="mg-land" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{w}" y2="{h}">'
        '<stop offset="0" stop-color="#a38fe0"/><stop offset=".5" stop-color="#d9bd8a"/><stop offset="1" stop-color="#8571c4"/></linearGradient>',
        '<radialGradient id="mg-gc"><stop offset="0" stop-color="#ff3b66" stop-opacity=".42"/><stop offset="1" stop-color="#ff3b66" stop-opacity="0"/></radialGradient>',
        '<radialGradient id="mg-gg"><stop offset="0" stop-color="#e8c987" stop-opacity=".42"/><stop offset="1" stop-color="#e8c987" stop-opacity="0"/></radialGradient>',
        '<radialGradient id="mg-gv"><stop offset="0" stop-color="#9b7bff" stop-opacity=".4"/><stop offset="1" stop-color="#9b7bff" stop-opacity="0"/></radialGradient>',
        '<radialGradient id="mg-vig" cx=".5" cy=".5" r=".72"><stop offset=".62" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".62"/></radialGradient>',
        f'<linearGradient id="mg-fog" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#9b7bff" stop-opacity="0"/><stop offset="1" stop-color="#9b7bff" stop-opacity=".2"/></linearGradient>',
        f'<filter id="mg-blur" filterUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}"><feGaussianBlur stdDeviation="4"/></filter>',
    ]
    out.append("<defs>" + "".join(defs) + "</defs>")
    out.append(f'<rect width="{w}" height="{h}" fill="url(#mg-sea)"/>')
    out.append(_graticule(w, h))
    out.append(f'<path d="{_land_path(m)}" stroke="#b9a2ff" stroke-width="5.5" stroke-linecap="round" fill="none" opacity=".2" filter="url(#mg-blur)"/>')
    out.append(f'<path d="{_land_path(m)}" stroke="url(#mg-land)" stroke-width="3.5" stroke-linecap="round" fill="none"/>')
    out.append(f'<rect x="0" y="{lane_y - 42}" width="{w}" height="{h - lane_y + 42}" fill="url(#mg-fog)"/>')

    glows, arcs, nodes, labels = [], [], [], []
    n_arc = 0
    for p in report.places:
        if p.kind not in ("region", "vendor") or not p.point or not home_pt:
            continue
        crosses = p.jur != home.jur
        color = "var(--crimson)" if crosses else "var(--gold)"
        raw = "#ff3b66" if crosses else "#e8c987"
        dashed = any(e.get("replica") for e in p.evidence)
        if p.point == home_pt:
            continue
        px, py = project(p.point[1], p.point[0])
        glows.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="46" fill="url(#mg-{"gc" if crosses else "gg"})"/>')
        for k, seg in enumerate(arc_paths(home_pt, p.point)):
            cls = " dashed" if dashed else ""
            d = _path_d(seg)
            gid = f"mg-a{n_arc}"
            n_arc += 1
            defs_g = (f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{seg[0][0]:.0f}" y1="{seg[0][1]:.0f}" x2="{seg[-1][0]:.0f}" y2="{seg[-1][1]:.0f}">'
                      f'<stop offset="0" stop-color="#fff3d9"/><stop offset="1" stop-color="{raw}"/></linearGradient>')
            arcs.append(defs_g)
            arcs.append(f'<path class="arc glow{cls}" filter="url(#mg-blur)" style="--len:{_length(seg)}" stroke="{color}" d="{d}"/>')
            arcs.append(f'<path class="arc{cls}" style="--len:{_length(seg)}" stroke="url(#{gid})" d="{d}"/>')
            if not dashed and k == 0:
                arcs.append(f'<g class="trav"><animateMotion dur="{3.4 + (n_arc % 4) * .5:.1f}s" begin="{1.6 + (n_arc % 3) * .4:.1f}s" repeatCount="indefinite" path="{d}"/>'
                            f'<circle r="7" fill="{raw}" opacity=".35"/><circle r="2.4" fill="#fff"/></g>')
        nodes.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="8.5" fill="none" stroke="{color}" stroke-width="1" opacity=".55"/>'
                     f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="{color}"/><circle cx="{px - 1.4:.1f}" cy="{py - 1.4:.1f}" r="1.6" fill="#fff" opacity=".85"/>')
        labels.append((px, py - 15, p.label, color))

    fog_slot_list = list(slots)
    if not home:
        ax = fog_slot_list.pop(0) if fog_slot_list else w / 2
        hx, hy = ax, lane_y
    for p, x in zip(fog_places, fog_slot_list):
        y = lane_y
        ctrl_y = min(hy, y) - 60
        d = f"M{hx:.1f} {hy:.1f}Q{(hx + x) / 2:.1f} {ctrl_y:.1f} {x:.1f} {y:.1f}"
        arcs.append(f'<path class="arc glow dashed" filter="url(#mg-blur)" stroke="var(--violet)" d="{d}"/>')
        arcs.append(f'<path class="arc dashed" stroke="var(--violet)" d="{d}"/>')
        glows.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="40" fill="url(#mg-gv)"/>')
        nodes.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="12" fill="{GROUND}" stroke="var(--violet)" stroke-width="2" stroke-dasharray="3 3"/>'
                     f'<text x="{x:.1f}" y="{y + 5:.1f}" text-anchor="middle" font-size="15" fill="var(--violet)" font-weight="700" style="font-family:var(--serif)">?</text>')
        labels.append((x, y + 32, p.label, "var(--violet)"))
    if home_pt or not home:
        glows.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="78" fill="url(#mg-gg)"/>')
    out.extend(glows)
    out.extend(arcs)
    out.extend(nodes)
    out.append(f'<rect width="{w}" height="{h}" fill="url(#mg-vig)" pointer-events="none"/>')
    if report.stats.located == 0 and report.stats.providers:
        out.append(f'<text x="{w / 2:.0f}" y="{h * 0.40:.0f}" text-anchor="middle" font-size="50" fill="#f4ecdc" '
                   f'stroke="{GROUND}" stroke-width="8" paint-order="stroke" style="font-family:var(--serif)">0 confirmed locations</text>'
                   f'<text x="{w / 2:.0f}" y="{h * 0.40 + 32:.0f}" text-anchor="middle" font-size="16" fill="var(--violet)" '
                   f'stroke="{GROUND}" stroke-width="5" paint-order="stroke" style="font-family:var(--serif);font-style:italic">{report.stats.providers} providers, none placed by this repository</text>')

    internal = [p for p in report.places if p.kind == "internal"]
    if home_pt or not home:
        out.append(f'<circle class="pulse" cx="{hx:.1f}" cy="{hy:.1f}" r="12" fill="none" stroke="var(--home)" stroke-width="1.6"/>')
        out.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="27" fill="none" stroke="#e8c987" stroke-width="1" opacity=".28"/>'
                   f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="17" fill="none" stroke="#e8c987" stroke-width="1" opacity=".55"/>')
        out.append(f'<path d="M{hx - 20:.1f} {hy:.1f}H{hx + 20:.1f}M{hx:.1f} {hy - 20:.1f}V{hy + 20:.1f}" stroke="#fff3d9" stroke-width="1" opacity=".75"/>')
        out.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="9" fill="#e8c987" filter="url(#mg-blur)"/><circle cx="{hx:.1f}" cy="{hy:.1f}" r="6.5" fill="var(--home)"/>')
        for i, _ in enumerate(internal[:6]):
            ang = 6.2832 * i / max(1, min(6, len(internal)))
            out.append(f'<circle cx="{hx + 36 * math.cos(ang):.1f}" cy="{hy + 36 * math.sin(ang):.1f}" r="3" fill="var(--gold)"/>')
        base = home.label if home else "app, location not stated"
        labels.append((hx, hy - 36 if hy < lane_y else hy + 36, base + (f" + {len(internal)} internal" if internal else ""), "var(--home)"))

    for x, y, text, color in labels:
        half = len(text) * 4.7 + 8
        x = min(max(x, half), w - half)
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" font-size="15" fill="{color}" '
                   f'stroke="{GROUND}" stroke-width="5" paint-order="stroke" stroke-linejoin="round" style="font-family:var(--serif);font-weight:500">{_e(text)}</text>')
    if fog_places or not home:
        out.append(f'<text x="{w / 2:.0f}" y="{h - 8}" text-anchor="middle" class="mt" fill="var(--violet)" opacity=".95" font-size="11" letter-spacing="4">NOT STATED IN THE REPO</text>')
    out.append(f'<text x="24" y="30" class="mt" fill="#e8c987" font-size="10.5" letter-spacing="5">SOVEREIGN.MAP</text>'
               f'<text x="{w - 24}" y="30" class="mt" text-anchor="end" fill="#8f82b8" opacity=".8">INFRASTRUCTURE ROUTES</text>'
               f'<text x="{w - 24}" y="{h - 12}" class="mt" text-anchor="end" fill="#8f82b8" opacity=".6">NATURAL EARTH, FOR ORIENTATION</text>'
               f'<rect x="6" y="6" width="{w - 12}" height="{h - 12}" rx="12" fill="none" stroke="#e8c987" stroke-opacity=".2"/>')
    out.append("</svg>")
    return "".join(out)


def _alt(report: Report) -> str:
    placed = [p.label for p in report.places if p.kind == "region"]
    fog = [p.label for p in report.places if p.fog and p.kind == "vendor"]
    where = report.home.label if report.home else "an app whose location the repo does not state"
    return (f"Map. {where}. Regions: {', '.join(placed) or 'none'}. "
            f"Services the repo does not place: {', '.join(fog) or 'none'}.")


def _counts(report: Report) -> str:
    st = report.stats
    cross = sum(1 for f in report.flows if f.crosses)
    warn = " warn" if st.unresolved_pct else ""
    cells = (f'<div><b>{st.providers}</b><span>External providers</span></div>'
             f'<div><b>{st.located}</b><span>Confirmed locations</span></div>'
             f'<div class="{warn.strip()}"><b>{st.unresolved_pct}%</b><span>Unresolved providers</span></div>')
    note = f'<div class="counts"><span><b>{cross}</b> cross a border</span><span><b>{report.evidence_count}</b> lines of evidence</span></div>'
    return f'<div class="strip">{cells}</div>{note}' if st.providers else note


def _evidence(items) -> str:
    rows = "".join(f'<div><em>{_e(e.where)}</em>{_e(e.text)}</div>' for e in items)
    return f'<div class="ev">{rows}</div>' if rows else ""


def _facets(f) -> str:
    if not f.facets:
        return ""
    rows = "".join(f"<div><dt>{_e(k)}</dt><dd>{_e(v)}</dd></div>" for k, v in f.facets)
    return f'<dl class="facets">{rows}</dl>'


def _dims(f) -> str:
    cells = "".join(f'<span>{_e(k)} {v:.2f}<u><i style="width:{int(v * 100)}%"></i></u></span>' for k, v in f.dims)
    return f'<div class="dims">{cells}</div>'


def _cards(report: Report) -> str:
    out = []
    for i, f in enumerate(report.findings):
        tag = '<div class="tag">Opening discovery</div>' if i == 0 else ""
        out.append(
            f'<div class="card{" first" if i == 0 else ""}">{tag}<h3>{_e(f.headline)}</h3>'
            + (f"<p>{_e(f.detail)}</p>" if f.detail else "")
            + _evidence(f.evidence)
            + _facets(f)
            + f'<p class="fix"><b>What to do.</b> {_e(f.fix)}</p>'
            + _dims(f) + f'<p class="why">{_e(f.why)}</p></div>'
        )
    return "".join(out)


def _sources() -> str:
    seen, rows = set(), []
    for r in catalog().values():
        if r.provider in seen:
            continue
        seen.add(r.provider)
        rows.append(f"{_e(r.provider.upper())} region table: <code>{_e(r.source_url)}</code>, retrieved {_e(r.retrieved_at[:10])}, "
                    f"sha256 <code>{_e(r.sha256[:16])}</code>")
    return "<br>".join(rows)


CONC = ("infrastructure", "jurisdictions")


def kind(d) -> str:
    return "Concentration" if d.key in CONC else "Evidence"


def _fingerprint(fp) -> str:
    cells = []
    for d in fp.dimensions:
        if d.score is None:
            cells.append(f'<div class="ns"><b><small>not scorable</small></b><span>{_e(d.label)}</span><i class="kind">{kind(d)}</i><u></u><em>{_e(d.why)}</em></div>')
        else:
            cells.append(f'<div class="{"conc" if d.key in CONC else ""}"><b>{d.score}<small>/100</small></b><span>{_e(d.label)}</span><i class="kind">{kind(d)}</i>'
                         f'<u><i style="width:{d.score}%"></i></u><em>{_e(d.why)}</em></div>')
    counts = (f'<div class="fpc"><span><b>{fp.providers}</b> providers</span><span><b>{fp.ultimate_parents}</b> ultimate parents</span>'
              f'<span><b>{fp.jurisdictions}</b> jurisdictions</span></div>')
    note = (f'<p class="why">Method {_e(fp.version)}, as of {_e(fp.as_of)}. Every score is plain arithmetic on what the repository states and what the '
            f'Atlas documents, shown beside the score. Providers the Atlas has not researched are left out of the scores, not counted against you.</p>')
    cov = "".join(f'<span><b>{k}</b> of {m} {_e(label)}</span>' for label, k, m in fp.coverage)
    covrow = f'<h2>Research coverage</h2><div class="fpc">{cov}</div><p class="why">How much of this repository the Atlas has researched. It is separate from the five scores and says nothing about the architecture.</p>' if cov else ""
    read = ('<p class="read">How to read these. Geographic visibility, ownership transparency and data flow visibility score evidence: zero means the repository states, '
            'or the snapshot documents, none of it. Infrastructure independence and jurisdictional diversity score concentration: zero means everything traced rests on one '
            'company or sits in one jurisdiction. Not scorable means there was too little to compute a number. None of this is a verdict on how the system is built.</p>')
    return f'<h2>Sovereignty fingerprint</h2>{counts}<div class="fp">{"".join(cells)}</div>{read}{note}{covrow}'


def _behind(lines: tuple, lineage: tuple, unknown: tuple, snapshot: str, as_of: str, undocumented: tuple = (), steps: tuple = ()) -> str:
    if not (lines or lineage or unknown or undocumented):
        return (f'<div class="behind"><p class="note">AndMaverick Living Atlas, snapshot {_e(snapshot)}, signature verified.</p></div>')
    rows = "".join(f"<p>{_e(l)}</p>" for l in lines)
    rows += "".join(f'<p class="lin">{_e(l)}</p>' for l in lineage)
    if not rows:
        rows = "<p>Nothing the Atlas holds links these providers to a shared owner, host or jurisdiction.</p>"
    miss = f" {gaps_text(unknown, undocumented)}" if (unknown or undocumented) else ""
    if steps:
        rows += '<p class="note">Go deeper</p>' + "".join(f'<p class="lin">{_e(t)}</p>' for t in steps)
    return (f"<h2>Who stands behind these providers</h2><div class=\"behind\">{rows}"
            f'<p class="note">As of {_e(as_of)}.{_e(miss)} This records ownership, governance, infrastructure, processing and jurisdiction. It does not say what any law requires. '
            f"AndMaverick Living Atlas, snapshot {_e(snapshot)}, signature verified.</p></div>")


def render_html(report: Report, repo: str, files_scanned: int, seconds: float, behind: str = "", fingerprint: str = "", chain: str = "", card: str = "", sample: bool = False) -> str:
    if report.findings:
        top = report.findings[0]
        title, lede = top.headline, top.detail
    elif report.evidence_count:
        title, lede = "Everything this repo connects to is stated in the repo.", "No gaps were found in what the repo says about where things run."
    else:
        title, lede = "Nothing in this repo points anywhere.", "No cloud region, outside service or SDK client was found in the files that were read."
    body = (
        f'<div class="wrap"><div class="bar"><span><b>sovereign.map</b> &nbsp; {_e(repo)}</span>'
        f'<span>{files_scanned} files read in {seconds:.2f}s</span></div>'
        f'<div class="kicker">Private briefing{" &middot; invented sample app, not a real company" if sample else ""}</div>'
        f"<h1>{_e(title)}</h1><p class=\"lede\">{_e(lede)}</p>{_counts(report)}"
        f'<div class="map">{_map_svg(report)}<div class="legend">'
        f'<span><i style="border-color:var(--cross)"></i>crosses a border</span>'
        f'<span><i style="border-color:var(--stay)"></i>stays in the home country</span>'
        f'<span><i class="dash" style="border-color:var(--fog)"></i>repo does not say where</span>'
        f'<span><i style="border-color:var(--stay);border-top-style:dotted"></i>internal service</span></div></div>'
        f"{chain}{fingerprint}{behind}{card}<h2>Everything found, ranked</h2>{_cards(report)}"
        f'<div class="sig"><b>sovereign.map</b> by AndMaverick. Read only: the repository was read as text and nothing left this machine.<br>'
        f"Run fingerprint <code>{_e(report.fingerprint[:24])}</code><br>{_sources()}<br>"
        f"Map positions are the middle of a country, drawn for orientation. They are not data center locations.</div></div>"
    )
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>sovereign.map, {_e(repo)}</title><style>{CSS}{CHAIN_CSS}</style></head><body>{body}</body></html>")
