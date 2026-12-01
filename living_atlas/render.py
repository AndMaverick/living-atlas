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

GROUND = "#0a0e13"
CSS = """
:root{--ground:#0a0e13;--panel:#111821;--line:#1f2a37;--land:#3a4d62;--text:#e8eef5;--dim:#93a1b3;
--home:#f4f8ff;--cross:#ffb347;--stay:#4fd1c0;--fog:#9d8cf0;--ok:#4fd1c0}
*{box-sizing:border-box}
html{background:var(--ground)}
body{margin:0;background:var(--ground);color:var(--text);
font:16px/1.55 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:1040px;margin:0 auto;padding:0 16px 48px}
.bar{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:18px 0 0;color:var(--dim);font-size:13px;letter-spacing:.04em}
.bar b{color:var(--text);letter-spacing:.14em;text-transform:uppercase;font-weight:600}
h1{font-size:clamp(24px,4.6vw,40px);line-height:1.15;font-weight:650;margin:22px 0 10px;letter-spacing:-.01em;max-width:30ch;text-wrap:balance}
.lede{color:var(--dim);max-width:62ch;margin:0 0 18px;font-size:17px}
.counts{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 14px}
.counts span{border:1px solid var(--line);border-radius:999px;padding:3px 12px;font-size:13px;color:var(--dim)}
.counts b{color:var(--text);font-weight:650}
.strip{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:0 0 14px}
.strip div{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 16px}
.strip b{display:block;font-size:clamp(26px,5vw,38px);line-height:1.1;font-weight:650;letter-spacing:-.01em}
.strip span{font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--dim)}
.strip .warn b{color:var(--fog)}
.facets{margin:12px 0 2px;display:grid;gap:5px;font-size:13.5px}
.facets div{display:grid;grid-template-columns:118px 1fr;gap:10px}
.facets dt{color:var(--dim);margin:0}.facets dd{margin:0;color:var(--text)}
@media (max-width:560px){.facets div{grid-template-columns:1fr;gap:0}.strip{gap:6px}.strip div{padding:10px 12px}}
.map{background:var(--panel);border:1px solid var(--line);border-radius:14px;overflow:hidden}
svg{display:block;width:100%;height:auto}
.legend{display:flex;gap:18px;flex-wrap:wrap;padding:10px 16px 14px;color:var(--dim);font-size:13px}
.legend i{display:inline-block;width:22px;height:0;border-top:2px solid;vertical-align:middle;margin-right:7px}
.legend i.dash{border-top-style:dashed}
.arc{fill:none;stroke-width:2.2;stroke-linecap:round;stroke-dasharray:var(--len,900);stroke-dashoffset:var(--len,900);animation:draw 1.1s ease-out .15s forwards}
.arc.dashed{stroke-dasharray:7 7;stroke-dashoffset:0;animation:none;opacity:.9}
@keyframes draw{to{stroke-dashoffset:0}}
.pulse{animation:pulse 2.4s ease-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes pulse{0%{opacity:.55;transform:scale(.6)}100%{opacity:0;transform:scale(2.4)}}
@media (prefers-reduced-motion:reduce){.arc{animation:none;stroke-dashoffset:0}.pulse{animation:none;opacity:0}}
h2{font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:var(--dim);font-weight:600;margin:34px 0 12px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:0 0 12px}
.card.first{border-color:#3a4a5e}
.card h3{margin:0 0 6px;font-size:18px;line-height:1.3;font-weight:620}
.card p{margin:6px 0;color:var(--dim)}
.tag{display:inline-block;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--cross);margin-bottom:6px}
.fix{color:var(--text)!important}
.fix b{color:var(--stay);font-weight:600}
.ev{margin:10px 0 4px;display:grid;gap:6px}
.ev div{font:12.5px/1.45 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;background:#0c1219;border:1px solid var(--line);
border-radius:8px;padding:7px 10px;overflow-x:auto;white-space:pre;color:#c9d6e4}
.ev em{font-style:normal;color:var(--cross);margin-right:10px}
.dims{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px 14px;margin:12px 0 2px;font-size:12px;color:var(--dim)}
.dims span{display:block}.dims u{display:block;height:4px;border-radius:3px;background:var(--line);margin-top:3px;text-decoration:none;overflow:hidden}
.dims u i{display:block;height:100%;background:var(--cross)}
.why{font-size:13px;color:var(--dim)}
.sig{margin-top:38px;border-top:1px solid var(--line);padding-top:16px;color:var(--dim);font-size:12.5px;line-height:1.7}
.sig code{font:12px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;color:#c9d6e4;word-break:break-all}
.sig b{color:var(--text);letter-spacing:.12em;text-transform:uppercase;font-weight:600}
.fp{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin:0 0 10px}
.fp div{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 14px}
.fp b{display:block;font-size:clamp(24px,4vw,34px);line-height:1.1;font-weight:650}
.fp b small{font-size:13px;color:var(--dim);font-weight:500}
.fp span{display:block;font-size:11.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--dim);margin-top:2px}
.fp u{display:block;height:4px;border-radius:3px;background:var(--line);margin:8px 0 6px;overflow:hidden;text-decoration:none}
.fp u i{display:block;height:100%;background:var(--cross)}
.fp em{display:block;font-style:normal;font-size:12px;color:var(--dim);line-height:1.4}
.fpc{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 8px}
.fpc span{border:1px solid var(--line);border-radius:999px;padding:3px 12px;font-size:13px;color:var(--dim)}
.fpc b{color:var(--text);font-weight:650}
@media (max-width:760px){.fp{grid-template-columns:1fr 1fr}}
@media (max-width:420px){.fp{grid-template-columns:1fr}}
.behind{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 18px}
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


def _map_svg(report: Report) -> str:
    m = mask()
    w, h = m["width"], m["height"]
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{_e(_alt(report))}" xmlns="http://www.w3.org/2000/svg">']
    out.append(f'<defs><linearGradient id="fog" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#9d8cf0" stop-opacity="0"/>'
               f'<stop offset="1" stop-color="#9d8cf0" stop-opacity=".16"/></linearGradient></defs>')
    out.append(f'<path d="{_land_path(m)}" stroke="#3a4d62" stroke-width="3.2" stroke-linecap="round" fill="none"/>')
    lane_y = h - 64
    out.append(f'<rect x="0" y="{lane_y - 42}" width="{w}" height="{h - lane_y + 42}" fill="url(#fog)"/>')

    home = report.home
    home_pt = home.point if home else None
    hx, hy = project(home_pt[1], home_pt[0]) if home_pt else (w * 0.5, lane_y)
    fog_places = [p for p in report.places if p.fog and p.kind == "vendor"]
    slots = _fog_slots(len(fog_places) if home else len(fog_places) + 1)

    arcs, nodes, labels = [], [], []
    for p in report.places:
        if p.kind not in ("region", "vendor") or not p.point or not home_pt:
            continue
        crosses = p.jur != home.jur
        color = "var(--cross)" if crosses else "var(--stay)"
        dashed = any(e.get("replica") for e in p.evidence)
        if p.point == home_pt:
            continue
        for seg in arc_paths(home_pt, p.point):
            cls = "arc dashed" if dashed else "arc"
            arcs.append(f'<path class="{cls}" style="--len:{_length(seg)}" stroke="{color}" d="{_path_d(seg)}"/>')
        px, py = project(p.point[1], p.point[0])
        nodes.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="6" fill="{color}"/>')
        labels.append((px, py - 12, p.label, color))

    fog_slot_list = list(slots)
    if not home:
        ax = fog_slot_list.pop(0) if fog_slot_list else w / 2
        hx, hy = ax, lane_y
    for p, x in zip(fog_places, fog_slot_list):
        y = lane_y
        ctrl_y = min(hy, y) - 60
        arcs.append(f'<path class="arc dashed" stroke="var(--fog)" d="M{hx:.1f} {hy:.1f}Q{(hx + x) / 2:.1f} {ctrl_y:.1f} {x:.1f} {y:.1f}"/>')
        nodes.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="{GROUND}" stroke="var(--fog)" stroke-width="2" stroke-dasharray="3 3"/>'
                     f'<text x="{x:.1f}" y="{y + 5:.1f}" text-anchor="middle" font-size="14" fill="var(--fog)" font-weight="700">?</text>')
        labels.append((x, y + 30, p.label, "var(--fog)"))
    out.extend(arcs)
    out.extend(nodes)
    if report.stats.located == 0 and report.stats.providers:
        out.append(f'<text x="{w / 2:.0f}" y="{h * 0.40:.0f}" text-anchor="middle" font-size="44" font-weight="650" fill="#e8eef5" '
                   f'stroke="{GROUND}" stroke-width="8" paint-order="stroke">0 confirmed locations</text>'
                   f'<text x="{w / 2:.0f}" y="{h * 0.40 + 30:.0f}" text-anchor="middle" font-size="16" fill="var(--fog)" '
                   f'stroke="{GROUND}" stroke-width="5" paint-order="stroke">{report.stats.providers} providers, none placed by this repository</text>')

    internal = [p for p in report.places if p.kind == "internal"]
    if home_pt or not home:
        out.append(f'<circle class="pulse" cx="{hx:.1f}" cy="{hy:.1f}" r="12" fill="none" stroke="var(--home)" stroke-width="2"/>')
        out.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="8" fill="var(--home)"/>')
        for i, _ in enumerate(internal[:6]):
            ang = 6.2832 * i / max(1, min(6, len(internal)))
            out.append(f'<circle cx="{hx + 20 * math.cos(ang):.1f}" cy="{hy + 20 * math.sin(ang):.1f}" r="3" fill="var(--stay)"/>')
        base = home.label if home else "app, location not stated"
        labels.append((hx, hy - 22 if hy < lane_y else hy + 30, base + (f" + {len(internal)} internal" if internal else ""), "var(--home)"))

    for x, y, text, color in labels:
        half = len(text) * 4.2 + 8
        x = min(max(x, half), w - half)
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" font-size="14" fill="{color}" '
                   f'stroke="{GROUND}" stroke-width="4" paint-order="stroke" font-weight="600">{_e(text)}</text>')
    if fog_places or not home:
        out.append(f'<text x="{w / 2:.0f}" y="{h - 6}" text-anchor="middle" font-size="12" letter-spacing="2" fill="var(--fog)" opacity=".9">NOT STATED IN THE REPO</text>')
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


def _fingerprint(fp) -> str:
    cells = []
    for d in fp.dimensions:
        if d.score is None:
            cells.append(f'<div><b><small>not scorable</small></b><span>{_e(d.label)}</span><u></u><em>{_e(d.why)}</em></div>')
        else:
            cells.append(f'<div><b>{d.score}<small>/100</small></b><span>{_e(d.label)}</span>'
                         f'<u><i style="width:{d.score}%"></i></u><em>{_e(d.why)}</em></div>')
    counts = (f'<div class="fpc"><span><b>{fp.providers}</b> providers</span><span><b>{fp.ultimate_parents}</b> ultimate parents</span>'
              f'<span><b>{fp.jurisdictions}</b> jurisdictions</span></div>')
    note = (f'<p class="why">Method {_e(fp.version)}, as of {_e(fp.as_of)}. Every score is plain arithmetic on what the repository states and what the '
            f'Atlas documents, shown beside the score. Providers the Atlas has not researched are left out of the scores, not counted against you.</p>')
    cov = "".join(f'<span><b>{k}</b> of {m} {_e(label)}</span>' for label, k, m in fp.coverage)
    covrow = f'<h2>Research coverage</h2><div class="fpc">{cov}</div><p class="why">How much of this repository the Atlas has researched. It is separate from the five scores and says nothing about the architecture.</p>' if cov else ""
    return f'<h2>Sovereignty fingerprint</h2>{counts}<div class="fp">{"".join(cells)}</div>{note}{covrow}'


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


def render_html(report: Report, repo: str, files_scanned: int, seconds: float, behind: str = "", fingerprint: str = "", chain: str = "", card: str = "") -> str:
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
