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

## Sovereignty Fingerprint (method 0.1)

Five dimensions from 0 to 100, with the arithmetic printed beside each, and "not scorable" where the data does not support a number.

1. Geographic visibility: providers whose location the repository states, over all providers.
2. Ownership transparency: providers the Atlas resolves to ultimate parents with a documented domicile, over all providers.
3. Infrastructure independence: 100 times one minus the largest share of providers resting on one ultimate parent. Needs two providers with known infrastructure.
4. Jurisdictional diversity: 100 times one minus the sum of squared shares of controlling jurisdictions.
5. Data flow visibility: geographic visibility weighted by the consequence of each provider's data.

Counts shown beside it: providers, ultimate parents, jurisdictions.

Known limit: dimensions 2 to 4 depend on Atlas coverage, so a low score can mean the Atlas has not researched a provider yet. The page says so.

## Depth before breadth

The first 50 providers are listed in `living_atlas/data/atlas/targets.json` across model providers, cloud, vector databases, payments, identity, observability, data and communications. `coverage` shows which of the five relationships are documented for each. The list does not grow until a provider has every cell filled or a recorded reason a cell cannot be.

## Open gaps

- OpenAI Group PBC: state of incorporation not stated on its own page.
- Google Cloud Platform is treated as Google LLC on the strength of Sentry's page.
- Anthropic, Pinecone, Stripe, Auth0, New Relic, Datadog: not yet documented.
- Amazon and Microsoft domicile are read from mirrors of their filings.
- The fetch tool returns summaries with short quotes. Extracts are labelled as such.
