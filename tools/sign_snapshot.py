"""Keys and signatures for snapshots. Private research environment only; the product never contains this file.

    python3 tools/sign_snapshot.py keygen KEYFILE        write a new secret key (mode 600), print the public key
    python3 tools/sign_snapshot.py sign SNAPDIR KEYFILE KEYID    sign SNAPDIR/SNAPSHOT.json

The secret key is 32 random bytes in hex. It is never written into a snapshot, a repository or a release.
Only the public key goes into the product (living_atlas/snapshot.py, PUBLIC_KEYS).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from living_atlas import ed25519 as ed  # noqa: E402
from living_atlas.snapshot import signed_bytes  # noqa: E402


def _expand(seed: bytes) -> tuple:
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def public_key(seed: bytes) -> bytes:
    a, _ = _expand(seed)
    return ed.compress(ed.mul(a, ed.G))


def sign(seed: bytes, message: bytes) -> bytes:
    a, prefix = _expand(seed)
    pub = ed.compress(ed.mul(a, ed.G))
    r = ed._h(prefix + message) % ed.Q
    big_r = ed.compress(ed.mul(r, ed.G))
    k = ed._h(big_r + pub + message) % ed.Q
    s = (r + k * a) % ed.Q
    return big_r + int.to_bytes(s, 32, "little")


def keygen(path: str) -> str:
    if os.path.exists(path):
        raise SystemExit(f"{path} exists; a key is never overwritten")
    seed = os.urandom(32)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(seed.hex() + "\n")
    return public_key(seed).hex()


def sign_snapshot(snapdir: str, keyfile: str, key_id: str) -> dict:
    seed = bytes.fromhex(open(keyfile).read().strip())
    path = os.path.join(snapdir, "SNAPSHOT.json")
    meta = json.load(open(path, encoding="utf-8"))
    meta.pop("signature", None)
    meta["key_id"] = key_id
    meta["signature"] = sign(seed, signed_bytes(meta)).hex()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1, sort_keys=True)
        f.write("\n")
    return meta


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    if len(a) == 2 and a[0] == "keygen":
        print(keygen(a[1]))
        return 0
    if len(a) == 4 and a[0] == "sign":
        m = sign_snapshot(a[1], a[2], a[3])
        print(f"signed {m['snapshot_id']} with key {m['key_id']}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
