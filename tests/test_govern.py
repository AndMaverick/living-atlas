"""The bridge from discovery to enforcement, and the entry point to the original rule engine."""
import json
import os

import pytest

from living_atlas.cli import main

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIX = os.path.join(ROOT, "tests", "fixtures")
ARCH = os.path.join(ROOT, "examples", "gulf_rag", "architecture.json")
POL = os.path.join(ROOT, "examples", "gulf_rag", "policy.json")


def test_govern_runs_the_original_engine_and_fails_on_its_nine_errors(capsys):
    assert main(["govern", "check", ARCH, POL, "--lint"]) == 1
    assert "9 errors" in capsys.readouterr().out


def test_govern_without_arguments_shows_the_engine_help(capsys):
    with pytest.raises(SystemExit) as e:
        main(["govern"])
    assert e.value.code == 0 and "check" in capsys.readouterr().out


def test_draft_writes_files_the_engine_accepts_and_is_deterministic(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    assert main(["draft", os.path.join(FIX, "ai_startup"), "--home", "US-East", "--out", str(a)]) == 0
    assert main(["draft", os.path.join(FIX, "ai_startup"), "--home", "US-East", "--out", str(b)]) == 0
    for f in ("architecture.json", "policy.json"):
        assert (a / f).read_bytes() == (b / f).read_bytes()
    assert main(["govern", "check", str(a / "architecture.json"), str(a / "policy.json"), "--fail-on", "never"]) == 0


def test_draft_never_guesses_a_location_or_an_operator(tmp_path):
    out = tmp_path / "d"
    assert main(["draft", os.path.join(FIX, "ai_startup"), "--home", "AE", "--out", str(out)]) == 0
    nodes = {n["name"]: n for n in json.load(open(out / "architecture.json"))["nodes"]}
    assert nodes["ai_startup"]["jurisdiction"] == "AE"
    assert nodes["OpenAI"]["jurisdiction"] == "unknown"        # the repository does not say where it runs
    assert "operator" not in nodes["OpenAI"]                   # two owners, so no single operator is claimed
    flows = json.load(open(out / "architecture.json"))["flows"]
    assert flows and all(f["data_class"] == "application-data" and "Assumed" in f["note"] for f in flows)


def test_draft_needs_a_home_and_a_real_folder(tmp_path, capsys):
    with pytest.raises(SystemExit):
        main(["draft", os.path.join(FIX, "ai_startup")])
    assert main(["draft", str(tmp_path / "missing"), "--home", "AE"]) == 2


def test_govern_help_reaches_the_engine_and_map_json_lists_providers(capsys):
    with pytest.raises(SystemExit) as e:
        main(["govern", "--help"])
    assert e.value.code == 0 and "check" in capsys.readouterr().out
    assert main(["map", os.path.join(FIX, "ai_startup"), "--json"]) == 0
    got = json.loads(capsys.readouterr().out)
    assert "OpenAI" in got["providers"] and got["signature"] and got["snapshot"]
