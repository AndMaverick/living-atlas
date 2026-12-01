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
