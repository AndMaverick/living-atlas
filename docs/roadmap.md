# Living Atlas roadmap

The Atlas is the accumulating asset. sovereign.map is the instrument customers hold.

## Five relationships

Each is queryable on its own, on any date, with the claim behind every row.

| Relationship | Predicate | Question it answers |
| --- | --- | --- |
| Ownership | owns | Who owns the provider, and with what stake |
| Governance | governs | Who holds decision making authority |
| Infrastructure | runs_on | Whose computing infrastructure supports it |
| Processing | subprocessor_of | Which entities handle customer data for it |
| Jurisdiction | domiciled_in, operates, sits_in, processes_in | Where the entities involved are domiciled and operate |

A stake under 50 percent is a tie, not a subsidiary. Ownership, governance and infrastructure are kept apart so that a 27 percent shareholder that also hosts the service shows up twice, once for each reason.

Commands: `exposure`, `sphere` (one organization across a repository), `fingerprint`, `coverage`, `map`.

## Source hierarchy (evidence method 0.1)

A claim's score is the weight the Atlas gives to the chance that it is true as stated.

| Tier | Weight |
| --- | --- |
| Regulatory filing, corporate registry | 0.95 |
| Contractual disclosure (sub-processor lists, terms) | 0.85 |
| Mirror of a regulatory filing | 0.85 |
| Official documentation | 0.75 |
| Company statement | 0.70 |
| Independent reporting | 0.55 |
| Ungraded | 0.40 |

Independence: documents with the same origin are one voice. Different origins corroborate: confidence is 1 minus the product of what each voice leaves doubtful.
Specificity: a source that implies a fact without stating it, or states it without a start date, is multiplied by 0.85 to 0.9, with the reason recorded.
Freshness: hosting, governance and stakes lose weight after 365 days, down to half. Acquisitions and incorporation do not decay.
Status: verified at 0.90 or above, otherwise reported.

Weights are set by hand and versioned. They are not tuned on data.

## Sovereignty Fingerprint (method 0.2)

Five dimensions from 0 to 100, with the arithmetic printed beside each, and "not scorable" where the data does not support a number.

1. Geographic visibility: providers whose location the repository states, over all providers.
2. Ownership transparency: among providers whose ownership has been researched, those whose owners are named by a source. Where the owners are domiciled is a jurisdiction question and lives in dimension 4, so a gap in the Atlas never lowers this score.
3. Infrastructure independence: 100 times one minus the largest share of providers resting on one ultimate parent. Needs two providers with known infrastructure.
4. Jurisdictional diversity: 100 times one minus the sum of squared shares of controlling jurisdictions. Needs two providers whose owners and domicile the Atlas resolves; with one, it says not scorable instead of 0.
5. Data flow visibility: geographic visibility weighted by the consequence of each provider's data.

Counts shown beside it: providers, ultimate parents, jurisdictions.

Research coverage is a separate measure and never enters a score. Ownership transparency is computed only over providers whose ownership has been researched (documented, or recorded as not disclosed by the provider). A provider the Atlas has not researched is left out of the arithmetic and counted under coverage: "providers with a dossier" and "relationships documented". A customer's fingerprint describes their architecture, not how far AndMaverick has got.

## The dossier

Every provider gets the same record: corporate structure, governance, infrastructure, sub-processors, jurisdictions, historical changes and unresolved questions. The first five come from claims, so a dossier cannot say more than the claims do. A file in `living_atlas/data/atlas/dossiers/` records what claims cannot: for each relationship not yet documented, whether the provider does not disclose it (`not_disclosed`) or the research has not found it (`gap`), with a reason. Anything else is `unresearched`. A dossier cannot declare a relationship documented by hand. `python3 -m living_atlas dossier NAME` prints one.

## Provider convergence

Where several providers in one role (model APIs, vector databases) each document infrastructure that leads to the same ultimate parent, `exposure` says so: choosing between them does not diversify that dependency. It appears only where claims support it, and it names the providers and the parent.

## Keeping sources current

`python3 tools/review.py due` lists every saved source past its review interval, with the claims that rest on it. Intervals follow how often each kind of source changes: sub-processor lists 90 days, documentation and company statements 180, filings and registries 400, independent reporting 365.

`python3 tools/review.py check NAME NEWFILE` compares a freshly fetched answer with the saved extract and lists the claims whose quoted words are gone. It writes nothing. A changed source is saved with `tools/save_extract.py --replace`, the claims are updated, and the rebuild records the change as a new snapshot with the old claim retired, so the change itself is history.

Scale: the 50 providers are reviewed by hand. Beyond a few hundred the same two commands would be driven from a schedule with a human reading only the claims that `check` flags. Registries and filings with structured feeds (EDGAR, company registers) would be fetched directly rather than through summaries. That is a different operation and is not built.

## Provenance of sources

Every source is currently a saved extract: the fetch tool returns a summary with short quotes, and the Atlas stores that answer and its hash. Extracts are labelled as such and graded accordingly. Before commercial publication each extract should be replaced by the archived primary document.

`python3 tools/archive.py NAME` does the replacement step. It stores the raw document with its hash and grades every quoted passage that rests on it as exact, cells only (a table row whose pieces are all present), or missing. It needs network access to the source host, which this workspace does not have, so it has been tested against local files only. Until it has run on a real source, no claim is anchored to a primary document.

## First findings

`python3 tools/dispatch_analysis.py` answers three questions from claims alone: where apparently independent providers share infrastructure parents, which ultimate parents sit behind the most providers, and which jurisdictions the documented chains touch. A provider with nothing documented is never counted as independent. Output for each snapshot is kept in `docs/findings/`.

## Depth before breadth

The first 50 providers are listed in `living_atlas/data/atlas/targets.json` across model providers, cloud, vector databases, payments, identity, observability, data and communications. `coverage` shows which of the five relationships are documented for each. The list does not grow until a provider has every cell filled or a recorded reason a cell cannot be.

## Open gaps

- OpenAI Group PBC: state of incorporation not stated on its own page.
- Google Cloud Platform is treated as Google LLC on the strength of Sentry's page.
- Anthropic and Pinecone publish sub-processors on trust sites the fetch tool cannot read. Stripe, Auth0 and most private providers have ownership and governance not yet sourced.
- Amazon and Microsoft domicile are read from mirrors of their filings.
- The fetch tool returns summaries with short quotes. Extracts are labelled as such.


Method 0.2 replaced 0.1 after a real repository showed ownership transparency at 0 for a provider whose owners are documented, because one owner's domicile had not been researched. That penalised the Atlas's gap, not the architecture.

## Decisions of 2026-12-01 (end of this development cycle)

1. No telemetry. The scanner stays local with no account, upload, external processing, usage tracking or network call. Measurement comes from the marketplace's aggregate figures. See `docs/release/readiness.md`.
2. The Atlas and sovereign.map are separate. The product receives versioned snapshots cut by `tools/export_snapshot.py`. See `docs/architecture/separation.md`.
3. The Agensi conversation is prepared, not started. See `docs/release/agensi-brief.md`. The price stays at $40.

Feature development is frozen until the first paying customer. The remaining work is research, not features: first hand reading of the primary sources, then the private home for scheduled observations.

## Release candidate (same day)

Settled by AndMaverick: ship a reduced snapshot, keep the full Atlas private, give the Atlas a private GitHub home. Built: reduced snapshot export, Ed25519 signing and verification, external snapshot loading with `--snapshot`, a release builder with a leak audit, clean install tests, and release candidate 0.1.0-rc1. Development is frozen from here. Remaining: first hand primary source reading, the release key, creating the private repository, and customer distribution. See `docs/architecture/separation.md` and `docs/release/readiness.md`.
