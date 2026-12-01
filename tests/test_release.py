"""Signing, the reduced snapshot, external loading, and the commercial package built from a clean install."""
import json
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build_release as br  # noqa: E402
import export_snapshot as es  # noqa: E402
import sign_snapshot as ss  # noqa: E402

from living_atlas import ed25519 as ed  # noqa: E402
from living_atlas import snapshot  # noqa: E402
from living_atlas.store import Atlas  # noqa: E402

FIXTURES = os.path.join(HERE, "fixtures")
PRIVATE_CLAIMS = os.path.join(ROOT, "living_atlas", "data", "atlas", "claims.jsonl")


@pytest.fixture(scope="module")
def signed(tmp_path_factory):
    d = tmp_path_factory.mktemp("rel")
    keyfile = str(d / "test.key")
    pub = ss.keygen(keyfile)
    out = str(d / "snap")
    meta = es.export(out, key=keyfile, key_id="test-key")
    return {"dir": out, "meta": meta, "keys": {"test-key": pub}, "pub": pub, "tmp": d}


@pytest.fixture(autouse=True)
def _reset_snapshot():
    snapshot.use(None)
    yield
    snapshot.use(None)


# --- the signature -----------------------------------------------------------------------------------

def test_ed25519_matches_the_rfc_8032_first_vector():
    seed = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    pub = ss.public_key(seed)
    assert pub.hex() == "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
    sig = ss.sign(seed, b"")
    assert sig.hex() == ("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
                         "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")
    assert ed.verify(pub, b"", sig)


def test_ed25519_agrees_with_an_independent_library():
    crypto = pytest.importorskip("cryptography.hazmat.primitives.asymmetric.ed25519")
    from cryptography.hazmat.primitives import serialization
    for i in range(5):
        seed = os.urandom(32)
        msg = os.urandom(i * 37)
        key = crypto.Ed25519PrivateKey.from_private_bytes(seed)
        pub = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        assert ss.public_key(seed) == pub
        assert ss.sign(seed, msg) == key.sign(msg)
        assert ed.verify(pub, msg, key.sign(msg))
        assert not ed.verify(pub, msg + b"x", key.sign(msg))


def test_ed25519_rejects_malformed_input():
    seed = bytes(range(32))
    pub, msg = ss.public_key(seed), b"hello"
    sig = ss.sign(seed, msg)
    assert ed.verify(pub, msg, sig)
    assert not ed.verify(pub, msg, sig[:-1])
    assert not ed.verify(pub[:-1], msg, sig)
    assert not ed.verify(pub, msg, sig[:32] + (ed.Q).to_bytes(32, "little"))   # S out of range
    assert not ed.verify(pub, msg, bytes([sig[0] ^ 1]) + sig[1:])


# --- the reduced snapshot ----------------------------------------------------------------------------

def test_a_signed_snapshot_verifies(signed):
    assert snapshot.verify(signed["dir"], signed["keys"])["key_id"] == "test-key"


def test_the_built_in_keys_do_not_accept_a_foreign_signature(signed):
    with pytest.raises(snapshot.SnapshotError, match="unknown key"):
        snapshot.verify(signed["dir"])


def _copy(signed, tmp_path):
    out = str(tmp_path / "copy")
    shutil.copytree(signed["dir"], out)
    return out


def test_every_kind_of_tampering_is_refused(signed, tmp_path):
    k = signed["keys"]
    d = _copy(signed, tmp_path)
    with open(os.path.join(d, "targets.json"), "a") as f:
        f.write(" ")
    with pytest.raises(snapshot.SnapshotError, match="has changed"):
        snapshot.verify(d, k)
    d = _copy(signed, tmp_path / "b")
    open(os.path.join(d, "extra.txt"), "w").write("x")
    with pytest.raises(snapshot.SnapshotError, match="not listed"):
        snapshot.verify(d, k)
    d = _copy(signed, tmp_path / "c")
    os.remove(os.path.join(d, "targets.json"))
    with pytest.raises(snapshot.SnapshotError, match="missing"):
        snapshot.verify(d, k)
    d = _copy(signed, tmp_path / "d")
    meta = json.load(open(os.path.join(d, "SNAPSHOT.json")))
    meta["claims"] = 1                      # editing the signed record itself
    json.dump(meta, open(os.path.join(d, "SNAPSHOT.json"), "w"))
    with pytest.raises(snapshot.SnapshotError, match="signature"):
        snapshot.verify(d, k)
    d = _copy(signed, tmp_path / "e")
    meta = json.load(open(os.path.join(d, "SNAPSHOT.json")))
    meta.pop("signature")
    json.dump(meta, open(os.path.join(d, "SNAPSHOT.json"), "w"))
    with pytest.raises(snapshot.SnapshotError, match="not signed"):
        snapshot.verify(d, k)


def test_replacing_the_claims_and_re_hashing_still_fails_without_the_key(signed, tmp_path):
    d = _copy(signed, tmp_path)
    claims = os.path.join(d, "claims.jsonl")
    lines = open(claims).read().splitlines()
    open(claims, "w").write("\n".join(lines[1:]) + "\n")           # drop a claim
    meta = json.load(open(os.path.join(d, "SNAPSHOT.json")))
    meta["files"]["claims.jsonl"] = snapshot._sha(claims)           # an attacker fixes the hash list...
    json.dump(meta, open(os.path.join(d, "SNAPSHOT.json"), "w"))
    with pytest.raises(snapshot.SnapshotError, match="signature"):  # ...but cannot sign
        snapshot.verify(d, signed["keys"])


def test_the_snapshot_withholds_history_and_research_notes(signed):
    private = Atlas.load(PRIVATE_CLAIMS)
    believed = {c.id: c for c in private.believed()}
    shipped = [json.loads(x) for x in open(os.path.join(signed["dir"], "claims.jsonl"))]
    assert len(shipped) == len(believed)
    assert {r["recorded_at"] for r in shipped} == {private.snapshot().known_at}
    for r in shipped:
        assert r["attrs"]["atlas_claim"] in believed                       # traceable by AndMaverick
        assert set(r["attrs"]) <= {"atlas_claim", "basis", *es.KEEP_ATTRS}
        assert ";" not in r["attrs"].get("basis", "")
        assert not r["derived_from"] and not r["backfilled"]
        assert r["sources"], "citations ship"
    names = os.listdir(signed["dir"])
    assert sorted(names) == ["SNAPSHOT.json", "claims.jsonl", "dossiers", "targets.json"]
    for name in os.listdir(os.path.join(signed["dir"], "dossiers")):
        d = json.load(open(os.path.join(signed["dir"], "dossiers", name)))
        assert "unresolved" not in d
        assert {v["reason"] for v in d["relationships"].values()} <= {es.GAP_TEXT, es.NOT_DISCLOSED_TEXT}
    assert json.load(open(os.path.join(signed["dir"], "SNAPSHOT.json")))["source_snapshot"] == private.snapshot().id


@pytest.mark.parametrize("fixture", ["ai_startup", "enterprise_app", "sovereign_app", "adversarial_app"])
def test_the_reduced_snapshot_gives_the_same_findings_as_the_full_atlas(signed, fixture, capsys, monkeypatch):
    from living_atlas import cli
    monkeypatch.setattr(snapshot, "PUBLIC_KEYS", dict(snapshot.PUBLIC_KEYS, **signed["keys"]))
    repo = os.path.join(FIXTURES, fixture)

    def run(*cmd, use=None):
        snapshot._cache.clear()
        args = (["--snapshot", use] if use else []) + list(cmd)
        assert cli.main(args) == 0
        return capsys.readouterr().out

    for cmd in (["exposure", repo], ["fingerprint", repo]):
        full, reduced = run(*cmd), run(*cmd, use=signed["dir"])
        strip = lambda t: "\n".join(x for x in t.splitlines() if "snapshot" not in x)  # noqa: E731
        assert strip(full) == strip(reduced)
    assert run("coverage").splitlines()[-1] == run("coverage", use=signed["dir"]).splitlines()[-1]


def test_a_refused_snapshot_stops_the_command_loudly(signed, tmp_path, capsys):
    from living_atlas import cli
    d = _copy(signed, tmp_path)            # valid, but signed by a key the product does not know
    snapshot._cache.clear()
    assert cli.main(["--snapshot", d, "exposure", os.path.join(FIXTURES, "ai_startup")]) == 2
    err = capsys.readouterr().err
    assert "unknown key" in err and "nothing was read" in err


# --- the commercial package --------------------------------------------------------------------------

@pytest.fixture(scope="module")
def release(signed, tmp_path_factory):
    out = str(tmp_path_factory.mktemp("pkg") / "skill")
    br.build(out, signed["dir"], "test", keys=signed["keys"])
    return out


def test_the_package_holds_only_what_is_listed(release):
    files = br._walk(release)
    assert files and all(br._allowed(f) for f in files)
    assert "living_atlas/evidence.py" not in files
    assert not any(f.startswith(("tools", "docs", "tests", "living_atlas/data/atlas")) for f in files)
    assert br.audit(release, {"test-key": "00" * 32}) != []          # a wrong key is caught


def test_the_audit_catches_a_leak(signed, release, tmp_path):
    keys = signed["keys"]
    assert br.audit(release, keys) == []
    leaky = str(tmp_path / "leaky")
    shutil.copytree(release, leaky)
    extract = os.path.join(ROOT, "living_atlas", "data", "atlas", "sources", "openai_subprocessors.txt")
    line = next(x for x in open(extract, encoding="utf-8").read().splitlines() if len(x.split()) > 12)
    open(os.path.join(leaky, "SKILL.md"), "a").write("\n" + line + "\n")
    assert any("private research file" in p for p in br.audit(leaky, keys))
    shutil.rmtree(os.path.join(leaky))
    shutil.copytree(release, leaky)
    open(os.path.join(leaky, "living_atlas", "evidence.py"), "w").write("x = 1\n")
    open(os.path.join(leaky, "living_atlas", "cli.py"), "a").write("\nimport socket\n")
    open(os.path.join(leaky, "NOTES.md"), "w").write("Co-Authored-By: someone\n")
    found = "\n".join(br.audit(leaky, keys))
    assert "evidence.py: not on the list" in found
    assert "cli.py: imports a module that could reach a network" in found
    assert "NOTES.md: not on the list" in found


def _env():
    return {"PATH": os.environ.get("PATH", ""), "HOME": os.environ.get("HOME", "")}      # no PYTHONPATH


def _clean_install(release, signed, tmp_path):
    """A copy of the package with the test key trusted, the only difference from what a customer holds."""
    root = str(tmp_path / "customer")
    shutil.copytree(release, root)
    p = os.path.join(root, "living_atlas", "snapshot.py")
    s = open(p).read().replace("PUBLIC_KEYS: dict = {", "PUBLIC_KEYS: dict = {\n    \"test-key\": \"%s\"," % signed["pub"], 1)
    open(p, "w").write(s)
    return root


@pytest.mark.parametrize("python", ["python3.11", "python3.12", "python3.13"])
def test_a_clean_install_runs_without_the_atlas(release, signed, tmp_path, python):
    exe = shutil.which(python)
    if not exe:
        pytest.skip(f"{python} is not installed here")
    root = _clean_install(release, signed, tmp_path)
    where = subprocess.run([exe, "-c", "import living_atlas,sys;print(living_atlas.__file__)"], cwd=root, env=_env(), capture_output=True, text=True)
    assert where.stdout.strip().startswith(root), where.stderr
    repo = os.path.join(FIXTURES, "ai_startup")
    run = subprocess.run([exe, "-m", "living_atlas", "exposure", repo], cwd=root, env=_env(), capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    assert signed["meta"]["snapshot_id"] in run.stdout
    out = str(tmp_path / "page.html")
    page = subprocess.run([exe, "-m", "living_atlas", "map", repo, "--out", out], cwd=root, env=_env(), capture_output=True, text=True)
    assert page.returncode == 0 and signed["meta"]["snapshot_id"] in open(out).read()
    assert not os.path.exists(os.path.join(root, "living_atlas", "data", "atlas"))


def test_a_clean_install_makes_no_network_call(release, signed, tmp_path):
    root = _clean_install(release, signed, tmp_path)
    code = (
        "import socket\n"
        "def deny(*a, **k): raise SystemExit('network call attempted')\n"
        "socket.socket.connect = deny; socket.create_connection = deny; socket.getaddrinfo = deny\n"
        "from living_atlas import cli\n"
        f"raise SystemExit(cli.main(['map', {os.path.join(FIXTURES, 'ai_startup')!r}, '--out', {str(tmp_path / 'p.html')!r}]))\n"
    )
    run = subprocess.run([sys.executable, "-c", code], cwd=root, env=_env(), capture_output=True, text=True)
    assert run.returncode == 0, run.stderr + run.stdout


def test_a_tampered_install_refuses_to_run(release, signed, tmp_path):
    root = _clean_install(release, signed, tmp_path)
    with open(os.path.join(root, "living_atlas", "data", "snapshot", "claims.jsonl"), "a") as f:
        f.write("\n")
    run = subprocess.run([sys.executable, "-m", "living_atlas", "exposure", os.path.join(FIXTURES, "ai_startup")], cwd=root, env=_env(), capture_output=True, text=True)
    assert run.returncode == 2
    assert "has changed since the snapshot was signed" in run.stderr
