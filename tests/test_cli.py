import json

from living_atlas.cli import main as product_main
import atlas_log
from test_store import acquisition_atlas


def run(capsys, *args):
    code = atlas_log.main(list(args))
    out = capsys.readouterr()
    return code, out.out, out.err


def test_verify_as_of_chain_and_changes(tmp_path, capsys):
    path = str(tmp_path / "atlas.jsonl")
    acquisition_atlas().save(path)
    code, out, _ = run(capsys, "verify", path)
    assert code == 0 and json.loads(out)["claims"] == 5
    code, out, _ = run(capsys, "as-of", path, "--valid", "2025-07-01", "--predicate", "owns")
    assert code == 0 and [r["claim"] for r in json.loads(out)] == ["org:co3 owns org:co2"]
    code, out, _ = run(capsys, "chain", path, "org:co2", "--valid", "2025-07-01")
    tree = json.loads(out)
    assert code == 0 and tree["owners"][0]["owner"]["org"] == "org:co3" and tree["owners"][0]["share"] == 0.51
    code, out, _ = run(capsys, "changes", path, "--known-from", "2025-01-01", "--known-to", "2025-12-31")
    assert code == 0 and len(json.loads(out)["added"]) == 2


def test_bad_input_exits_2_with_a_message(tmp_path, capsys):
    bad = tmp_path / "bad.jsonl"
    bad.write_text('{"kind":"claim"}\n')
    code, _, err = run(capsys, "verify", str(bad))
    assert code == 2 and "line 1" in err
    code, _, err = run(capsys, "verify", str(tmp_path / "missing.jsonl"))
    assert code == 2
    path = str(tmp_path / "ok.jsonl")
    acquisition_atlas().save(path)
    code, _, err = run(capsys, "as-of", path, "--valid", "2025-13-01")
    assert code == 2
