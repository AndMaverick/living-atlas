# First primary source retrieval, 2026-12-01

The first manual run of the scheduled source review (`tools/scheduled_review.py`, GitHub Actions, workflow run 1) fetched the primary page behind every saved extract.

## What was established

- GitHub's infrastructure can retrieve the primary documents this workspace could not. All 54 of 54 sources were fetched without error, including the SEC filings and the provider trust pages that were unreadable before. The request carried the research contact in its User-Agent.
- 54 raw pages are now stored in `living_atlas/data/atlas/sources/*.page` with their sha256 in `ARCHIVE_LOG.jsonl`. 45 are HTML, 9 are PDF (seven 10-K filings and two sub-processor lists). The archive tool now reads PDF text.
- The Anthropic finding still rests on a third party page. `anthropic_conductatlas` is the ConductAtlas summary. Anthropic's own sub-processor list is not among the 54 and has not been retrieved.

## What was not established

The saved extracts are what a fetch tool summarised at the time. Checked word for word against the primary pages, the quoted passages behind the claims match far less often than the claims themselves do:

| Quoted passages behind the 148 claims | Count |
| --- | --- |
| Found exactly in the primary page | 43 |
| Found only as the separate cells of a table row | 7 |
| Not found as written | 218 |
| Total | 268 |

So 50 of 268 passages (19 percent) are confirmed in the primary words, and 218 are not confirmed as written. That does not mean the claims are wrong. A second, weaker check on the eight headline sources looked only for the named counterparty on the primary page: 31 of 32 claims name a company that does appear there (the exception, Segment on the Cohere page, appears as "segment", which the check did not match). Presence of a name is not presence of the relationship.

No claim has been re-anchored to a primary page. No claim status has changed. The 13 verified claims were verified under the evidence method on their extracts, not on these pages.

## One discovery

The xAI sub-processor page now names the entity "SpaceX Super Intelligence (SpaceXSI)". The Atlas holds xAI as its own organisation with no ownership claim. This is recorded as an open question in the xAI dossier. It is a change the Atlas missed, found only by reading the primary page.

## Next, as research and not as features

1. Retrieve Anthropic's own sub-processor list and replace the ConductAtlas page as the source for the nine-of-ten finding.
2. For each claim, read the relevant passage on the primary page and rebuild the claim's quotes from it, so the claim rests on the primary words. Start with the eight headline sources.
3. Resolve the xAI question from a primary source.
4. Re-run `tools/dispatch_analysis.py --evidence` and publish nothing until the headline findings stand on primary words.
