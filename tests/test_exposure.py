"""The shipped Atlas data and the exposure engine. These read the real saved extracts."""
import hashlib
import json
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import build_atlas  # noqa: E402

from living_atlas import snapshot  # noqa: E402
from living_atlas.cli import main  # noqa: E402
from living_atlas.exposure import build, describe, history, load_atlas  # noqa: E402
from living_atlas.model import Claim, Source  # noqa: E402
from living_atlas.store import Atlas  # noqa: E402

SRC = build_atlas.SRC


def test_shipped_claims_file_is_what_the_build_produces(tmp_path):
    out = tmp_path / "claims.jsonl"
    build_atlas.build().save(str(out))
    assert out.read_bytes() == open(snapshot.claims_path(), "rb").read()


def test_every_extract_matches_its_recorded_hash():
    prov = json.load(open(os.path.join(SRC, "PROVENANCE.json")))
    assert len(prov) >= 10
    for name, meta in prov.items():
        raw = open(os.path.join(SRC, name), "rb").read()
        assert hashlib.sha256(raw).hexdigest() == meta["sha256"]
        assert meta["hash_of"] == "extract" and meta["url"].startswith("https://")


def test_every_claim_cites_a_saved_extract_and_a_source():
    atlas = load_atlas()
    hashes = {m["sha256"] for m in json.load(open(os.path.join(SRC, "PROVENANCE.json"))).values()}
    for c in atlas.all_claims():
        assert c.sources and all(s.sha256 in hashes and s.hash_of == "extract" for s in c.sources)


def test_status_is_what_the_evidence_rules_say():
    from datetime import date
    from living_atlas.evidence import assess
    atlas = load_atlas()
    for c in atlas.all_claims():
        assert c.status == assess(c, date(2026, 12, 1)).status
    segment = [c for c in atlas.all_claims() if c.object == "org:segment-io-inc"]
    assert segment and segment[0].status == "verified"


def test_a_changed_extract_stops_the_build(tmp_path, monkeypatch):
    copy = tmp_path / "sources"
    copy.mkdir()
    for f in os.listdir(SRC):
        (copy / f).write_bytes(open(os.path.join(SRC, f), "rb").read())
    target = copy / "twilio_press.txt"
    target.write_text(target.read_text().replace("successful completion", "successful start"))
    monkeypatch.setattr(build_atlas, "SRC", str(copy))
    with pytest.raises(SystemExit):
        build_atlas.build()


def test_a_quote_missing_from_its_extract_stops_the_build(monkeypatch):
    bad = [dict(build_atlas.CLAIMS[0], support=[("amazon_ex21", ['"a sentence the page never said"'])])]
    monkeypatch.setattr(build_atlas, "CLAIMS", bad)
    with pytest.raises(SystemExit):
        build_atlas.build()


def test_nothing_in_the_data_names_an_author():
    for root, _, files in os.walk(os.path.join(SRC, "..")):
        for f in files:
            if f.endswith(".page"):
                continue  # archived third party documents, kept as retrieved; the research files around them are checked
            text = open(os.path.join(root, f), encoding="utf-8").read().lower()
            assert "co-authored" not in text
            if f == "anthropic_subprocessors.txt":
                continue  # Anthropic's own list names its products, among them Claude; that is the page's wording, not an author
            assert "claude" not in text


def test_concentration_across_vendors_that_share_a_host():
    atlas = load_atlas()
    exp = build(["PostHog", "Sentry", "OpenAI"], atlas, "2026-12-01")
    amazon = [g for g in exp.groups if g.parent == "org:amazon.com-inc"]
    assert amazon and {m[0] for m in amazon[0].members} == {"PostHog", "Sentry", "OpenAI"}
    assert all(m[1] == "hosts" for m in amazon[0].members)


def test_a_repo_that_uses_the_host_itself_is_in_the_group():
    exp = build(["AWS", "PostHog"], load_atlas(), "2026-12-01")
    g = [g for g in exp.groups if g.parent == "org:amazon.com-inc"][0]
    assert dict(g.members) == {"AWS": "owns", "PostHog": "hosts"}


def test_unknown_vendors_are_named_not_guessed():
    exp = build(["Mailgun", "Segment"], load_atlas(), "2026-12-01")
    assert exp.unknown == ("Mailgun",) and [v.name for v in exp.vendors] == ["Segment"]


def test_history_shows_a_change_the_repo_did_not_make():
    rows = history(["Segment"], load_atlas(), "2020-10-01", "2020-12-01")
    assert rows == (("Segment", (), ("org:twilio-inc",), (), ("US",)),)
    assert history(["Segment"], load_atlas(), "2021-01-01", "2022-01-01") == ()


def test_before_the_acquisition_nothing_is_claimed():
    exp = build(["Segment"], load_atlas(), "2020-10-01")
    assert exp.vendors == () and exp.undocumented == ("Segment",) and exp.unknown == ()


def test_hosting_location_versus_owner_domicile_is_a_crossing():
    exp = build(["PostHog"], load_atlas(), "2026-12-01", ["DE"])
    assert len(exp.crossings) == 1
    line = describe(exp)
    assert any("PostHog lists Germany among its data locations" in l for l in line)
    assert build(["PostHog"], load_atlas(), "2026-12-01", ["US"]).crossings == ()


def test_lineage_states_shares_and_how_sure():
    exp = build(["OpenAI"], load_atlas(), "2026-12-01")
    text = " ".join(exp.lineage)
    assert "roughly 27%" in text and "26%" in text and "reported" in text


def test_a_minority_stake_is_not_called_ownership_of_the_whole():
    exp = build(["OpenAI"], load_atlas(), "2026-12-01")
    assert not any("is owned by Microsoft Corporation (verified" in l for l in exp.lineage)


def test_cli_exposure_text_and_json(capsys, tmp_path):
    (tmp_path / "app.py").write_text('import requests\nrequests.post("https://api.segment.io/v1/track", json={})\n')
    assert main(["exposure", str(tmp_path), "--as-of", "2026-12-01"]) == 0
    out = capsys.readouterr().out
    assert "Segment.io, Inc. is owned by Twilio Inc. (since 2020-11-02, verified)" in out
    assert "snapshot" in out and "does not say what any law requires" in out
    assert main(["exposure", str(tmp_path), "--since", "2020-10-01", "--as-of", "2020-12-01"]) == 0
    assert "holds nothing about who stands behind Segment" in capsys.readouterr().out
    assert main(["exposure", str(tmp_path), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["vendors"][0]["behind"] == ["Twilio Inc."]


def test_cli_rejects_a_missing_directory(capsys):
    assert main(["exposure", "/no/such/dir"]) == 2


def test_country_domains_are_named_by_the_company_not_the_suffix():
    from living_atlas.extract import classify_host
    assert classify_host("api.firetext.co.uk") == ("external", "firetext.co.uk")
    assert classify_host("sandbox.bambora.co.nz") == ("external", "bambora.co.nz")
    assert classify_host("co.uk") is None and classify_host("com.au") is None
    assert classify_host("from.env") is None and classify_host("config.json") is None
    assert classify_host("api.stripe.com")[1] == "Stripe"


def test_a_long_vendor_list_is_cut_in_a_headline():
    from living_atlas.findings import _few
    assert _few(["a", "b"]) == "a and b"
    assert _few([str(i) for i in range(10)]) == "0, 1, 2, 3, 4, 5 and 4 more"


def test_a_declared_only_vendor_is_not_a_live_dependency():
    from living_atlas.extract import Evidence
    from living_atlas.exposure import vendors_in
    ev = (Evidence("dependency", "r.txt", 1, "sentry-sdk", (("vendor", "Sentry"),)),
          Evidence("endpoint", "a.py", 2, "x", (("vendor", "OpenAI"),)))
    assert vendors_in(ev) == ["OpenAI"]


def test_aws_placed_in_ireland_has_a_us_operator(tmp_path, capsys):
    (tmp_path / "a.py").write_text('import boto3\ns3 = boto3.client("s3", region_name="eu-west-1")\n')
    assert main(["exposure", str(tmp_path), "--as-of", "2026-12-01"]) == 0
    out = capsys.readouterr().out
    assert "This repository places AWS in Ireland" in out and "Amazon.com, Inc. (the United States, Delaware)" in out


def test_exposure_text_cuts_a_long_unknown_list(capsys, tmp_path):
    hosts = "\n".join(f'requests.get("https://api.vendor{i}.com/v1")' for i in range(12))
    (tmp_path / "a.py").write_text("import requests\n" + hosts + "\n")
    main(["exposure", str(tmp_path)])
    assert " more." in capsys.readouterr().out
