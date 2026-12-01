import json

import pytest

from living_atlas import Atlas, jurisdictions, ultimate_parents
from helpers import claim


def acquisition_atlas():
    """Synthetic: co1 owns co2 from 2024; co3 buys co2 from 2025-06; the Atlas learns of it later."""
    a = Atlas()
    a.add(claim("org:co1", "owns", "org:co2", "2024-01-01", valid_to="2025-06-01", recorded="2024-02-01", n=1, attrs=(("share", 1.0),)))
    a.add(claim("org:co3", "owns", "org:co2", "2025-06-01", recorded="2025-09-10", n=2, attrs=(("share", 0.51),)))
    a.add(claim("org:co1", "domiciled_in", "jur:DE", "2020-01-01", recorded="2024-02-01", n=3))
    a.add(claim("org:co3", "domiciled_in", "jur:US", "2020-01-01", recorded="2025-09-10", n=4))
    a.add(claim("org:co2", "domiciled_in", "jur:AE", "2020-01-01", recorded="2024-02-01", n=5))
    return a


def test_valid_time_and_transaction_time_are_different_questions():
    a = acquisition_atlas()
    # In the world, co3 owned co2 on 2025-07-01. The Atlas only learned it on 2025-09-10.
    assert [c.subject for c in a.true_at("2025-07-01", known_at="2025-08-01", predicate="owns", obj="org:co2")] == []
    assert [c.subject for c in a.true_at("2025-07-01", known_at="2025-09-10", predicate="owns", obj="org:co2")] == ["org:co3"]
    assert [c.subject for c in a.true_at("2024-07-01", predicate="owns", obj="org:co2")] == ["org:co1"]


def test_the_interval_is_half_open():
    a = acquisition_atlas()
    assert a.true_at("2025-05-31", predicate="owns", obj="org:co2")[0].subject == "org:co1"
    assert a.true_at("2025-06-01", predicate="owns", obj="org:co2")[0].subject == "org:co3"


def test_a_supersession_changes_belief_from_its_date_and_never_the_past():
    a = Atlas()
    wrong = a.add(claim("org:co1", "owns", "org:co2", "2024-01-01", recorded="2026-01-10", status="reported", n=1))
    a.supersede(wrong.id, "2026-03-05T09:00:00Z", "the filing named a different parent")
    right = a.add(claim("org:co4", "owns", "org:co2", "2024-01-01", recorded="2026-03-05", n=2))
    before = [c.id for c in a.true_at("2025-01-01", known_at="2026-02-01")]
    after = [c.id for c in a.true_at("2025-01-01", known_at="2026-04-01")]
    assert before == [wrong.id] and after == [right.id]
    assert a.get(wrong.id) is wrong  # still on record


def test_status_floor_hides_weaker_claims_unless_asked():
    a = Atlas()
    a.add(claim("org:co1", "owns", "org:co2", "2024-01-01", status="disputed", n=1))
    assert a.true_at("2025-01-01") == []
    assert len(a.true_at("2025-01-01", min_status="disputed")) == 1


def test_ownership_chain_follows_the_acquisition():
    a = acquisition_atlas()
    before = a.chain("org:co2", "2024-07-01")
    after = a.chain("org:co2", "2025-07-01")
    assert ultimate_parents(before) == ["org:co1"] and ultimate_parents(after) == ["org:co3"]
    assert jurisdictions(before) == ["jur:AE", "jur:DE"]
    assert jurisdictions(after) == ["jur:AE", "jur:US"]
    assert after.owners[0].share == 0.51
    # what the Atlas believed at the time of the question differs from what it knows now
    assert ultimate_parents(a.chain("org:co2", "2025-07-01", known_at="2025-08-01")) == ["org:co2"]


def test_ownership_cycles_are_marked_not_followed_forever():
    a = Atlas()
    a.add(claim("org:co1", "owns", "org:co2", "2024-01-01", n=1))
    a.add(claim("org:co2", "owns", "org:co1", "2024-01-01", n=2))
    node = a.chain("org:co1", "2025-01-01")
    assert node.owners[0].owner.owners[0].owner.cycle is True


def test_changes_in_the_world_and_changes_in_what_the_atlas_knows():
    a = acquisition_atlas()
    became, stopped = a.changes_valid("2025-01-01", "2025-07-01")
    assert [c.subject for c in became if c.predicate == "owns"] == ["org:co3"]
    assert [c.subject for c in stopped if c.predicate == "owns"] == ["org:co1"]
    added, retired = a.changes_known("2025-01-01", "2025-12-31")
    assert {c.subject for c in added} == {"org:co3"} and retired == ()


def test_snapshot_identity_is_stable_and_citations_name_it():
    a = acquisition_atlas()
    s = a.snapshot("2025-12-31")
    assert s == a.snapshot("2025-12-31") and s.count == 5
    c = a.true_at("2025-07-01", predicate="owns", obj="org:co2")[0]
    assert a.cite(c.id, s) == f"AndMaverick Living Atlas, snapshot {s.id}, claim {c.id[:12]}"
    early = a.snapshot("2025-01-01")
    with pytest.raises(ValueError, match="did not hold"):
        a.cite(c.id, early)


def test_history_is_immutable_later_records_never_change_an_earlier_snapshot():
    a = acquisition_atlas()
    s = a.snapshot("2025-12-31")
    a.add(claim("org:co5", "owns", "org:co2", "2026-02-01", recorded="2026-03-01", n=9))
    a.supersede(a.true_at("2025-07-01", predicate="owns", obj="org:co2")[0].id, "2026-04-01T00:00:00Z", "sold")
    assert a.snapshot("2025-12-31") == s


def test_store_rules():
    a = Atlas()
    c = a.add(claim("org:co1", "owns", "org:co2", "2024-01-01", recorded="2026-01-10", n=1))
    with pytest.raises(ValueError, match="already recorded"):
        a.add(claim("org:co1", "owns", "org:co2", "2024-01-01", recorded="2026-01-10", n=1))
    with pytest.raises(ValueError, match="before it was recorded"):
        a.supersede(c.id, "2026-01-01T00:00:00Z", "early")
    a.supersede(c.id, "2026-02-01T00:00:00Z", "later")
    with pytest.raises(ValueError, match="already superseded"):
        a.supersede(c.id, "2026-03-01T00:00:00Z", "again")
    with pytest.raises(ValueError, match="does not hold"):
        a.supersede("f" * 64, "2026-03-01T00:00:00Z", "ghost")


def test_log_round_trip_and_strict_loading(tmp_path):
    a = acquisition_atlas()
    a.supersede(a.true_at("2024-07-01", predicate="owns", obj="org:co2")[0].id, "2025-12-01T00:00:00Z", "reclassified")
    path = tmp_path / "atlas.jsonl"
    a.save(str(path))
    b = Atlas.load(str(path))
    assert b.snapshot() == a.snapshot() and len(b) == len(a)
    assert b.snapshot("2025-01-01") == a.snapshot("2025-01-01")
    lines = path.read_text().splitlines()
    bad = json.loads(lines[0]); bad["valid_form"] = "x"
    with pytest.raises(ValueError, match="line 1.*unknown key"):
        Atlas.from_lines([json.dumps(bad)])
    with pytest.raises(ValueError, match="line 2"):
        Atlas.from_lines([lines[0], "{not json"])


def test_a_derived_claim_must_come_from_a_recorded_claim():
    from living_atlas import Claim
    a = Atlas()
    base = a.add(claim("org:co1", "owns", "org:co2", "2024-01-01", recorded="2026-01-10", n=1))
    ok = Claim("org:co1", "owns", "org:co3", "2024-01-01", "2026-02-01T00:00:00Z", status="inferred", derived_from=(base.id,))
    a.add(ok)
    ghost = Claim("org:co1", "owns", "org:co4", "2024-01-01", "2026-02-01T00:00:00Z", status="inferred", derived_from=("e" * 64,))
    with pytest.raises(ValueError, match="does not hold"):
        a.add(ghost)
