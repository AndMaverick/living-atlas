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

## The snapshot contract

A snapshot is one folder, cut by `tools/export_snapshot.py export`:

| File | Why it ships |
| --- | --- |
| `claims.jsonl` | The bitemporal claims log. The snapshot id is derived from it. |
| `dossiers/` | Research state per provider, so coverage can be shown apart from architecture. |
| `targets.json` | The provider list and how each maps to an organisation. |
| `SNAPSHOT.json` | Format number, snapshot id, claim count, known at date, and the sha256 of every other file. |

Stays private, and is never exported: `sources/` (saved extracts and provenance), `OBSERVATIONS.jsonl`, `docs/findings/` and its evidence packages, `docs/source-manifest.*`, and the review, archive and build tools.

`tools/export_snapshot.py verify` recomputes the hashes and the snapshot id. A snapshot with a changed, missing or unlisted file fails. A snapshot is written once, into an empty folder.

The product cites what it shows as "AndMaverick Living Atlas, snapshot X, claim Y", so every customer page names the snapshot it came from.

## Updating the product

The product has no update call. A new snapshot reaches customers the way any new version of the skill does: AndMaverick cuts it, packages it into a new release, and the marketplace delivers it. How that delivery works, and how fast, is a question for Agensi (see `docs/release/agensi-brief.md`).

## Open items

1. **The scanner does not read an external snapshot yet.** It still reads the Atlas folder inside this repository. Making it load a snapshot folder, and refuse one that fails `verify`, is the one remaining step to complete the separation. No other feature is involved.
2. **What of the claims ships is undecided.** Each claim carries its source URL, retrieval date, hash and basis note. That is what lets a customer trace it, and it is also the research. Shipping all of it hands every customer the claims log. The options are to ship it whole (traceable, copyable), or to ship a reduced view (the relationships and the snapshot id, without source detail), or to ship the whole log only to paying customers of a higher tier. This is a business decision about where the intellectual property sits. Nothing is decided until AndMaverick decides it, and the Agensi conversation touches it.
3. **No private persistent home exists yet.** The Atlas lives in this workspace. A scheduled task in a fresh session cannot see it, so scheduled source observations cannot run. It needs a private location that AndMaverick controls and a scheduled task can reach. Where that is, and who has access, is for AndMaverick to choose. Nothing is pushed anywhere until he says so.
4. **Primary documents are still outstanding.** The snapshot carries reported claims, not claims anchored to archived primary documents. That limit applies to every statistic until the sources in `docs/source-manifest.txt` are read first hand.
