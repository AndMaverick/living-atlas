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
    assert top.headline.startswith("Every location this repo states is in the UAE.")
    assert "It never says where" in top.headline and "do not say" not in top.headline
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
            if p.kind == "vendor" and not p.stated:
                assert p.point is None and p.jur == ""
            if p.kind == "vendor" and p.stated:
                assert any(e.get("region_jur") for e in p.evidence)  # the hostname itself says the region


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


# ---- Round two: what a hostname says, fallbacks, consequence, geography, adversarial, infrastructure files ----

def _repo(tmp_path, files):
    for rel, body in files.items():
        f = tmp_path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body)
    return str(tmp_path)


@pytest.mark.parametrize("host,jur", [
    ("eu.i.posthog.com", "EU"), ("us.i.posthog.com", "US"), ("o1.ingest.de.sentry.io", "EU"),
    ("o1.ingest.us.sentry.io", "US"), ("api.eu.amplitude.com", "EU"),
])
def test_a_hostname_that_states_a_region_places_the_vendor(tmp_path, host, jur):
    root = _repo(tmp_path, {"a.ts": f'const POSTHOG_HOST = "https://{host}";\n'})
    ev = [e for e in scan(root).evidence if e.kind == "endpoint"]
    assert [e.get("region_jur") for e in ev] == [jur]
    rep = analyze(tuple(ev))
    vendor = next(p for p in rep.places if p.kind == "vendor")
    assert vendor.stated and vendor.jur == jur and vendor.point is not None
    assert not any(f.kind.startswith("unplaced") for f in rep.findings)


def test_a_hostname_without_a_region_is_not_given_one(tmp_path):
    root = _repo(tmp_path, {"a.ts": 'const HOST = "https://app.posthog.com";\n'})
    ev = [e for e in scan(root).evidence if e.kind == "endpoint"]
    assert [e.get("region_jur") for e in ev] == [""]


@pytest.mark.parametrize("line,default", [
    ("region: env('R') || 'us-east-1',", True), ("const r = process.env.R ?? 'us-east-1'", True),
    ('r = os.getenv("R", "us-east-1")', True), ("R=${R:-us-east-1}", True), ('  default = "us-east-1"', True),
    ('region = "us-east-1"', False), ('regions = ["a", "us-east-1"]', False),
])
def test_fallback_regions_are_told_from_set_regions(line, default):
    ev = [e for e in scan_text("x.cfg", line) if e.kind == "region"]
    assert [e.get("default") for e in ev] == [default]


def test_a_fallback_region_is_the_opening_finding_and_is_not_called_home(tmp_path):
    root = _repo(tmp_path, {"storage.ts": "const c = new S3Client({ region: env('UPLOAD_REGION') || 'us-east-1' });\n"})
    rep = analyze(scan(root).evidence)
    assert rep.findings[0].kind == "region_default"
    assert "fallback" in rep.findings[0].headline and "United States" in rep.findings[0].headline
    assert rep.home_is_default and rep.home.label.endswith("by default")
    assert not any(f.headline.startswith("Every location this repo states") for f in rep.findings)


def test_an_example_environment_file_is_not_a_finding_of_its_own(tmp_path):
    root = _repo(tmp_path, {".env.example": 'AWS_REGION="us-east-1"\n'})
    assert analyze(scan(root).evidence).findings == ()


def test_what_travels_changes_the_rank(tmp_path):
    root = _repo(tmp_path, {
        "assets/review.js": 'var s = document.createElement("script"); s.src = "https://www.googletagmanager.com/gtag/js";\n',
        "backend/functions/inquiry/handler.ts":
            'const res = await deps.fetch("https://api.resend.com/emails", { method: "POST", body: JSON.stringify({ email }) });\n',
    })
    rep = analyze(scan(root).evidence)
    ext = next(f for f in rep.findings if f.kind == "unplaced_external")
    assert "Resend" in ext.headline
    assert "carries personal data" in ext.detail
    kinds = [f.kind for f in rep.findings]
    assert kinds.index("unplaced_external") < kinds.index("unplaced_telemetry")


def test_every_vendor_finding_says_control_is_unresolved_and_what_is_inferred():
    for name in ("ai_startup", "enterprise_app", "sovereign_app"):
        _, _, rep = run(name)
        for f in rep.findings:
            if f.kind.startswith("unplaced"):
                facets = dict(f.facets)
                assert facets["Who controls it"].startswith("Unresolved")
                assert "Inferred" in facets["What travels"]


def test_no_geography_names_the_gap_and_counts_it(tmp_path):
    root = _repo(tmp_path, {"m.py": 'import requests\nrequests.post("https://api.openai.com/v1/chat/completions")\n'
                                    'requests.post("https://api.mistral.ai/v1/chat/completions")\n'})
    rep = analyze(scan(root).evidence)
    assert rep.findings[0].kind == "no_geography"
    assert rep.findings[0].headline == "Your infrastructure has a geography. This repository doesn't know it."
    assert (rep.stats.providers, rep.stats.located, rep.stats.unresolved_pct) == (2, 0, 100)
    page = render_html(rep, "x", 1, 0.01)
    assert "0 confirmed locations" in page and "100%" in page


# The adversarial repository: what it declares is not what it runs.

def test_adversarial_repo_declared_architecture_is_caught_against_executable_configuration():
    root, _, rep = run("adversarial_app")
    kinds = [f.kind for f in rep.findings]
    top = rep.findings[0]
    assert top.kind == "declared_vs_actual"
    assert [e.where for e in top.evidence] == ["README.md:3", "terraform/envs/prod.tfvars:1"]
    assert {"region_default", "env_override", "unused_dependency", "undeclared_dependency"} <= set(kinds)
    env = next(f for f in rep.findings if f.kind == "env_override")
    assert "Production deploys to the United States" in env.headline and "Ireland" in env.headline
    assert verify_evidence(root, [e for f in rep.findings for e in f.evidence]) == []


def test_adversarial_repo_commented_out_and_registry_regions_are_not_placement():
    _, r, rep = run("adversarial_app")
    assert not any(e.kind == "region" and e.get("code") == "eu-central-1" for e in r.evidence)
    assert any(e.kind == "registry" and e.get("code") == "ap-southeast-1" for e in r.evidence)
    assert "SG" not in {p.jur for p in rep.places}


def test_unused_and_undeclared_dependencies_name_the_right_vendors():
    _, _, rep = run("adversarial_app")
    unused = next(f for f in rep.findings if f.kind == "unused_dependency")
    undeclared = next(f for f in rep.findings if f.kind == "undeclared_dependency")
    assert "OpenAI and Pinecone" in unused.headline and "Anthropic" in undeclared.headline


def test_a_claim_that_matches_the_configuration_is_not_flagged(tmp_path):
    root = _repo(tmp_path, {"README.md": "All customer data stays in the EU.\n", "main.tf": 'provider "aws" {\n  region = "eu-west-1"\n}\n'})
    assert not any(f.kind == "declared_vs_actual" for f in analyze(scan(root).evidence).findings)


# Infrastructure files: Terraform first, then Kubernetes, then Docker.

def test_terraform_variable_default_and_environment_override(tmp_path):
    root = _repo(tmp_path, {
        "variables.tf": 'variable "region" {\n  default = "eu-west-1"\n}\n',
        "envs/prod.tfvars": 'region = "us-east-1"\n',
        "main.tf": 'provider "aws" {\n  region = var.region\n}\n',
    })
    ev = {(e.file, e.get("default")) for e in scan(root).evidence if e.kind == "region"}
    assert ev == {("variables.tf", True), ("envs/prod.tfvars", False)}


def test_terraform_replica_in_another_region_is_a_finding(tmp_path):
    root = _repo(tmp_path, {"main.tf": 'provider "aws" {\n  region = "eu-west-1"\n}\nprovider "aws" {\n  alias = "dr"\n  region = "us-east-1"\n}\n'})
    assert analyze(scan(root).evidence).findings[0].kind == "replica_abroad"


def test_kubernetes_zone_resolves_to_its_region(tmp_path):
    root = _repo(tmp_path, {"deploy.yaml": "nodeSelector:\n  topology.kubernetes.io/zone: me-central-1a\n"})
    ev = [e for e in scan(root).evidence if e.kind == "region"]
    assert [(e.get("code"), e.get("jur")) for e in ev] == [("me-central-1", "AE")]


def test_a_container_registry_region_is_not_where_data_lives(tmp_path):
    root = _repo(tmp_path, {"deploy.yaml": "image: 1234.dkr.ecr.ap-southeast-1.amazonaws.com/api:1\n"})
    ev = scan(root).evidence
    assert [e.kind for e in ev] == ["registry"]
    assert analyze(ev).findings == ()


def test_compose_databases_are_self_hosted_and_inside(tmp_path):
    root = _repo(tmp_path, {"docker-compose.yml": "services:\n  db:\n    image: postgres:16\n  q:\n    image: qdrant/qdrant\n"})
    rep = analyze(scan(root).evidence)
    assert sorted(p.label for p in rep.places if p.kind == "internal") == ["postgres", "qdrant"]


def test_dockerfile_environment_url_is_an_outside_service(tmp_path):
    root = _repo(tmp_path, {"Dockerfile": "FROM python:3.12\nENV BILLING_URL=https://api.acme-billing.com/v2\n"})
    assert [e.get("vendor") for e in scan(root).evidence if e.kind == "endpoint"] == ["acme-billing.com"]


# Noise the real repositories taught us to ignore.

def test_test_files_placeholders_and_own_domain_are_not_architecture(tmp_path):
    root = _repo(tmp_path / "documenso", {
        "app.test.ts": 'fetch("https://api.openai.com/v1")\n',
        "form.tsx": 'placeholder="https://your-endpoint.openai.azure.com"\n',
        "mail.ts": "const baseUrl = 'https://documenso.com';\n",
    })
    assert scan(root).evidence == ()


def test_azure_openai_hosts_are_a_model_provider(tmp_path):
    root = _repo(tmp_path, {"a.py": 'client = {"azure_endpoint": "https://acme.openai.azure.com/"}\n'})
    assert [e.get("vendor") for e in scan(root).evidence if e.kind == "endpoint"] == ["Azure OpenAI"]


def test_a_region_only_in_an_example_file_is_a_default_not_a_home(tmp_path):
    rep = analyze(scan(_repo(tmp_path, {".env.example": 'AWS_REGION="us-east-1"\n'})).evidence)
    assert rep.home_is_default


def test_facet_text_is_escaped():
    from living_atlas.findings import Finding, Report, Stats
    f = Finding("x", "h", "d", "fix", (), (("surprise", 0.5),), 0.5, "Ranked first.", (("What travels", "<b onload=1>x</b>"),))
    page = render_html(Report(None, (), (), (f,), "0" * 64, 0, Stats(0, 0, 0)), "r", 0, 0.0)
    assert "<b onload=1>" not in page and "&lt;b onload=1&gt;" in page
