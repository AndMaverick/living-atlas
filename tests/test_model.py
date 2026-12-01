import pytest

from living_atlas import Claim, Source
from helpers import claim, src


def test_a_valid_claim_has_a_stable_content_id():
    a = claim("org:co1", "owns", "org:co2", "2024-01-01")
    b = claim("org:co1", "owns", "org:co2", "2024-01-01")
    assert a.id == b.id and len(a.id) == 64
    assert a.id != claim("org:co1", "owns", "org:co2", "2024-01-02").id


def test_no_source_no_claim():
    with pytest.raises(ValueError, match="no source"):
        Claim("org:co1", "owns", "org:co2", "2024-01-01", "2026-01-01T00:00:00Z", sources=())


def test_an_inferred_claim_must_say_what_it_came_from():
    with pytest.raises(ValueError, match="derived from"):
        Claim("org:co1", "owns", "org:co2", "2024-01-01", "2026-01-01T00:00:00Z", status="inferred")
    base = claim("org:co2", "owns", "org:co3", "2024-01-01")
    c = Claim("org:co1", "owns", "org:co3", "2024-01-01", "2026-01-02T00:00:00Z", status="inferred", derived_from=(base.id,))
    assert c.derived_from == (base.id,)


@pytest.mark.parametrize("predicate,subject,obj", [
    ("owns", "region:r1", "org:co2"),
    ("sits_in", "org:co1", "jur:AE"),
    ("processes_in", "org:co1", "region:r1"),
    ("domiciled_in", "org:co1", "org:co2"),
])
def test_predicates_check_entity_types(predicate, subject, obj):
    with pytest.raises(ValueError):
        claim(subject, predicate, obj, "2024-01-01")


def test_dates_are_real_and_the_interval_is_half_open():
    with pytest.raises(ValueError):
        claim("org:co1", "owns", "org:co2", "2024-02-30")
    with pytest.raises(ValueError, match="after valid_from"):
        claim("org:co1", "owns", "org:co2", "2024-05-01", valid_to="2024-05-01")
    with pytest.raises(ValueError):
        claim("org:co1", "owns", "org:co2", "2024-5-1")


def test_a_claim_cannot_cite_a_page_retrieved_after_it_was_recorded():
    late = Source("https://example.invalid/x", "2026-03-01T00:00:00Z", "b" * 64)
    with pytest.raises(ValueError, match="retrieved after"):
        Claim("org:co1", "owns", "org:co2", "2024-01-01", "2026-01-01T00:00:00Z", sources=(late,))


def test_source_needs_https_and_a_real_hash():
    with pytest.raises(ValueError):
        Source("http://example.invalid/x", "2026-01-01T00:00:00Z", "a" * 64)
    with pytest.raises(ValueError):
        Source("https://example.invalid/x", "2026-01-01T00:00:00Z", "xyz")


def test_share_must_be_a_real_fraction():
    for bad in (0, 1.5, "half", True):
        with pytest.raises(ValueError):
            claim("org:co1", "owns", "org:co2", "2024-01-01", attrs=(("share", bad),))


def test_unknown_keys_are_errors_not_silently_dropped():
    d = claim("org:co1", "owns", "org:co2", "2024-01-01").to_dict()
    d["valid_form"] = "2024-01-01"
    with pytest.raises(ValueError, match="unknown key"):
        Claim.from_dict(d)


def test_round_trip_through_a_dict_keeps_the_id():
    c = claim("org:co1", "owns", "org:co2", "2024-01-01", attrs=(("share", 0.51),), backfilled=True)
    assert Claim.from_dict(c.to_dict()).id == c.id
