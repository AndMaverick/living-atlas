# Decision: the Living Atlas and sovereign.map are separate systems

Status: decided by AndMaverick, 2026-12-01. Implemented in part. The open items are listed at the end.

## The decision

The Living Atlas is private research infrastructure. sovereign.map is commercial software. They meet at one place only: a versioned snapshot, cut from the Atlas and received by the product as a folder of files. The product never reaches back into the Atlas, and the Atlas never learns anything about the product's users.

| | Living Atlas | sovereign.map |
| --- | --- | --- |
| What it is | Corporate intelligence, historical records, source monitoring, evidence archives, versioned snapshots | A local scanner that reads a repository and reports where its providers sit |
| Who sees it | AndMaverick only | Customers |
| Where it runs | A private, persistent research environment under AndMaverick's control | The customer's own machine |
| Network | Needs it, to read sources | None, ever, during analysis |
| What it holds | Saved source extracts, the observation log, evidence packages, findings, the acquisition manifest, the claims log | Scanner code and the latest snapshot |
| How it changes | Scheduled source observations, research sessions | A new skill version carrying a newer snapshot |

The same boundary serves The Dispatch, executive intelligence and later products. Each receives snapshots. None writes to the Atlas.

## Commercial principle

AndMaverick owns the intelligence infrastructure and sells access to its value. Anything distributed for local execution is extractable by the buyer, so the snapshot is reduced by design. Broader access to the Atlas is reserved for a future commercial intelligence product. Its pricing and packaging are not set today.

| Component | $40 skill | Private Atlas |
| --- | --- | --- |
| Repository analysis | Yes | |
| Sovereignty Fingerprint | Yes | |
| Corporate relationship findings | Yes | Yes |
| Supporting source citations (url, kind of document, date read, document hash) | Yes | Yes |
| Complete claims database, with history and research notes | | Yes |
| Archived primary documents and saved extracts | | Yes |
| Complete historical records (what was believed when, what was retired) | | Yes |
| Research methodology and tooling (evidence scoring, review, archive, manifest, build) | | Yes |

## The snapshot contract

A snapshot is one folder, cut by `tools/export_snapshot.py export` and signed with Ed25519 by `tools/sign_snapshot.py`:

| File | What it holds |
| --- | --- |
| `claims.jsonl` | The relationships the product shows, each with status and source citations. Only claims believed at the cut. Every claim carries the snapshot date as its recorded time, so the order of discovery is not shipped. Basis notes are cut to their first clause. Evidence scores, specificity, derivation links and research notes are left out. |
| `dossiers/` | Per provider research state (documented, not disclosed, not yet documented). The reasons and open questions are replaced by standard wording. |
| `targets.json` | The provider list and how each maps to an organisation. |
| `SNAPSHOT.json` | Format, snapshot id, claim count, the private snapshot it was cut from, the sha256 of every other file, the key id and the signature. |

Each shipped claim carries `atlas_claim`, the id of its full private record, so AndMaverick can trace any citation back. The snapshot id is a different hash from the private one, because the shipped claims differ. A citation made by a customer names the shipped snapshot, and the private snapshot it came from is in `SNAPSHOT.json`.

The product's own findings were compared against the full Atlas on the four fixture repositories: identical, apart from the snapshot id and the research notes in a dossier.

Never in the package: `sources/` extracts, `OBSERVATIONS.jsonl`, `docs/`, `tests/`, `tools/`, `evidence.py`, the working `data/atlas/` folder, and any key. `tools/build_release.py` copies only a named list of files and then audits the result. The audit fails the build on a file not on the list, on text lifted from any private extract, dossier note or basis tail, on a network capable import, on different recorded times across claims, and on a snapshot that does not verify.

## Signing

The product verifies every snapshot before reading it, using Ed25519 from the `cryptography` package, an established implementation. The product writes no cryptography of its own. If the package is not installed the product refuses to read any snapshot, and says how to install it. An unsigned snapshot, an unknown key, an altered file, a file the record does not list, or a claims file that does not match the signed id is refused, with a message, and the command stops with exit code 2. A customer can read a newer snapshot with `--snapshot FOLDER`; it is verified the same way.

The permanent release key, `release-2026-12`, was generated on AndMaverick's own computer, in a folder outside every repository (`~/.config/andmaverick/signing`, mode 600). The secret key has never left that machine and is not in any repository, workflow or release. Snapshots are signed there: the snapshot record is sent to the machine, signed, and only the signature comes back. The public key is in `living_atlas/snapshot.py`. A secure backup of the key is AndMaverick's to make and keep apart from the machine and from GitHub. A lost key means a new key, a new release and a new public key in the product.

## Updating the product

The product has no update call. A new snapshot reaches customers the way any new version of the skill does: AndMaverick cuts it, signs it, packages it, and the marketplace delivers it. How that delivery works, and how fast, is a question for Agensi (see `docs/release/agensi-brief.md`).

## The Atlas's permanent private home

Decided by AndMaverick and now in place: the private GitHub repository `AndMaverick/living-atlas`. It holds the Atlas, the research tooling, the saved extracts and, as the scheduled reviews run, the archived primary pages and their log. It holds no signing key and no release. Releases are built and signed from it on AndMaverick's computer.

Two workflows are defined in `.github/workflows`. `tests.yml` runs the test suite on every push. `source-review.yml` runs weekly and on demand. It fetches the primary pages behind the saved extracts, stores them, and logs what it found against the quoted passages, in `sources/ARCHIVE_LOG.jsonl`. It edits no claim. It refuses to run until the repository variables `RESEARCH_CONTACT` (a monitored business address, sent in the request header so a site such as the SEC can reach whoever is fetching), `COMMIT_NAME` and `COMMIT_EMAIL` are set. Retrieval from these sites through GitHub Actions is untested until the first run.

Backups: a git bundle of the repository is kept on AndMaverick's computer, apart from GitHub. A second independent location is his to choose.

## Open items

1. **Primary documents are still outstanding.** The snapshot carries reported claims, not claims anchored to archived primary documents. That limit applies to every statistic until the sources in `docs/source-manifest.txt` are read first hand.
2. **The release key backup.** See Signing.
3. **Repository variables.** `RESEARCH_CONTACT` must be set before the first scheduled review.
4. **The licence.** `release_template/LICENSE.txt` is a draft for counsel to review. The governing law is a placeholder, and a final release is refused until it is set.
