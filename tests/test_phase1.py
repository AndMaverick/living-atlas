import os
import shutil
import time

import pytest

from living_atlas.cli import main
from living_atlas.extract import redact, scan, scan_text, verify_evidence
from living_atlas.findings import WEIGHTS, analyze
from living_atlas.render import render_html

FIX = os.path.join(os.path.dirname(__file__), "fixtures")


def run(name):
    root = os.path.join(FIX, name)
    result = scan(root)
    return root, result, analyze(result.evidence)


# What each planted repository should reveal ------------------------------------------------

def test_ai_startup_opens_with_model_providers_nobody_placed():
    _, _, rep = run("ai_startup")
    top = rep.findings[0]
    assert top.kind == "unplaced_model_api"
    assert "Anthropic and OpenAI" in top.headline
    assert {e.where for e in top.evidence} == {"app/llm.py:7", "app/llm.py:8"}


def test_enterprise_app_opens_with_the_replica_in_another_country():
    _, _, rep = run("enterprise_app")
    top = rep.findings[0]
    assert top.kind == "replica_abroad"
    assert "United States" in top.headline and "Ireland" in top.headline
    assert "terraform/main.tf:7" in {e.where for e in top.evidence}


def test_sovereign_app_still_yields_a_consequential_finding():
    _, _, rep = run("sovereign_app")
    top = rep.findings[0]
    assert top.kind == "unplaced_telemetry"
    assert top.headline.startswith("Everything this repo places is in the UAE.")
    assert "Sentry" in top.headline
    assert [e.where for e in top.evidence] == ["service/config.py:10"]
    kinds = [f.kind for f in rep.findings]
    assert "default_region" in kinds


def test_self_hosted_hosts_are_inside_not_outside():
    _, _, rep = run("sovereign_app")
    inside = [p.label for p in rep.places if p.kind == "internal"]
    assert sorted(inside) == ["qdrant.internal", "vllm.inference.svc.cluster.local"]
    assert not any(p.label in ("qdrant.internal",) for p in rep.places if p.kind == "vendor")


# The five acceptance criteria ----------------------------------------------------------------

@pytest.mark.parametrize("name", ["ai_startup", "enterprise_app", "sovereign_app"])
def test_every_cited_line_is_in_the_repo(name):
    root, _, rep = run(name)
    for f in rep.findings:
        assert f.evidence or f.kind == "no_home"
        assert verify_evidence(root, f.evidence) == []


def test_a_changed_file_fails_verification(tmp_path):
    dst = tmp_path / "copy"
    shutil.copytree(os.path.join(FIX, "sovereign_app"), dst)
    rep = analyze(scan(str(dst)).evidence)
    cfg = dst / "service" / "config.py"
    cfg.write_text(cfg.read_text().replace("sentry_sdk.init", "sentry_sdk.start"))
    bad = verify_evidence(str(dst), rep.findings[0].evidence)
    assert [e.where for e in bad] == ["service/config.py:10"]


@pytest.mark.parametrize("name", ["ai_startup", "enterprise_app", "sovereign_app"])
def test_zero_configuration_and_speed(name):
    t0 = time.perf_counter()
    assert main(["map", os.path.join(FIX, name), "--json"]) == 0
    assert time.perf_counter() - t0 < 60


def test_large_repository_is_still_fast(tmp_path):
    for i in range(1500):
        d = tmp_path / f"pkg{i % 30}"
        d.mkdir(exist_ok=True)
        (d / f"m{i}.py").write_text("import os\n" * 120 + 'x = "https://api.openai.com/v1"\n')
    t0 = time.perf_counter()
    result = scan(str(tmp_path))
    assert result.files_scanned == 1500
    assert time.perf_counter() - t0 < 20


def test_page_has_no_scripts_and_no_outside_resources():
    _, r, rep = run("ai_startup")
    page = render_html(rep, "ai_startup", r.files_scanned, r.seconds)
    assert "<script" not in page.lower()
    assert " src=" not in page and "@import" not in page and "url(http" not in page
    assert page.count("<svg") == 1
    assert rep.findings[0].headline in page.replace("&#x27;", "'")


# Safety of what we print ---------------------------------------------------------------------

def test_credentials_never_reach_the_page(tmp_path):
    (tmp_path / "a.py").write_text(
        'from openai import OpenAI\nc = OpenAI(api_key="sk-proj-abcdefghijklmnopqrstu1234")\n'
        'import sentry_sdk\nsentry_sdk.init(dsn="https://deadbeefcafe@o1.ingest.sentry.io/2")\n'
    )
    r = scan(str(tmp_path))
    page = render_html(analyze(r.evidence), "x", r.files_scanned, r.seconds)
    assert "abcdefghijklmnopqrstu1234" not in page and "deadbeefcafe" not in page
    assert verify_evidence(str(tmp_path), r.evidence) == []


def test_repository_text_cannot_inject_markup(tmp_path):
    (tmp_path / "a.py").write_text('import requests\nrequests.get("https://api.openai.com/v1/<script>alert(1)</script>")\n')
    r = scan(str(tmp_path))
    page = render_html(analyze(r.evidence), "<img src=x>", r.files_scanned, r.seconds)
    assert "<script>alert" not in page and "<img src=x>" not in page


def test_redact_leaves_ordinary_code_alone():
    line = 'key = os.environ["OPENAI_API_KEY"]'
    assert redact(line) == line


# Honesty rules ---------------------------------------------------------------------------------

def test_links_are_not_architecture():
    ev = scan_text("site.js", 'const SITE = "https://www.example-shop.com/";\nconst BLOG = ["Title", "https://blog.somewhere.org/post"];\n')
    assert ev == []


def test_a_call_to_an_unknown_service_is_architecture():
    ev = scan_text("a.py", 'r = requests.post("https://api.acme-billing.com/charge")')
    assert [e.get("vendor") for e in ev] == ["acme-billing.com"]


def test_comments_are_ignored():
    assert scan_text("a.tf", '# region = "us-east-1"\n// region = "eu-west-1"') == []


def test_unknown_region_code_is_not_invented():
    assert scan_text("a.tf", 'region = "us-gov-west-1"') == []


def test_a_library_with_no_infrastructure_gets_no_made_up_finding(tmp_path):
    (tmp_path / "lib.py").write_text("def add(a, b):\n    return a + b\n")
    assert analyze(scan(str(tmp_path)).evidence).findings == ()


def test_unplaced_vendors_are_never_given_a_country():
    for name in ("ai_startup", "enterprise_app", "sovereign_app"):
        _, _, rep = run(name)
        for p in rep.places:
            if p.kind == "vendor":
                assert p.point is None and p.jur == ""


# Ranking --------------------------------------------------------------------------------------

def test_weights_sum_to_one():
    assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9


def test_findings_are_sorted_and_explained():
    for name in ("ai_startup", "enterprise_app", "sovereign_app"):
        _, _, rep = run(name)
        scores = [f.score for f in rep.findings]
        assert scores == sorted(scores, reverse=True)
        for f in rep.findings:
            assert abs(sum(WEIGHTS[k] * v for k, v in f.dims) - f.score) < 1e-3
            assert f.why.startswith("Ranked")


def test_a_finding_seen_before_ranks_lower():
    _, r, _ = run("ai_startup")
    fresh = analyze(r.evidence)
    seen = analyze(r.evidence, seen=frozenset({"unplaced_model_api"}))
    a = next(f for f in fresh.findings if f.kind == "unplaced_model_api")
    b = next(f for f in seen.findings if f.kind == "unplaced_model_api")
    assert b.score < a.score


# Determinism ------------------------------------------------------------------------------------

def test_same_repo_same_fingerprint():
    _, r, _ = run("enterprise_app")
    assert analyze(r.evidence).fingerprint == analyze(tuple(reversed(r.evidence))).fingerprint
    assert analyze(r.evidence).fingerprint == analyze(scan(os.path.join(FIX, "enterprise_app")).evidence).fingerprint


def test_a_different_repo_changes_the_fingerprint():
    prints = {run(n)[2].fingerprint for n in ("ai_startup", "enterprise_app", "sovereign_app")}
    assert len(prints) == 3


def test_cli_rejects_a_missing_path(capsys):
    assert main(["map", "/definitely/not/here"]) == 2


def test_two_regions_in_one_country_are_not_a_border_crossing(tmp_path):
    (tmp_path / "main.tf").write_text('provider "aws" {\n  region = "me-central-1"\n}\nlocation = "uaenorth"\n')
    rep = analyze(scan(str(tmp_path)).evidence)
    assert [p.kind for p in rep.places] == ["app"]
    assert not any(f.kind in ("region_split", "replica_abroad") for f in rep.findings)
    assert not any(f.crosses for f in rep.flows)


def test_regions_in_two_countries_without_a_replica_are_reported_as_a_split(tmp_path):
    (tmp_path / "main.tf").write_text('provider "aws" {\n  region = "eu-west-1"\n}\nprovider "aws" {\n  alias = "api"\n  region = "ap-southeast-1"\n}\n')
    rep = analyze(scan(str(tmp_path)).evidence)
    assert rep.findings[0].kind == "region_split"
    assert "Ireland" in rep.findings[0].headline and "Singapore" in rep.findings[0].headline
