"""Regressions for the defects an independent reviewer found in release candidate 2."""
import os

from living_atlas import cli
from living_atlas.catalog import EU_MEMBERS
from living_atlas.extract import redact, scan
from living_atlas.exposure import vendors_in


def _repo(tmp_path, name, files):
    root = tmp_path / name
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return str(root)


def _vendors(root):
    return vendors_in(scan(root).evidence)


def test_a_folder_name_does_not_hide_a_named_vendor(tmp_path):
    code = 'fetch("https://api.stripe.com/v1/charges")\nfetch("https://api.twilio.com/2010/Messages")\n'
    assert "Stripe" in _vendors(_repo(tmp_path, "stripe-checkout-demo", {"server.js": code}))
    assert "Stripe" in _vendors(_repo(tmp_path, "shop", {"server.js": code}))


def test_wrapper_and_module_level_sdk_calls_are_recognised(tmp_path):
    root = _repo(tmp_path, "zoo", {
        "lc.py": "llm = ChatOpenAI(model='x')\nchat = ChatAnthropic(model='y')\n",
        "legacy.py": "r = openai.chat.completions.create(model='x', messages=[])\n",
    })
    assert {"OpenAI", "Anthropic"} <= set(_vendors(root))


def test_a_client_pointed_at_this_machine_is_not_an_outside_service(tmp_path):
    root = _repo(tmp_path, "local", {"a.py": 'client = OpenAI(base_url="http://localhost:8000/v1", api_key="x")\n'})
    assert "OpenAI" not in _vendors(root)


def test_more_credentials_are_redacted():
    for line, secret in (
        ("https://x.googleapis.com/v1/models?key=AIzaSyD4fGhIjKlMnOpQrStUvWxYz0123456789", "AIzaSy"),
        ("https://x.example/y?access_token=abcdef0123456789abcdef", "abcdef0123"),
        ('curl -H "x-goog-api-key: AIzaSyD4fGhIjKlMnOpQrStUvWxYz0123456789" https://x', "AIzaSy"),
        ("password=topsecretvalue99 https://api.openai.com", "topsecretvalue99"),
        ("postgres://user:hunter2hunter2@db.example.net/x", "hunter2"),
    ):
        assert secret not in redact(line), line


def test_infrastructure_folders_named_env_and_github_are_read(tmp_path):
    root = _repo(tmp_path, "infra", {
        "terraform/env/prod/main.tf": 'provider "aws" { region = "eu-west-1" }\n',
        ".github/workflows/deploy.yml": "env:\n  AWS_REGION: ap-southeast-1\n",
    })
    files = {e.file for e in scan(root).evidence}
    assert any("env/prod" in f for f in files) or scan(root).files_scanned >= 2


def test_netherlands_and_finland_count_as_inside_the_eu():
    assert {"NL", "FI", "PT", "GR", "CZ"} <= EU_MEMBERS


def test_a_virtualenv_named_env_is_still_skipped(tmp_path):
    root = _repo(tmp_path, "app", {"env/pyvenv.cfg": "home = /usr", "env/lib/x.py": 'OpenAI(base_url="https://api.openai.com")\n', "main.py": "x = 1\n"})
    assert not any(e.file.startswith("env") for e in scan(root).evidence)


def test_the_product_refuses_python_before_3_11(monkeypatch, capsys):
    monkeypatch.setattr(cli.sys, "version_info", (3, 10, 0))
    assert cli.main(["coverage"]) == 2
    assert "3.11" in capsys.readouterr().err


def test_a_symlink_to_a_file_outside_the_repository_is_not_read(tmp_path):
    outside = tmp_path / "secret.env"
    outside.write_text("password=topsecretvalue99 https://api.openai.com\n")
    root = _repo(tmp_path, "app", {"main.py": "x = 1\n"})
    os.symlink(str(outside), os.path.join(root, "linked.env"))
    assert not any(e.file == "linked.env" for e in scan(root).evidence)


def test_a_second_round_of_credential_shapes_is_redacted():
    for line, secret in (
        ('boto3.client("s3", aws_access_key_id="AKIAABCDEFGHIJKLMNOP", aws_secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY")', "wJalrXUtn"),
        ('Groq("gsk_abcdefghijklmnopqrstuvwxyz0123")', "gsk_abc"),
        ('Pinecone("pcsk_abcdefghijklmnopqrstuvwxyz0123")', "pcsk_abc"),
        ("https://x.blob.core.windows.net/c?sv=2020&sig=AbCdEf%2Fghij123456&se=2030", "AbCdEf"),
        ("X-Amz-Signature=abcdef0123456789abcdef", "abcdef0123"),
        ("DB_PASSWORD=hunter2hunter2", "hunter2"),
        ("client_secret=abc123def456ghi", "abc123def"),
        ("api_key: sk-notreally1234", "notreally"),
        ("Authorization: Basic dXNlcjpwYXNz", "dXNlcjpwYXNz"),
        ("curl -u admin:s3cretpw https://api.openai.com", "s3cretpw"),
        ('url = "https://hooks.slack.com/services/T000/B000/XXXXXXXX"', "XXXXXXXX"),
        ('tok = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dBjftJeZ4CVPmB92K27uhbUJU1p1r"', "eyJhbGci"),
        ("postgres://u:pa@ss@host/db", "ss@host"),
        ("hf_abcdefghijklmnopqrstuvwxyz1234", "hf_abc"),
        ("xai-abcdefghijklmnopqrstuvwx1234", "xai-abc"),
        ("https://x?pwd=abc12345&client_secret=zzzzzz11", "abc12345"),
        ('const k = "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7"', "a1B2c3D4"),
    ):
        out = redact(line)
        assert secret not in out and "]]" not in out, (line, out)


def test_a_repository_named_for_a_vendor_does_not_hide_other_vendors(tmp_path):
    code = 'fetch("https://api.plaid.com/x")\nfetch("https://api.clerk.com/y")\n'
    for name in ("plaid-quickstart", "clerk-nextjs-starter", "neon-todo"):
        found = [e.get("vendor") for e in scan(_repo(tmp_path, name, {"a.js": code})).evidence if e.kind == "endpoint"]
        assert len(found) == 2, (name, found)


def test_a_private_address_or_service_name_is_not_an_outside_provider(tmp_path):
    for url in ("http://ollama:11434/v1", "http://172.20.0.5:8000", "http://model.internal/v1"):
        root = _repo(tmp_path, "r" + str(abs(hash(url))), {"a.py": f'c = OpenAI(base_url="{url}")\n'})
        assert "OpenAI" not in _vendors(root), url


def test_the_documented_sphere_example_resolves(capsys):
    assert cli.main(["sphere", os.path.join(os.path.dirname(__file__), "fixtures", "ai_startup"), "OpenAI"]) == 0
    assert "OpenAI" in capsys.readouterr().out


def test_the_product_has_no_command_that_reads_an_unsigned_log(capsys):
    import pytest
    for cmd in ("verify", "as-of", "chain", "changes"):
        with pytest.raises(SystemExit):
            cli.main([cmd, "x.jsonl"])
        capsys.readouterr()


def test_json_output_names_the_snapshot_and_its_signature(capsys, tmp_path):
    repo = os.path.join(os.path.dirname(__file__), "fixtures", "ai_startup")
    import json
    for cmd in (["map", repo, "--json"], ["fingerprint", repo, "--json"], ["coverage", "--json"], ["exposure", repo, "--json"]):
        assert cli.main(cmd) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["snapshot"] and out["signature"], cmd


def test_a_bad_date_is_refused_without_a_traceback(capsys):
    import pytest
    with pytest.raises(SystemExit) as e:
        cli.main(["coverage", "--as-of", "2026-13-45"])
    assert e.value.code == 2 and "YYYY-MM-DD" in capsys.readouterr().err


def test_a_region_that_cannot_be_placed_is_not_called_unknown(tmp_path):
    from living_atlas.extract import scan
    from living_atlas.findings import analyze
    (tmp_path / "a.py").write_text('import requests\nrequests.post("https://api.mistral.ai/v1/chat/completions")\n'
                                   'client = Thing(location="europe-west1")\n')
    rep = analyze(scan(str(tmp_path)).evidence)
    f = rep.findings[0]
    assert f.kind == "no_geography"
    assert f.headline == "A region is named in this repository, but this product cannot place it."
    assert "europe-west1" in f.detail and "doesn't know" not in f.headline


def test_gaps_wording_separates_known_from_unlinked():
    from living_atlas.exposure import gaps_text
    t = gaps_text(("Acme",), ("Anthropic",))
    assert "In the Atlas, with no ownership, hosting or processing relationship documented to its evidence standard yet: Anthropic." in t
    assert "not linked to an Atlas record: Acme." in t
    assert gaps_text((), ()) == ""
