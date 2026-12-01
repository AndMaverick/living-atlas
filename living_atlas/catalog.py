"""Cloud region codes to countries, read from the saved source tables.

Nothing here is written from memory. The tables in data/sources are the fetched
pages, saved verbatim, and PROVENANCE.json says where each came from. A region
the tables do not place, or place only as a geography group, stays unresolved.

The point on the map is for drawing only. It is the rough middle of the country,
not the location of a data center.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from typing import Optional

_DATA = os.path.join(os.path.dirname(__file__), "data", "sources")

# Country names as they appear in the saved tables, to ISO 3166 alpha 2.
COUNTRY_ISO = {
    "アメリカ合衆国": "US", "南アフリカ": "ZA", "Hong Kong": "HK", "インド": "IN", "インドネシア": "ID",
    "マレーシア": "MY", "オーストラリア": "AU", "ニュージーランド": "NZ", "日本": "JP", "韓国": "KR",
    "シンガポール": "SG", "台湾": "TW", "タイ": "TH", "カナダ": "CA", "ドイツ": "DE", "アイルランド": "IE",
    "英国": "GB", "イタリア": "IT", "フランス": "FR", "スペイン": "ES", "スウェーデン": "SE", "スイス": "CH",
    "イスラエル": "IL", "メキシコ": "MX", "バーレーン": "BH", "アラブ首長国連邦": "AE", "ブラジル": "BR",
    "Australia": "AU", "Austria": "AT", "Belgium": "BE", "Brazil": "BR", "Canada": "CA", "India": "IN",
    "United States": "US", "Chile": "CL", "Denmark": "DK", "France": "FR", "Germany": "DE",
    "Indonesia": "ID", "Israel": "IL", "Italy": "IT", "Japan": "JP", "Korea": "KR", "Malaysia": "MY",
    "Mexico": "MX", "New Zealand": "NZ", "Norway": "NO", "Poland": "PL", "Qatar": "QA",
    "Saudi Arabia": "SA", "South Africa": "ZA", "Spain": "ES", "Sweden": "SE", "Switzerland": "CH",
    "Taiwan": "TW", "UAE": "AE", "United Kingdom": "GB",
    # "Asia Pacific" and "Europe" are geography groups, not countries. They are left out on purpose.
}

# Where to draw each country on the map (latitude, longitude). Drawing only.
COUNTRY_POINT = {
    "US": (39.0, -98.0), "ZA": (-30.0, 25.0), "HK": (22.3, 114.2), "IN": (21.0, 78.0), "ID": (-6.2, 106.8),
    "MY": (4.2, 102.0), "AU": (-33.9, 151.2), "NZ": (-41.0, 174.0), "JP": (36.0, 138.0), "KR": (37.5, 127.0),
    "SG": (1.35, 103.8), "TW": (24.0, 121.0), "TH": (15.0, 101.0), "CA": (56.0, -106.0), "DE": (51.0, 10.0),
    "IE": (53.0, -8.0), "GB": (54.0, -2.0), "IT": (42.5, 12.5), "FR": (46.5, 2.5), "ES": (40.0, -4.0),
    "SE": (62.0, 15.0), "CH": (46.8, 8.2), "IL": (31.5, 34.8), "MX": (23.0, -102.0), "BH": (26.0, 50.5),
    "AE": (24.5, 54.4), "BR": (-14.0, -51.0), "AT": (47.5, 14.5), "BE": (50.6, 4.5), "CL": (-33.0, -71.0),
    "DK": (56.0, 10.0), "NO": (61.0, 8.0), "PL": (52.0, 19.0), "QA": (25.3, 51.2), "SA": (24.0, 45.0),
    "EU": (50.0, 10.0),  # the European Union as a whole, drawn in the middle of Europe
}
EU_MEMBERS = {"AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU", "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"}

COUNTRY_NAME = {
    "US": "the United States", "ZA": "South Africa", "HK": "Hong Kong", "IN": "India", "ID": "Indonesia",
    "MY": "Malaysia", "AU": "Australia", "NZ": "New Zealand", "JP": "Japan", "KR": "South Korea",
    "SG": "Singapore", "TW": "Taiwan", "TH": "Thailand", "CA": "Canada", "DE": "Germany", "IE": "Ireland",
    "GB": "the United Kingdom", "IT": "Italy", "FR": "France", "ES": "Spain", "SE": "Sweden",
    "CH": "Switzerland", "IL": "Israel", "MX": "Mexico", "BH": "Bahrain", "AE": "the UAE", "BR": "Brazil",
    "AT": "Austria", "BE": "Belgium", "CL": "Chile", "DK": "Denmark", "NO": "Norway", "PL": "Poland",
    "QA": "Qatar", "SA": "Saudi Arabia", "EU": "the EU", "KY": "the Cayman Islands", "NL": "the Netherlands", "CN": "China", "FI": "Finland", "PH": "the Philippines",
}

AWS_CODE = re.compile(r"\b(?:us|eu|ap|af|sa|ca|me|il|mx)-[a-z]+-\d[a-f]?\b")  # a trailing letter is an availability zone


@dataclass(frozen=True)
class RegionInfo:
    provider: str
    code: str
    label: str
    country_raw: str
    jur: Optional[str]
    source_url: str
    retrieved_at: str
    sha256: str
    hash_of: str

    @property
    def point(self) -> Optional[tuple]:
        return COUNTRY_POINT.get(self.jur) if self.jur else None

    @property
    def key(self) -> str:
        return f"{self.provider}:{self.code}"


def _load() -> dict:
    with open(os.path.join(_DATA, "PROVENANCE.json"), encoding="utf-8") as f:
        prov = json.load(f)
    out = {}
    for provider, name in (("aws", "aws_regions.txt"), ("azure", "azure_regions.txt")):
        path = os.path.join(_DATA, name)
        raw = open(path, "rb").read()
        digest = hashlib.sha256(raw).hexdigest()
        meta = prov[name]
        for line in raw.decode("utf-8").splitlines():
            parts = [p.strip() for p in line.split("|")]
            if len(parts) != 3:
                continue
            code, label, country = parts
            out[f"{provider}:{code}"] = RegionInfo(
                provider, code, label, country, COUNTRY_ISO.get(country),
                meta["url"], meta["retrieved_at"], digest, meta["hash_of"],
            )
    return out


_CATALOG: Optional[dict] = None


def catalog() -> dict:
    global _CATALOG
    if _CATALOG is None:
        _CATALOG = _load()
    return _CATALOG


def lookup(code: str, provider: Optional[str] = None) -> Optional[RegionInfo]:
    """Find a region by code. Without a provider, a code that fits only one table is taken from it."""
    cat = catalog()
    if provider:
        return cat.get(f"{provider}:{code}")
    hits = [cat[k] for k in (f"aws:{code}", f"azure:{code}") if k in cat]
    return hits[0] if len(hits) == 1 else None


def azure_codes() -> list:
    return sorted((c.code for c in catalog().values() if c.provider == "azure"), key=lambda c: (-len(c), c))
