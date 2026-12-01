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
| Statistics about the AI economy (shared infrastructure, concentration, jurisdictions) | Nine evidence packages, all computed from reported claims. The model provider finding rests on a third party summary for Anthropic. | No, until the Anthropic list is read first hand and the primary documents are archived |
| Any claim about what a law requires | None. The product records relationships and says so on the page. | Never |

## Order of work before the research is cited

1. Anthropic's own sub-processor list, then the other six headline sources in `docs/source-manifest.txt`.
2. Archive primary documents for the public company filings with `tools/archive.py`, then re-run `tools/dispatch_analysis.py --evidence`.
3. Publish nothing that quotes a statistic until its evidence package shows primary document anchors.

## What the first release measures

| Question | Measurable without telemetry | How |
| --- | --- | --- |
| First run completion | Partly | The tool is read only and local. Agensi's own install and purchase counts show reach. Completion needs the reader to say so, so the output should end with one plain line asking whether the first discovery was a surprise. That line is not built yet. |
| Voluntary second run | Not from the tool | Distinct run fingerprints appear on every page. A second run can be counted only if the user shares or returns it, or if opt in reporting is added. |
| Free to paid conversion | Yes, if Agensi reports it | Ask Agensi for downloads of the free runs against paid purchases. |
| Organic sharing | Yes | Count public pages and posts carrying "AndMaverick Living Atlas, snapshot" or a run fingerprint. |

Adding any automatic reporting would change the promise that nothing leaves the machine, so it is a decision for AndMaverick, not a default.

## Keeping history from the first day

Every re-reading of a source is appended to `sources/OBSERVATIONS.jsonl` with `tools/review.py observe`, whether it changed or not. Review intervals follow how often each kind of source changes. The log is never rewritten.

This needs a repeatable place to run. The Atlas lives only in this workspace, so a scheduled task in a fresh session cannot see it. Putting the repository somewhere private that a scheduled task can reach is a decision for AndMaverick.
