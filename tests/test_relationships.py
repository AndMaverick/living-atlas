"""Source grading, the five relationships, the sphere query, the fingerprint and coverage."""
import json
from datetime import date

import pytest

from helpers import claim, src
from living_atlas.cli import main
from living_atlas.evidence import assess, freshness
from living_atlas.exposure import load_atlas
from living_atlas.model import RELATIONSHIPS, Claim, Source
from living_atlas.relations import relationships, sphere_of_repo, subsidiaries
from living_atlas.store import Atlas

H = lambda n: format(n, "x").rjust(64, "0")  # noqa: E731
TODAY = date(2026, 12, 1)


def source(tier, origin, published="", n=1, day="2026-11-01"):
    return Source(f"https://example.invalid/{n}", f"{day}T00:00:00Z", H(n), "extract", tier, origin, published)


def make(sources, predicate="owns", **attrs):
    obj = "jur:US" if predicate == "domiciled_in" else "org:b"
    return Claim("org:a", predicate, obj, "2020-01-01", "2026-11-02T00:00:00Z", tuple(sources), "reported", attrs=tuple(attrs.items()))


def test_one_filing_outranks_two_press_pieces_by_the_same_company():
    filing = assess(make([source("regulatory_filing", "x:event", n=1)]), TODAY)
    press = assess(make([source("company_statement", "x:event", n=1), source("company_statement", "x:event", n=2)]), TODAY)
    assert filing.status == "verified" and press.status == "reported"
    assert press.voices == 1 and press.score == 0.7


def test_two_independent_voices_corroborate_each_other():
    two = assess(make([source("company_statement", "a", n=1), source("independent_reporting", "b", n=2)]), TODAY)
    assert two.voices == 2 and two.score == pytest.approx(1 - 0.3 * 0.45, abs=0.001) and two.status == "reported"


def test_the_same_origin_on_two_hosts_is_still_one_voice():
    a = assess(make([source("regulatory_filing", "x", n=1), source("regulatory_filing_mirror", "x", n=2)]), TODAY)
    assert a.voices == 1 and a.score == 0.95


def test_specificity_lowers_a_score_and_says_why():
    a = assess(make([source("regulatory_filing", "x")], specificity=0.85, spec_note="no start date"), TODAY)
    assert a.score == pytest.approx(0.807, abs=0.001) and a.status == "reported" and "no start date" in a.why


def test_hosting_goes_stale_and_incorporation_does_not():
    old = source("contractual_disclosure", "x", published="2022-01-01", day="2022-01-02")
    assert freshness(make([old], predicate="runs_on"), TODAY) < 1.0
    assert freshness(make([old], predicate="runs_on"), TODAY) >= 0.5
    assert freshness(make([old], predicate="domiciled_in"), TODAY) == 1.0
    assert freshness(make([old], predicate="owns"), TODAY) == 1.0
    assert freshness(make([old], predicate="owns", share=0.3), TODAY) < 1.0


def test_an_ungraded_source_is_worth_little():
    s = Source("https://example.invalid/z", "2026-11-01T00:00:00Z", H(9))
    assert assess(make([s]), TODAY).score == 0.4


def test_source_fields_are_checked_and_round_trip():
    with pytest.raises(ValueError):
        Source("https://example.invalid/z", "2026-11-01T00:00:00Z", H(9), tier="rumour")
    with pytest.raises(ValueError):
        Source("https://example.invalid/z", "2026-11-01T00:00:00Z", H(9), published="2026-13-01")
    s = source("regulatory_filing", "x:y", "2026-01-02")
    assert Source.from_dict(s.to_dict()) == s
    plain = Source("https://example.invalid/z", "2026-11-01T00:00:00Z", H(9))
    assert set(plain.to_dict()) == {"url", "retrieved_at", "sha256", "hash_of"}


def test_five_relationships_are_named_and_cover_every_predicate():
    assert set(RELATIONSHIPS) == {"ownership", "governance", "infrastructure", "processing", "jurisdiction"}
    from living_atlas.model import PREDICATES
    assert {p for ps in RELATIONSHIPS.values() for p in ps} == set(PREDICATES)


def test_openai_shows_ownership_governance_and_infrastructure_separately():
    rel = relationships(load_atlas(), "org:openai-group-pbc", "2026-12-01")
    assert {r.other for r in rel["ownership"]} == {"org:microsoft-corp", "org:openai-foundation"}
    assert [r.other for r in rel["governance"]] == ["org:openai-foundation"]
    assert "org:microsoft-corp" in {r.other for r in rel["infrastructure"]}
    behind = [r for r in rel["processing"] if r.direction == "behind"]
    under = {r.other for r in rel["processing"] if r.direction == "under"}
    assert len(behind) == 10
    assert {"org:databricks-inc", "org:grafana-labs", "org:upstash-inc"} <= under  # OpenAI is itself a processor for these
    assert "org:snowflake-inc" in {r.other for r in rel["processing"]}


def test_a_minority_stake_does_not_make_a_subsidiary():
    atlas = load_atlas()
    assert "org:openai-group-pbc" not in subsidiaries(atlas, "org:microsoft-corp", "2026-12-01")
    assert "org:github" in subsidiaries(atlas, "org:microsoft-corp", "2026-12-01")
    assert "org:github" not in subsidiaries(atlas, "org:microsoft-corp", "2018-10-01")


def test_sphere_separates_a_stake_from_an_infrastructure_tie():
    ties = sphere_of_repo(load_atlas(), {"OpenAI": "org:openai-group-pbc"}, "org:microsoft-corp", "2026-12-01")
    kinds = {t.relationship for t in ties}
    assert kinds == {"ownership", "infrastructure"}
    assert any("27% stake" in t.note for t in ties)


def test_sphere_of_a_synthetic_atlas():
    a = Atlas()
    a.add(claim("org:co1", "owns", "org:co2", "2020-01-01", n=1))
    a.add(claim("org:co3", "runs_on", "org:co2", "2020-01-01", n=2))
    ties = sphere_of_repo(a, {"Three": "org:co3", "Two": "org:co2"}, "org:co1", "2025-01-01")
    assert {(t.vendor, t.relationship) for t in ties} == {("Three", "infrastructure"), ("Two", "ownership")}
    assert sphere_of_repo(a, {"Three": "org:co3"}, "org:co1", "2019-01-01") == ()


def test_cli_sphere_fingerprint_and_coverage(tmp_path, capsys):
    (tmp_path / "a.py").write_text('import requests, boto3\nrequests.post("https://us.i.posthog.com/capture", json={})\n'
                                   's3 = boto3.client("s3", region_name="eu-west-1")\n')
    assert main(["sphere", str(tmp_path), "amazon", "--as-of", "2026-12-01"]) == 0
    out = capsys.readouterr().out
    assert "PostHog: infrastructure, runs on Amazon Web Services, Inc." in out and "snapshot" in out
    assert main(["sphere", str(tmp_path), "nobody"]) == 2
    capsys.readouterr()
    assert main(["fingerprint", str(tmp_path), "--as-of", "2026-12-01", "--json"]) == 0
    fp = json.loads(capsys.readouterr().out)
    assert fp["method"] == "0.2" and len(fp["dimensions"]) == 5 and fp["providers"] == 2
    assert main(["coverage", "--json"]) == 0
    cov = json.loads(capsys.readouterr().out)
    assert len(cov["providers"]) == 50 and cov["documented"] > 0 and cov["researched"] >= cov["documented"]


def test_fingerprint_says_not_scorable_instead_of_inventing(tmp_path, capsys):
    (tmp_path / "a.py").write_text("print('nothing here')\n")
    assert main(["fingerprint", str(tmp_path), "--as-of", "2026-12-01", "--json"]) == 0
    fp = json.loads(capsys.readouterr().out)
    assert all(d["score"] is None for d in fp["dimensions"]) and fp["providers"] == 0


def test_fingerprint_dimensions_follow_their_arithmetic(tmp_path, capsys):
    (tmp_path / "a.py").write_text('import requests\nrequests.post("https://eu.i.posthog.com/capture", json={})\n'
                                   'requests.post("https://api.segment.io/v1/track", json={})\n')
    main(["fingerprint", str(tmp_path), "--as-of", "2026-12-01", "--json"])
    d = {x["name"]: x for x in json.loads(capsys.readouterr().out)["dimensions"]}
    assert d["Geographic visibility"]["score"] == 50 and "1 of 2" in d["Geographic visibility"]["arithmetic"]
    assert d["Ownership transparency"]["score"] is None and "1 of 2" in d["Ownership transparency"]["arithmetic"]
    assert d["Jurisdictional diversity"]["score"] == 0
    assert d["Infrastructure independence"]["score"] is None


def test_exposure_names_a_vendors_processors():
    from living_atlas.exposure import build, describe
    exp = build(["OpenAI"], load_atlas(), "2026-12-01")
    line = [l for l in describe(exp) if "processors" in l]
    assert line and "10 processors" in line[0] and "and 6 more" in line[0]
