"""The projection the map is drawn in: Natural Earth, centered on the Gulf.

The land mask comes from tools/build_landmask.js. The projection formulas here
match d3 and are checked against reference points the build wrote beside the mask.
"""
from __future__ import annotations

import json
import math
import os
from typing import Optional

_MASK = os.path.join(os.path.dirname(__file__), "data", "landmask.json")
_cache: dict = {}


def mask() -> dict:
    if "m" not in _cache:
        with open(_MASK, encoding="utf-8") as f:
            _cache["m"] = json.load(f)
    return _cache["m"]


def _natural_earth(lam: float, phi: float) -> tuple:
    phi2 = phi * phi
    phi4 = phi2 * phi2
    x = lam * (0.8707 - 0.131979 * phi2 + phi4 * (-0.013791 + phi4 * (0.003971 * phi2 - 0.001529 * phi4)))
    y = phi * (1.007226 + phi2 * (0.015085 + phi4 * (-0.044475 + 0.028874 * phi2 - 0.005916 * phi4)))
    return x, y


def project(lon: float, lat: float) -> tuple:
    m = mask()
    lam = math.radians(((lon - m["center_lon"] + 180.0) % 360.0) - 180.0)
    x, y = _natural_earth(lam, math.radians(lat))
    return m["translate"][0] + m["scale"] * x, m["translate"][1] - m["scale"] * y


def great_circle(a: tuple, b: tuple, steps: int = 48) -> list:
    """Points along the great circle from a to b, each (lat, lon). The ends are exact."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    v1 = (math.cos(la1) * math.cos(lo1), math.cos(la1) * math.sin(lo1), math.sin(la1))
    v2 = (math.cos(la2) * math.cos(lo2), math.cos(la2) * math.sin(lo2), math.sin(la2))
    dot = max(-1.0, min(1.0, sum(p * q for p, q in zip(v1, v2))))
    ang = math.acos(dot)
    if ang < 1e-9:
        return [a, b]
    pts = []
    for i in range(steps + 1):
        t = i / steps
        s1, s2 = math.sin((1 - t) * ang) / math.sin(ang), math.sin(t * ang) / math.sin(ang)
        v = tuple(s1 * p + s2 * q for p, q in zip(v1, v2))
        pts.append((math.degrees(math.atan2(v[2], math.hypot(v[0], v[1]))), math.degrees(math.atan2(v[1], v[0]))))
    pts[0], pts[-1] = a, b
    return pts


def arc_paths(a: tuple, b: tuple, lift: float = 0.0) -> list:
    """Projected polylines for an arc. A line that would cross the map seam is cut in two."""
    width = mask()["width"]
    segments, current, prev = [], [], None
    for lat, lon in great_circle(a, b):
        x, y = project(lon, lat)
        if prev is not None and abs(x - prev[0]) > width / 2:
            segments.append(current)
            current = []
        current.append((x, y))
        prev = (x, y)
    segments.append(current)
    return [s for s in segments if len(s) > 1]
