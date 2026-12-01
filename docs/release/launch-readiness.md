# sovereign.map launch readiness, 2026-12-01

Package: sovereign-map.zip, version 1.0.0-rc11, sha256 `0a5e8b1fc5f0bab32b105b7a9507ffe93a046775ae2d7d556b35742dca7f9e40`.
Snapshot: 2026-12-01-a590a3c4c1da, 140 claims, signed by release-2026-12 (key held on AndMaverick's MacBook, signed there).
Standard: Level 4, against `acceptance-criteria.md`.

## Verdict

Ready to ship once one external input is supplied: the governing law clause from counsel. The final build is one command and refuses to run without it. Everything else in the acceptance criteria is met, except where noted under Limitations.

## Against the criteria

| # | Result | Evidence |
|---|---|---|
| C1 | Met | Clean unzip, hash matches, runs with Python 3.11+ and `cryptography` only. |
| C2 | Met | Signature verified on every run. An altered snapshot and an unsigned snapshot are both refused. |
| C3 | Met | All commands succeed with network calls disabled. The build audit refuses any network capable import. |
| C4 | Met | Allowlist only. No history, superseded claims, derivation, research notes, archives or tooling. One recorded time on every claim. |
| C5 | Met | Three planted fake secrets (API key, cloud key, token header) appear in no output. Masking is pattern based, stated in the docs. |
| C6 | Met | All 140 shipped claims are grade A (139) or S (1). The 8 claims graded C or D are withheld. Every claim cites a source. |
| C7 | Met | Six commands run on four sample repositories. The report opens with the top finding, names its snapshot, says the signature was verified. Read visually. |
| C8 | Met | SKILL.md has a quick start, how to read output, what it does not see, snapshots, licence. Listing drafted. |
| C9 | Open, by design | Copyright year added. Governing law is a build input. The gate check C9 fails on this release candidate until it is supplied. |
| C10 | Met with limits | See Limitations. |
| C11 | Met | Package scanned for attribution and session text. Every commit by AndMaverick. Pre push scan run. |
| C12 | Met | 328 passed, 1 skipped. |

`python3 tools/acceptance.py sovereign-map.zip` result on the delivered zip: 37 of 38 checks pass. The one open check is the governing law.

## The customer experience, as built

- First run before the buyer's own code: two invented sample repositories ship in the box. `map sample/harbor-portal` produces a full report at once.
- The report opens with one discovery and a map, then "What your stack stands on": each provider traced to the company behind it and the jurisdiction that company answers to. Hovering a company lights its whole thread. In the harbor-portal sample, one company stands behind three of four providers; in the acme sample, one stands behind four of six. Every line is a sourced claim and gaps are drawn as gaps.
- `card` writes one shareable image of a repository's fingerprint, with the snapshot and signature line on it. An unscorable axis is an open mark, never a zero.
- `portfolio` reads a folder of repositories and joins them, showing which companies stand behind the whole estate.
- Every result ends with a "Go deeper" line chosen from what that repository turned up.
- The listing is rewritten around these, with five images made from the samples.
- Nothing here is an engagement mechanic. There are no streaks, scores to chase, notifications or accounts.

## Defects found and resolved in this assignment

- P0, false finding: a repository that named a region the product cannot place (a Google Cloud region, for example) was told "This repository doesn't know it". It now says a region is named and cannot be placed.
- P0, accuracy: eleven shipped claims did not meet the evidence standard (five inferred, six from a model written summary or a news article). They are no longer shipped. The reduced snapshot now ships only grade A, B and S, and the export stops if any claim has no recorded grade.
- P1, customer experience: providers the Atlas holds but cannot document to the evidence standard read "in the Atlas, with no relationship documented to its evidence standard yet", which is kept separate from a provider the Atlas has no record of. Anthropic has since been documented from its own sub-processor list (see the Anthropic section below).
- P1, licence: copyright year added; governing law is now a build input.
- P1, documentation: quick start added to SKILL.md; unlinked and unplaced wording documented.
- A Stripe flag from the reassessment was raised as a defect and then checked against the archived page. Microsoft and Snowflake are listed generally by Stripe, so those claims were right. The note in the reassessment record was wrong and is corrected.

## Evidence composition (quote with any figure)

Of 148 claims reviewed: A 139, C 3, D 5, S 1, B 0. Shipped: 139 A and 1 S. The 13 claims marked verified are all grade A. Grade B (two independent authoritative sources) does not yet occur.

## Limitations

1. Anthropic's three hosting claims (Amazon Web Services, Google Cloud Platform, Microsoft Azure) rest on Anthropic's own sub-processor list and are graded A. That page shows no date and names no regions, so each claim is dated from the day it was first observed (2026-12-01) and states that it covers all products worldwide with no regions given. Anthropic's regions are therefore not placed.
2. Reassessment was done by one AI reviewer. No human second read has happened for the C and D claims, the flagged claims, or a sample of the A claims.
3. 218 of 268 saved quotations do not match the archived page text word for word, because the earlier extracts were summaries from a fetch tool. The grades were set from the archived pages, not the quotations. The quotations are not shipped. They have not been rebuilt.
4. Fourteen claims carry reviewer flags: Stripe (scope, now checked), Upstash on Vercel (listed for the website), Datadog and Okta domicile (filings from fiscal 2020 and 2021), and six annual reports read from a third party mirror, not sec.gov.
5. Research coverage is partial and reported as such: 49 of 200 relationship cells across 40 providers documented.
6. The estate view reads each immediate subfolder as one repository and counts a provider per repository, not volume of data. Python 3.11+ is enforced. Platforms: see the platform verification section.
7. The scanner reads source, configuration and documentation by file type and does not read notebooks, `.vue`, `.bicep`, Makefiles, Gradle files or `go.mod`. It can misread a blocklist or text as a connection. Documented in SKILL.md.
8. Google Cloud regions are not placed.

## P2, for later (no action taken)

- Archived region table links point to a Japanese language AWS page; the report footer shows that address.
- Place Google Cloud regions and Azure geography groups.
- Read more file types (notebooks, `.vue`, `.bicep`, Gradle, `go.mod`).
- Rebuild quotations from primary text and archive the SEC copies of the six mirrored filings.
- Human second read of the research record; first grade B claims.
- Level 5 foundations already in place: bitemporal log, content hashed claims, evidence grades, scheduled weekly source review, private repo. Nothing was added toward Level 5 or 6 here.

## Decisions that need AndMaverick

1. Governing law and venue: counsel decides. Supply the text and run `python3 tools/build_release.py OUTDIR SNAPDIR 1.0.0 --governing-law-file FILE`. The snapshot is unchanged and needs no re-signing.
2. Listing copy: put it in your voice. I had no samples of your writing. Confirm research@andmaverick.com as the support address.
3. Approval to contact Agensi and submit. Nothing has been sent.
4. Save the new key backup passphrase from your MacBook to your password manager and delete the file, if not already done.

## Art direction pass (rc7)

A visual pass across all five experiences, with no new functionality. Identity: obsidian ground, champagne gold, electric violet for "not documented", crimson for border crossings and hosting, serif headlines, no external fonts.

- Map: graticule with degree marks, illuminated routes with a light that travels along each solid route, territory glows, beacon home marker. Light motion is hidden under reduced motion.
- What your stack stands on: companies drawn as suns sized by how many providers lead back to them. Ownership, a minority stake and hosting are now different lines. Microsoft's roughly 27% of OpenAI is drawn and worded as a stake, not ownership.
- Wording corrected: "stands behind" became "reaches into", with what the company is to each provider spelled out. "Where it answers" became "Incorporated in", with the statement that incorporation says where a company is based, not where data is processed or which law applies. Data processors are stated as not drawn.
- Sovereignty Card: redrawn as an intelligence brief. The discovery is the headline, the company sits at the centre with its providers in orbit, and each of five meters shows the evidence behind it ("2 of 6 say where they run"). Zero is explained on the card and in the report: three scores measure evidence, two measure concentration, none is a verdict on the design. Open dashed meters mean not scorable.
- Estate view: every repository flows into the few companies they converge on. The headline is computed from the data. Counts repositories and provider links, not data volume.
- Sixteen invented sample apps ship in the box so `portfolio sample` is a real estate on first run.

Gate result for rc7: tests 329 passed, acceptance 37 of 38, the one open check being the governing law clause. Listing images regenerated from the rc7 package.

## Finishing touches (rc8)

Brighter landmasses with a glow beneath them. The opening headline for a repo with one home country now reads "Every location this repo states is in the United States. Anthropic and OpenAI do not say where they run." Meters are labelled Evidence or Concentration on the card and in the report, and concentration meters use a violet to crimson bar. Invented sample apps say so in the report, the card and the estate view. Listing images are rendered with larger labels. Gate result: tests 329 passed, acceptance 37 of 38, the open check being the governing law clause.

## Accuracy wording (rc9)

Two headlines said more than the evidence does. The opening finding now reads "It never says where Anthropic and OpenAI run", which describes the repository and not the providers. The estate headline now reads "Every one of your 16 repositories leads back to at least one of Amazon, Alphabet and Microsoft", which says the estate collectively converges on them and does not say each repository reaches all three. Gate result: tests 329 passed, acceptance 37 of 38, the open check being the governing law clause.

## Anthropic evidence restored (rc10)

Anthropic's own sub-processor list was read first hand, archived with its hash, and the three Anthropic hosting claims were regraded from C (a third party, model written summary) to A. The page lists Amazon Web Services, Google Cloud Platform and Microsoft Azure as cloud infrastructure for all products, with no regions and no date. The snapshot grew from 137 to 140 claims and was signed again by release-2026-12 on the MacBook. The five listing images were re-rendered from the signed rc10 package. Gate result: tests 329 passed, acceptance 37 of 38, the open check being the governing law clause.

## Platform verification (rc11)

The full test suite, a build of the release package and a run of the shipped command line (map, card, portfolio on the bundled samples) passed on ubuntu, macOS and Windows runners, each on Python 3.11, 3.12 and 3.13 (nine of nine, GitHub hosted runners, workflow `platforms.yml`). The run found and fixed three real issues. The card module contained a line Python 3.11 cannot parse, so the card failed on 3.11 (Python 3.12 and later were unaffected). Finding locations used backslashes on Windows and now use forward slashes everywhere. A build tool wrote Windows line endings, which did not affect the product. Two test assumptions were also corrected (illegal folder characters on Windows, line ending conversion on checkout). This is verification on CI runners, not on a customer's machine: a corporate Windows image, a non English locale or an unusual Python install were not tested.
