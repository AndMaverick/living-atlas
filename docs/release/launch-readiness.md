# sovereign.map launch readiness, 2026-12-01

Package: sovereign-map.zip, version 1.0.0 (final), sha256 `cdec0e36ef528646152e5476778a7b862ff641897c028e62865f1f29696fb79e`.
Snapshot: 2026-12-01-a590a3c4c1da, 140 claims, signed by release-2026-12 (key held on AndMaverick's MacBook, signed there).
Standard: Level 4, against `acceptance-criteria.md`.

## Verdict

Ready to ship. The final 1.0.0 build passes all 52 acceptance checks, including nine that test the original sovereign.map purpose and five that test agent readiness. The licence's governing law clause is the text in `governing-law-clause.txt` (laws of the Emirate of Dubai, exclusive Dubai courts, carve out for mandatory consumer rights and for urgent relief to protect IP). It was drafted without counsel. To change it, edit that file and rerun `python3 tools/build_release.py OUTDIR releases/2026-12-01-a590a3c4c1da 1.0.0 --governing-law-file docs/release/governing-law-clause.txt`; the snapshot does not need re-signing. Limitations are listed below.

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

1. Governing law and venue: set as above. Replace the file's text if counsel advises differently.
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

## The original product is inside the commercial release (1.0.0)

The public sovereign.map repository is a rule engine: you describe an architecture and write residency, control and transfer rules, and it checks one against the other. The commercial package built up to rc11 did not contain it, which was a defect in what was being sold under that name. It now ships unchanged from version 0.2.0 (every file pinned by hash in the acceptance suite) beside the Living Atlas intelligence, under its MIT licence, reachable from one entry point:

- `python3 -m living_atlas govern ...` runs the engine (check, diff, graph, exposure, egress, paths, fingerprint). `python3 -m sovereign_map` runs it directly with identical output.
- `python3 -m living_atlas draft PATH --home AE` turns a scan into a starting architecture and policy. It never guesses: a provider whose location the repository does not state is placed unknown, an operator is filled in only when the snapshot documents one owner in one country, and every flow carries a placeholder data class because a scan cannot see what data flows.
- The journey is discover, understand, govern, enforce, monitor. It is recorded end to end in `customer-journey.md`.
- The licence has a new clause 13 saying the engine and `examples` are MIT, which the commercial restrictions do not override. THIRD_PARTY.txt no longer says the package shares no code with the public repository.
- The original 86 engine tests are in the private repository and run in CI on every platform.
- New acceptance checks (C12) cover: engine unchanged, MIT licence kept, the reference architecture's nine errors through the product's entry point, byte identical output from `python -m sovereign_map`, valid SARIF, Mermaid output, the pull request gate passing an unchanged architecture and failing one that adds a violation, and a deterministic draft that the engine accepts. The earlier acceptance suite tested the intelligence product but not the original purpose, and that gap is closed.

Limits of the bridge, stated in SKILL.md: the draft is a starting point. The engine checks a model you write, not the running system, and it does not know what any law requires.

The platform matrix was run again on the combined 1.0.0 package, including the new commands (`draft`, `govern check`, `python -m sovereign_map graph`) and the original 86 engine tests: nine of nine jobs passed.

## Agent discoverability (1.0.0)

SKILL.md was rewritten for the agents that choose and run skills, from the open Agent Skills specification and Agensi's published requirements (`agensi-requirements.md`). Added: a trigger led description with `when_to_use`, Agensi's `summary`, `tags`, `keywords` and `use_cases`, a "when not to use it" section so the skill is not invoked for work it cannot do, a table of commands with JSON output and exit codes, rules for what an agent may claim, and workflows an engineering team would repeat anyway (before adding an SDK, on each architecture pull request, when choosing between providers, before a review). `map --json` now lists the providers it found, so an empty result cannot be mistaken for a clean one. `govern --help` reaches the engine's own help. Five acceptance checks (C13) cover this.

Open and material: Agensi delivers purchases through its MCP server with no ZIP download and runs scripts one at a time from temporary files. Whether a multi file Python package with a data snapshot and a pip dependency can run that way is not stated publicly. See `agensi-requirements.md` for the five questions to put to Agensi.
