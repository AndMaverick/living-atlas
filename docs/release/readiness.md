# Release readiness: what may be said, and what will be measured

Price stays at $40. Nothing here has been sent to Agensi or anyone else. Figures marked measured were taken on this workspace.

## Claims ledger

| Customer facing statement | Evidence | May be used today |
| --- | --- | --- |
| It reads a repository as text and makes no network calls | The package imports no network or process modules (a test enforces it). The page footer says the same. | Yes |
| First discovery in under a second on a small repository, a few seconds on a large one | Measured: 269 files in 0.10s, 829 in 0.53s, 2,189 to 3,042 files in 0.9s to 2.7s, 2,837 and 3,249 files in 4.2s to 4.5s. Seven public repositories, one machine. | Yes, as a range with the repository sizes |
| It names where a repository says nothing about where its providers run | Seen on every repository tried. | Yes |
| The Atlas covers 50 providers, each with a standard dossier | 50 of 50 have a dossier. 54 of 200 relationship cells are documented, 198 researched. | Yes, always with the coverage figure beside it |
| Every ownership, hosting and processing statement cites a source and can be traced to a snapshot | Enforced by the claims log. Sources are fetch tool summaries, hashed as saved. | Yes, worded as "cites its source", never "verified" |
| Any claim marked verified | 13 of 148 are verified by the evidence method, all from filings. None is anchored to an archived primary document yet. | Not as a headline. Say "reported" or "sourced". |
| Statistics about the AI economy (shared infrastructure, concentration, jurisdictions) | Nine evidence packages, all computed from reported claims. Anthropic's hosting claims now rest on its own sub-processor list; the other headline sources in `docs/source-manifest.txt` are still to be read first hand. | No, until the primary documents behind each statistic are archived |
| Any claim about what a law requires | None. The product records relationships and says so on the page. | Never |

## Release candidate 0.1.0-rc2

Built by `tools/build_release.py` from a reduced snapshot signed with the permanent release key. Held in this workspace, not published, not sent to anyone.

| Check | Result |
| --- | --- |
| Loads its intelligence from a signed snapshot, and refuses one that is unsigned, altered, extra or from an unknown key | Tested, including a tampered install |
| Runs from a clean copy with no Atlas, no tools and no repository on the path | Tested on Python 3.11, 3.12 and 3.13 |
| Makes no network call while analysing | Tested with sockets disabled, and by a check that no network module is imported |
| No private research file in the package | The build audits every file and fails on a leak. The audit itself is tested against a deliberate leak. |
| Findings from the reduced snapshot match the full Atlas | Identical on the four fixture repositories, apart from the snapshot id |
| The release key | Done. Generated on AndMaverick's computer, kept outside every repository. Backup is his to make. |
| Cryptography | Uses the `cryptography` package for signing and verification. No custom cryptography in the product. |
| First scheduled source review | Run once by hand on GitHub. 54 of 54 primary pages fetched, including SEC filings. See `docs/findings/primary-verification-2026-12-01.md`. |
| Claims graded against primary pages | 139 of 147 evidenced claims grade A, 3 grade C, 5 grade D. See `docs/findings/evidence-reassessment-2026-12-01.md`. A second human read is open. |
| Primary quotes confirmed | 50 of 268 quoted passages found in the primary words. No claim is re-anchored yet. |
| Key backup | Encrypted backup in Drive and beside the key. Rotation and recovery in `docs/release/key-rotation.md`. |
| Independent audit | Not done. The package was inspected by hand from the unzipped archive by the same author, which is not independent. |
| SKILL.md and the listing copy | Drafted as plain product description. Not yet read or approved by AndMaverick. |
| Licence | Proprietary, drafted in `release_template/LICENSE.txt`. Counsel review and the governing law are outstanding. A final release is refused until the governing law is set. |
| Python 3.11, 3.12, 3.13 | 3.12 and 3.13 in the test suite. 3.11 checked by hand in a clean environment. This workspace's system package for 3.11 is broken, which is why the automated 3.11 run skips here. |

## Order of work before the research is cited

1. The other six headline sources in `docs/source-manifest.txt` (Anthropic's own sub-processor list is done).
2. Archive primary documents for the public company filings with `tools/archive.py`, then re-run `tools/dispatch_analysis.py --evidence`.
3. Publish nothing that quotes a statistic until its evidence package shows primary document anchors.

## No telemetry

Decided by AndMaverick, 2026-12-01. This is part of what the product is, not a setting.

The scanner stays entirely local:

- No account.
- No repository uploads.
- No external processing.
- No usage tracking.
- No network calls during analysis.

The package imports no network or process modules, and a test enforces it. There is no opt in reporting and no feedback line in the output. Anything that would send a signal off the machine is out of scope for this product, including in later versions, unless AndMaverick reverses this decision in writing.

## What the first release measures

Measurement comes from the marketplace, not from the tool.

| Question | Where the answer comes from |
| --- | --- |
| Reach | Agensi's own page views, installs and purchases |
| Free to paid conversion | Aggregate figures from Agensi, if it reports downloads of any free offer against paid purchases |
| Price response | Purchases at $40 held constant. No discount is tested before there is customer evidence. |
| Organic sharing | Public pages and posts that carry "AndMaverick Living Atlas, snapshot" or a run fingerprint, counted by searching public sources |
| Returns and refunds | Agensi's aggregate figures, if available |
| Customer comments | Reviews and messages the customer chooses to send through the marketplace |

First run completion and voluntary second run cannot be measured, because measuring them would need tracking. They are given up on purpose. Reviews and the marketplace's aggregate numbers stand in for them. What analytics Agensi can provide is the first question in `docs/release/agensi-brief.md`.

## Keeping history from the first day

Every re-reading of a source is appended to `sources/OBSERVATIONS.jsonl` with `tools/review.py observe`, whether it changed or not. Review intervals follow how often each kind of source changes. The log is never rewritten.

This needs a repeatable place to run. The Atlas lives only in this workspace, so a scheduled task in a fresh session cannot see it. Putting the repository somewhere private that a scheduled task can reach is a decision for AndMaverick.
