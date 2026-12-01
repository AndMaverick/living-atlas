"""Encrypt and decrypt a copy of the release signing key for safekeeping. Runs on the machine that holds the key.

    KEY_PASSPHRASE=... python3 tools/key_backup.py encrypt KEYFILE OUTFILE
    KEY_PASSPHRASE=... python3 tools/key_backup.py decrypt BACKUPFILE OUTFILE

The passphrase is read from the environment so it is never on a command line or in a file. The backup is
scrypt (n=2**17, r=8, p=1) to derive a key, then AES-256-GCM, from the `cryptography` package. A wrong
passphrase or any change to the file fails the decryption. Self contained, like sign_snapshot.py.
"""
from __future__ import annotations

import os
import sys

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC = b"AMKB1"
N, R, P = 2**17, 8, 1


def _derive(passphrase: str, salt: bytes) -> bytes:
    return Scrypt(salt=salt, length=32, n=N, r=R, p=P).derive(passphrase.encode("utf-8"))


def encrypt(plain: bytes, passphrase: str) -> bytes:
    if len(passphrase) < 16:
        raise SystemExit("the passphrase must be at least 16 characters")
    salt, nonce = os.urandom(16), os.urandom(12)
    return MAGIC + salt + nonce + AESGCM(_derive(passphrase, salt)).encrypt(nonce, plain, MAGIC)


def decrypt(blob: bytes, passphrase: str) -> bytes:
    if blob[:5] != MAGIC or len(blob) < 5 + 16 + 12 + 16:
        raise SystemExit("this is not a key backup")
    salt, nonce, body = blob[5:21], blob[21:33], blob[33:]
    try:
        return AESGCM(_derive(passphrase, salt)).decrypt(nonce, body, MAGIC)
    except InvalidTag:
        raise SystemExit("wrong passphrase, or the backup has been altered") from None


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    phrase = os.environ.get("KEY_PASSPHRASE", "")
    if len(a) != 3 or a[0] not in ("encrypt", "decrypt") or not phrase:
        print(__doc__)
        return 2
    data = open(a[1], "rb").read()
    out = encrypt(data, phrase) if a[0] == "encrypt" else decrypt(data, phrase)
    fd = os.open(a[2], os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
