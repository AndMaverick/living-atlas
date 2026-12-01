"""Private research only. Lets tests and tools read the unsigned working Atlas in this repository.

The product has no such path: it reads a signed snapshot or nothing. This module is not part of any release.
"""
import os

from living_atlas import snapshot

WORKING = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "living_atlas", "data", "atlas")


def install() -> None:
    d = snapshot.Data(WORKING, os.path.join(WORKING, "claims.jsonl"), os.path.join(WORKING, "dossiers"),
                      os.path.join(WORKING, "targets.json"), "working", False, "")
    snapshot._cache[(WORKING, True)] = d
    snapshot._override = WORKING
