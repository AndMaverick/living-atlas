"""Seeded random atlases checked against a second implementation written from the definitions."""
import random

import pytest

from living_atlas import Atlas
from living_atlas.index import build_index, true_at_ids
from living_atlas.model import RANK
from helpers import probes, random_atlas

SEEDS = range(25)


def oracle(atlas, valid_at, known_at, min_status):
    """Brute force, straight from the definitions, sharing no code with Atlas.true_at."""
    k = "9999-12-31T23:59:59Z" if known_at is None else (known_at + "T23:59:59Z" if len(known_at) == 10 else known_at)
    out = []
    for c in atlas.all_claims():
        recorded = c.recorded_at <= k
        sup = atlas.superseded_at(c.id)
        retracted = sup is not None and sup <= k
        in_world = c.valid_from <= valid_at and (c.valid_to is None or valid_at < c.valid_to)
        if recorded and not retracted and in_world and RANK[c.status] >= RANK[min_status]:
            out.append(c.id)
    return sorted(out)


@pytest.mark.parametrize("seed", SEEDS)
def test_true_at_agrees_with_the_oracle_and_the_sql_index(seed):
    atlas = random_atlas(seed)
    conn = build_index(atlas)
    for valid_at, known_at, floor in probes(seed):
        want = oracle(atlas, valid_at, known_at, floor)
        assert sorted(c.id for c in atlas.true_at(valid_at, known_at, floor)) == want
        assert sorted(true_at_ids(conn, valid_at, known_at, floor)) == want


@pytest.mark.parametrize("seed", SEEDS)
def test_snapshot_does_not_depend_on_load_order(seed):
    atlas = random_atlas(seed)
    claim_lines = [l for l in atlas._log if l["kind"] == "claim"]
    sup_lines = [l for l in atlas._log if l["kind"] == "supersede"]
    shuffled = list(claim_lines)
    random.Random(seed).shuffle(shuffled)
    import json
    b = Atlas.from_lines([json.dumps(l) for l in shuffled + sup_lines])
    assert b.snapshot() == atlas.snapshot()
    for _, known_at, _ in probes(seed, 6):
        assert b.snapshot(known_at) == atlas.snapshot(known_at)


@pytest.mark.parametrize("seed", SEEDS)
def test_adding_later_records_never_changes_what_was_believed_earlier(seed):
    atlas = random_atlas(seed)
    cutoffs = ["2025-03-01", "2025-09-01", "2026-03-01"]
    before = {k: atlas.snapshot(k) for k in cutoffs}
    belief = {k: [c.id for c in atlas.true_at("2025-06-15", k)] for k in cutoffs}
    from helpers import claim
    atlas.add(claim("org:co1", "owns", "org:co5", "2020-01-01", recorded="2027-01-05", n=999))
    for k in cutoffs:
        assert atlas.snapshot(k) == before[k]
        assert [c.id for c in atlas.true_at("2025-06-15", k)] == belief[k]


@pytest.mark.parametrize("seed", SEEDS)
def test_a_stronger_floor_never_adds_claims(seed):
    atlas = random_atlas(seed)
    for valid_at, known_at, _ in probes(seed, 10):
        ids = [{c.id for c in atlas.true_at(valid_at, known_at, f)} for f in ("disputed", "inferred", "reported", "verified")]
        assert ids[0] >= ids[1] >= ids[2] >= ids[3]


@pytest.mark.parametrize("seed", SEEDS)
def test_changes_valid_is_symmetric(seed):
    atlas = random_atlas(seed)
    became, stopped = atlas.changes_valid("2024-01-01", "2026-01-01")
    b2, s2 = atlas.changes_valid("2026-01-01", "2024-01-01")
    assert {c.id for c in became} == {c.id for c in s2} and {c.id for c in stopped} == {c.id for c in b2}
    assert atlas.changes_valid("2025-05-05", "2025-05-05") == ((), ())
