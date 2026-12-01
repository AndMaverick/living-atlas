# Release signing key: custody, rotation and recovery

The release key signs every snapshot. Customers' copies of the product trust it through the public key in `living_atlas/snapshot.py` (`PUBLIC_KEYS`).

## Where things are

| Item | Where | Notes |
| --- | --- | --- |
| Private key `release-2026-12` | AndMaverick's computer, `~/.config/andmaverick/signing`, mode 600 | Never in a repository, a workflow, a snapshot or a release |
| Encrypted backup | Google Drive, file `andmaverick-release-2026-12.key.enc`, and a copy beside the key | scrypt and AES-256-GCM. Useless without the passphrase |
| Backup passphrase | AndMaverick's password manager only | Not written anywhere in this repository. Lost passphrase means lost backup |
| Public key | `living_atlas/snapshot.py` | Safe to publish |
| Signing and backup tools | `tools/sign_snapshot.py`, `tools/key_backup.py` | Self contained, need only the `cryptography` package |

## Restore from the backup

On a machine with Python and `cryptography`:

`KEY_PASSPHRASE=... python3 tools/key_backup.py decrypt andmaverick-release-2026-12.key.enc release-2026-12.key`

Then `python3 tools/sign_snapshot.py pubkey release-2026-12.key` must print the public key in `PUBLIC_KEYS`. If it does not, stop: the wrong file was restored.

## Routine rotation

Do this on a schedule AndMaverick sets, and whenever a key has been exposed to a machine that is no longer trusted.

1. Generate the new key on the trusted machine: `python3 tools/sign_snapshot.py keygen NEWKEYFILE`. Back it up with `tools/key_backup.py`, in a second location, before using it.
2. Add its public key to `PUBLIC_KEYS` under a new id such as `release-2027-06`, keeping the old key. Cut and sign a product release containing both. Customers who install it trust both keys.
3. Sign snapshots with the new key from then on. Snapshots signed by the old key still verify in releases that keep the old public key.
4. After enough customers hold a release with both keys, ship a release that removes the old public key. Snapshots signed only by the old key are refused from then on, which is the point.
5. Keep the old private key's encrypted backup for the period you may need to re-sign, then destroy it.

## If the key is exposed

Treat any copy of the private key outside AndMaverick's control as a compromise.

1. Generate a new key at once and back it up.
2. Cut a product release that carries only the new public key. Do not keep the exposed key in `PUBLIC_KEYS`.
3. Re-sign the current snapshot with the new key and publish both through the marketplace as an update.
4. Tell customers to update. There is no way to switch the old key off in copies already installed, because the product makes no network calls. Until a customer updates, their copy still accepts snapshots signed by the exposed key. That is the cost of a product that never calls home, and the reason the key's custody matters.

## If the key is lost

If the machine and every backup are gone and the passphrase is lost, no new snapshot can be signed with `release-2026-12`. Existing customer copies keep working with the snapshot they hold. Generate a new key and follow the exposed key steps 1 to 3, as a release that replaces the public key.
