"""Where the product gets its intelligence, and proof that it is genuine.

A snapshot is a folder: claims.jsonl, dossiers/, targets.json and SNAPSHOT.json. SNAPSHOT.json names the
snapshot id, the sha256 of every other file, and an Ed25519 signature over all of it, made with a private key
that never leaves AndMaverick. The matching public keys are listed below. A snapshot that is unsigned, signed
by an unknown key, altered, or carrying a file it does not list is refused, and the refusal is loud.

The signature is checked by the `cryptography` package, an established implementation. If it is not installed
the product refuses to read any snapshot rather than skip the check.

The product reads a snapshot and nothing else about the Atlas. This module opens local files only.
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from typing import Optional

from .store import Atlas

FORMAT = 2

# key id -> public key, hex. A release is signed with exactly one of these.
PUBLIC_KEYS: dict = {
    "release-2026-12": "ecad3ed7c8a87837530342004454c66d40b67126e93fc78cecef031a9ca483a8",
}

_PACKAGE = os.path.dirname(os.path.abspath(__file__))
BUNDLED = os.path.join(_PACKAGE, "data", "snapshot")


class SnapshotError(Exception):
    """A snapshot that cannot be trusted. Never swallowed."""


@dataclass(frozen=True)
class Data:
    directory: str
    claims: str
    dossiers: str
    targets: str
    snapshot_id: str
    signed: bool
    key_id: str


def signed_bytes(meta: dict) -> bytes:
    body = {k: v for k, v in meta.items() if k != "signature"}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _sha(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def files_in(root: str) -> list:
    """Every file under root except SNAPSHOT.json. A link of any kind is refused: it could point outside the folder."""
    out = []
    for dirpath, dirs, names in os.walk(root):
        for n in dirs + names:
            if os.path.islink(os.path.join(dirpath, n)):
                raise SnapshotError(f"{root}: {os.path.relpath(os.path.join(dirpath, n), root)} is a link; a snapshot holds plain files only")
        for n in names:
            rel = os.path.relpath(os.path.join(dirpath, n), root).replace(os.sep, "/")
            if rel != "SNAPSHOT.json":
                out.append(rel)
    return sorted(out)


def _plain_name(rel) -> bool:
    return (isinstance(rel, str) and rel != "" and not rel.startswith("/") and "\\" not in rel
            and all(part not in ("", ".", "..") for part in rel.split("/")))


def _check(public: bytes, message: bytes, signature: bytes) -> bool:
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError:
        raise SnapshotError("the 'cryptography' package is required to check the snapshot signature, and it is not installed; run: pip install cryptography") from None
    except (KeyboardInterrupt, SystemExit):
        raise
    except BaseException as e:   # a broken binding can panic instead of raising ImportError
        raise SnapshotError(f"the 'cryptography' package is installed but does not work ({type(e).__name__}); reinstall it with: pip install --upgrade cryptography") from None
    try:
        Ed25519PublicKey.from_public_bytes(public).verify(signature, message)
        return True
    except (InvalidSignature, ValueError):
        return False


def verify(directory: str, keys: Optional[dict] = None) -> dict:
    """Return the snapshot's metadata, or raise SnapshotError saying exactly what is wrong."""
    keys = PUBLIC_KEYS if keys is None else keys
    path = os.path.join(directory, "SNAPSHOT.json")
    if not os.path.exists(path):
        raise SnapshotError(f"{directory}: SNAPSHOT.json is missing")
    try:
        meta = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise SnapshotError(f"{directory}: SNAPSHOT.json cannot be read ({e})") from None
    if not isinstance(meta, dict):
        raise SnapshotError(f"{directory}: SNAPSHOT.json is not a snapshot record")
    if meta.get("format") != FORMAT:
        raise SnapshotError(f"{directory}: unknown snapshot format {meta.get('format')!r}")
    sig, key_id = meta.get("signature"), meta.get("key_id")
    if not sig or not key_id:
        raise SnapshotError(f"{directory}: the snapshot is not signed")
    if not isinstance(sig, str) or not isinstance(key_id, str) or not isinstance(meta.get("files"), dict):
        raise SnapshotError(f"{directory}: SNAPSHOT.json is malformed")
    if key_id not in keys:
        raise SnapshotError(f"{directory}: signed by an unknown key ({key_id})")
    try:
        ok = _check(bytes.fromhex(keys[key_id]), signed_bytes(meta), bytes.fromhex(sig))
    except ValueError:
        ok = False
    if not ok:
        raise SnapshotError(f"{directory}: the signature does not match; this snapshot was not made by its stated key or has been altered")
    listed = meta["files"]
    for rel in listed:
        if not _plain_name(rel):
            raise SnapshotError(f"{directory}: the signed list names {rel!r}, which is not a plain file inside the snapshot")
    for rel in sorted(set(files_in(directory)) - set(listed)):
        raise SnapshotError(f"{directory}: {rel} is not listed in SNAPSHOT.json")
    for rel, digest in sorted(listed.items()):
        full = os.path.join(directory, rel)
        if not os.path.exists(full):
            raise SnapshotError(f"{directory}: {rel} is missing")
        if _sha(full) != digest:
            raise SnapshotError(f"{directory}: {rel} has changed since the snapshot was signed")
    try:
        snap = Atlas.load(os.path.join(directory, "claims.jsonl")).snapshot()
    except (OSError, ValueError) as e:
        raise SnapshotError(f"{directory}: claims.jsonl is not a valid claims log ({e})") from None
    if snap.id != meta.get("snapshot_id") or snap.root != meta.get("root"):
        raise SnapshotError(f"{directory}: claims.jsonl gives snapshot {snap.id}, the signed record says {meta.get('snapshot_id')}")
    return meta


_override: Optional[str] = None
_cache: dict = {}


def use(directory: Optional[str]) -> None:
    """Read this snapshot folder instead of the bundled one (a newer snapshot downloaded on its own)."""
    global _override
    if directory is not None and not str(directory).strip():
        raise SnapshotError("--snapshot was given an empty folder name")
    _override = directory


def current() -> Data:
    if _override:
        return _data(_override, verified=True)
    if os.path.exists(os.path.join(BUNDLED, "SNAPSHOT.json")):
        return _data(BUNDLED, verified=True)
    raise SnapshotError("no snapshot is installed with this product")


def _data(directory: str, verified: bool = True) -> Data:
    key = (directory, verified)
    if key not in _cache:
        meta = verify(directory)
        sid, signed, kid = meta["snapshot_id"], True, meta["key_id"]
        _cache[key] = Data(directory, os.path.join(directory, "claims.jsonl"), os.path.join(directory, "dossiers"),
                           os.path.join(directory, "targets.json"), sid, signed, kid)
    return _cache[key]


def claims_path() -> str:
    return current().claims


def dossiers_dir() -> str:
    return current().dossiers


def targets_path() -> str:
    return current().targets
