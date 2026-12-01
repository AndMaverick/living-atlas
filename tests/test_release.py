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

from living_atlas import snapshot  # noqa: E402
from living_atlas.model import Claim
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
    import private_atlas
    private_atlas.install()
    yield
    private_atlas.install()


# --- the signature -----------------------------------------------------------------------------------

def test_the_signature_check_matches_the_rfc_8032_first_vector():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    seed = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    key = Ed25519PrivateKey.from_private_bytes(seed)
    pub = ss._raw_public(key)
    assert pub == "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
    sig = key.sign(b"")
    assert sig.hex() == ("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
                         "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")
    assert snapshot._check(bytes.fromhex(pub), b"", sig)


def test_the_signature_check_rejects_bad_input():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    key = Ed25519PrivateKey.generate()
    pub, msg = bytes.fromhex(ss._raw_public(key)), b"hello"
    sig = key.sign(msg)
    assert snapshot._check(pub, msg, sig)
    assert not snapshot._check(pub, msg + b"x", sig)
    assert not snapshot._check(pub, msg, sig[:-1])
    assert not snapshot._check(pub[:-1], msg, sig)
    assert not snapshot._check(pub, msg, bytes([sig[0] ^ 1]) + sig[1:])


def test_the_signing_tool_and_the_product_agree_on_the_signed_bytes():
    meta = {"b": 1, "a": "é", "signature": "x"}
    assert ss.signed_bytes(meta) == snapshot.signed_bytes(meta)


def test_a_missing_crypto_library_stops_verification(signed, monkeypatch):
    monkeypatch.setitem(sys.modules, "cryptography", None)
    monkeypatch.setitem(sys.modules, "cryptography.exceptions", None)
    with pytest.raises(snapshot.SnapshotError, match="pip install cryptography"):
        snapshot.verify(signed["dir"], signed["keys"])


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
    keep, held = es.shippable([c for c in private.believed() if c.status != "inferred"])
    assert len(shipped) == len(keep) and len(held) == 8
    assert sum(1 for c in keep if c.subject == "org:anthropic" and c.predicate == "runs_on") == 3  # restored from Anthropic's own list
    assert all(c.status != "inferred" for c in keep)
    assert {r["recorded_at"] for r in shipped} == {private.snapshot().known_at}
    for r in shipped:
        assert set(r["attrs"]) <= {"basis", *es.KEEP_ATTRS}
        assert ";" not in r["attrs"].get("basis", "")
        assert not r["derived_from"] and not r["backfilled"]
        assert r["sources"], "citations ship"
    names = os.listdir(signed["dir"])
    assert sorted(names) == ["SNAPSHOT.json", "claims.jsonl", "dossiers", "targets.json"]
    for name in os.listdir(os.path.join(signed["dir"], "dossiers")):
        d = json.load(open(os.path.join(signed["dir"], "dossiers", name)))
        assert "unresolved" not in d
        assert {v["reason"] for v in d["relationships"].values()} <= {es.GAP_TEXT, es.NOT_DISCLOSED_TEXT}
    meta = json.load(open(os.path.join(signed["dir"], "SNAPSHOT.json")))
    assert "source_snapshot" not in meta and "atlas_claim" not in open(os.path.join(signed["dir"], "claims.jsonl")).read()
    trace = json.load(open(signed["dir"] + ".trace.json"))               # beside the snapshot, never inside it
    assert trace["private_snapshot"] == private.snapshot().id and set(trace["claims"].values()) == {c.id for c in keep}


def _reference_without_withheld(tmp) -> str:
    """The private Atlas minus the claims the shipping rule withholds: what the reduced snapshot should agree with."""
    import shutil
    src = os.path.dirname(PRIVATE_CLAIMS)
    dst = str(tmp / "reference")
    if not os.path.exists(dst):
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("sources"))
        keep, held = es.shippable([c for c in Atlas.load(PRIVATE_CLAIMS).believed() if c.status != "inferred"])
        gone = {c.id for c in held}
        lines = [x for x in open(PRIVATE_CLAIMS, encoding="utf-8") if x.strip() and Claim.from_dict(json.loads(x)).id not in gone]
        open(os.path.join(dst, "claims.jsonl"), "w", encoding="utf-8").writelines(lines)
    return dst


@pytest.mark.parametrize("fixture", ["ai_startup", "enterprise_app", "sovereign_app", "adversarial_app"])
def test_the_reduced_snapshot_gives_the_same_findings_as_the_full_atlas(signed, fixture, capsys, monkeypatch):
    from living_atlas import cli
    monkeypatch.setattr(snapshot, "PUBLIC_KEYS", dict(snapshot.PUBLIC_KEYS, **signed["keys"]))
    repo = os.path.join(FIXTURES, fixture)

    ref = _reference_without_withheld(signed["tmp"])

    def run(*cmd, use=None):
        snapshot._cache.clear()
        snapshot._cache[(ref, True)] = snapshot.Data(ref, os.path.join(ref, "claims.jsonl"), os.path.join(ref, "dossiers"),
                                                     os.path.join(ref, "targets.json"), "working", False, "")
        snapshot._override = ref
        args = (["--snapshot", use] if use else []) + list(cmd)
        assert cli.main(args) == 0
        return capsys.readouterr().out

    for cmd in (["exposure", repo], ["fingerprint", repo]):
        full, reduced = run(*cmd), run(*cmd, use=signed["dir"])
        strip = lambda t: "\n".join(x for x in t.splitlines() if "snapshot" not in x)  # noqa: E731
        assert strip(full) == strip(reduced)
    reduced_cov = run("coverage", use=signed["dir"]).splitlines()
    assert run("coverage").splitlines()[-2] == reduced_cov[-2]
    assert "signature verified (test-key)" in reduced_cov[-1]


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
    br.build(out, signed["dir"], "0.0.0-rc-test", keys=signed["keys"])
    return out


def test_the_package_holds_only_what_is_listed(release):
    files = br._walk(release)
    assert files and all(br._allowed(f) for f in files)
    assert "living_atlas/evidence.py" not in files
    assert not any(f.startswith(("tools", "docs", "tests", "living_atlas/data/atlas")) for f in files)
    assert br.audit(release, {"test-key": "00" * 32}) != []          # a wrong key is caught


def test_a_final_release_refuses_an_unset_licence(signed, release, tmp_path):
    assert br.audit(release, signed["keys"]) != []                       # a final release is stricter than a candidate
    assert br.audit(release, signed["keys"], allow_placeholders=True) == []
    with pytest.raises(SystemExit, match="placeholder"):
        br.build(str(tmp_path / "final"), signed["dir"], "1.0.0", keys=signed["keys"])


def test_the_package_ships_a_licence_and_names_no_bundled_third_party_code(release):
    for name in ("LICENSE.txt", "THIRD_PARTY.txt", "requirements.txt"):
        assert os.path.exists(os.path.join(release, name))
    assert open(os.path.join(release, "requirements.txt")).read().split() == ["cryptography"]
    assert "No third party code is included" in open(os.path.join(release, "THIRD_PARTY.txt")).read()


def test_the_audit_catches_a_leak(signed, release, tmp_path):
    keys = signed["keys"]
    assert br.audit(release, keys, allow_placeholders=True) == []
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
    works = subprocess.run([exe, "-c", "from cryptography.exceptions import InvalidSignature"], capture_output=True)
    if works.returncode != 0:
        pytest.skip(f"{python} here has no working cryptography package")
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


# --- the key backup -----------------------------------------------------------------------------------

import key_backup as kb  # noqa: E402


def test_a_key_backup_round_trips_and_hides_the_key(tmp_path):
    keyfile = str(tmp_path / "k.key")
    ss.keygen(keyfile)
    plain = open(keyfile, "rb").read()
    blob = kb.encrypt(plain, "a long enough passphrase")
    assert b"PRIVATE KEY" not in blob and plain not in blob
    assert kb.decrypt(blob, "a long enough passphrase") == plain
    assert ss._raw_public(ss.load_key(keyfile))        # the original is untouched


def test_a_key_backup_fails_closed(tmp_path):
    blob = kb.encrypt(b"secret material", "a long enough passphrase")
    with pytest.raises(SystemExit, match="wrong passphrase"):
        kb.decrypt(blob, "a different long passphrase")
    with pytest.raises(SystemExit, match="altered"):
        kb.decrypt(blob[:-1] + bytes([blob[-1] ^ 1]), "a long enough passphrase")
    with pytest.raises(SystemExit, match="not a key backup"):
        kb.decrypt(b"nothing", "a long enough passphrase")
    with pytest.raises(SystemExit, match="16 characters"):
        kb.encrypt(b"x", "short")


def test_there_is_no_unsigned_fallback(tmp_path):
    """The working Atlas sits in this repository, yet the product itself will not read it."""
    snapshot.use(None)
    snapshot._cache.clear()
    assert not os.path.exists(snapshot.BUNDLED)
    with pytest.raises(snapshot.SnapshotError, match="no snapshot is installed"):
        snapshot.current()


def test_a_linked_file_or_folder_in_a_snapshot_is_refused(signed, tmp_path):
    d = _copy(signed, tmp_path)
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    (outside / "zzz.json").write_text("{}")
    os.rename(os.path.join(d, "dossiers"), str(tmp_path / "moved"))
    os.symlink(str(tmp_path / "moved"), os.path.join(d, "dossiers"))
    with pytest.raises(snapshot.SnapshotError, match="link"):
        snapshot.verify(d, signed["keys"])


def test_an_empty_snapshot_argument_is_refused():
    with pytest.raises(snapshot.SnapshotError, match="empty"):
        snapshot.use("  ")


def test_a_final_build_needs_the_governing_law_and_uses_it(signed, tmp_path):
    out = str(tmp_path / "final")
    with pytest.raises(SystemExit):
        br.build(out, signed["dir"], "1.0.0", keys=signed["keys"])
    r = br.build(str(tmp_path / "final2"), signed["dir"], "1.0.0", keys=signed["keys"],
                 governing_law="These terms are governed by the law of the place counsel names.")
    text = open(os.path.join(str(tmp_path / "final2"), "LICENSE.txt")).read()
    assert "governed by the law of the place counsel names." in text and "[GOVERNING LAW" not in text
    assert r["version"] == "1.0.0"
