"""Keys and signatures for snapshots. Private research environment only; the product never contains this file.

    python3 tools/sign_snapshot.py keygen KEYFILE                  write a new private key (PEM, mode 600), print the public key
    python3 tools/sign_snapshot.py pubkey KEYFILE                  print the public key of a key file
    python3 tools/sign_snapshot.py sign SNAPDIR KEYFILE KEYID      sign SNAPDIR/SNAPSHOT.json

Signing is Ed25519 from the `cryptography` package. The private key lives outside every repository and is
never written into a snapshot or a release. Only the public key goes into the product
(living_atlas/snapshot.py, PUBLIC_KEYS). This file depends on nothing else in the repository, so it can run
on the machine that holds the key.
"""
from __future__ import annotations

import json
import os
import sys

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def signed_bytes(meta: dict) -> bytes:
    """The bytes that are signed: the record without its signature, canonical JSON. Must equal living_atlas.snapshot.signed_bytes."""
    body = {k: v for k, v in meta.items() if k != "signature"}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _raw_public(key: Ed25519PrivateKey) -> str:
    return key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()


def load_key(path: str) -> Ed25519PrivateKey:
    key = serialization.load_pem_private_key(open(path, "rb").read(), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise SystemExit(f"{path} is not an Ed25519 private key")
    return key


def keygen(path: str) -> str:
    if os.path.exists(path):
        raise SystemExit(f"{path} exists; a key is never overwritten")
    key = Ed25519PrivateKey.generate()
    pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(pem)
    return _raw_public(key)


def sign_snapshot(snapdir: str, keyfile: str, key_id: str) -> dict:
    key = load_key(keyfile)
    path = os.path.join(snapdir, "SNAPSHOT.json")
    meta = json.load(open(path, encoding="utf-8"))
    meta.pop("signature", None)
    meta["key_id"] = key_id
    meta["signature"] = key.sign(signed_bytes(meta)).hex()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1, sort_keys=True)
        f.write("\n")
    return meta


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    if len(a) == 2 and a[0] == "keygen":
        print(keygen(a[1]))
        return 0
    if len(a) == 2 and a[0] == "pubkey":
        print(_raw_public(load_key(a[1])))
        return 0
    if len(a) == 4 and a[0] == "sign":
        m = sign_snapshot(a[1], a[2], a[3])
        print(f"signed {m['snapshot_id']} with key {m['key_id']}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
