# Living Atlas evidence standard

Every claim in the Atlas carries one grade. The grade says how well the evidence in hand establishes the relationship as the claim words it. It does not say how likely the claim is to be true. A claim can be probably right and still be graded D.

| Grade | Standard |
| --- | --- |
| A | A primary source states the relationship. The source is the party's own document (filing, sub-processor list, privacy policy, terms, announcement) or a regulator's register, read in the archived page. |
| B | Two or more independent authoritative sources establish it, and neither alone would be A. |
| C | One credible secondary source establishes it: independent reporting, or a third party summary of a primary document. |
| D | The relationship is a reasoned inference from documented facts. The facts are named in the note. |
| U | Unresolved. The evidence in hand does not establish it, or the document contradicts it. |

A claim that is only definitional (a region belongs to its jurisdiction) is marked S and left out of every count.

## Rules that decide edge cases

1. Grade the claim as worded. A sub-processor listed for monitoring supports "is a sub-processor of". It does not support "runs on", so a runs_on claim resting on it is D.
2. Scope counts. If the page documents the relationship for one product or one purpose and the claim is wider, the grade stands only for what the page says, and the narrower scope is flagged.
3. A name appearing on a page is not a relationship. The reviewer reads the row or sentence it sits in.
4. A summary written by a model, or by anyone who is not the source, is C at best, and the note says so.
5. A mirror of a filing is graded as the filing and flagged until the copy from the regulator's own site is archived.
6. A page that is a different entity from the claim's subject (a renamed or merged company) does not establish the claim until the link between the two is sourced. The claim is D.
7. An old filing is graded for what it says and flagged as stale.
8. A claim is never graded from the quotation that was saved earlier. It is graded from the archived page.

## Publication rule

Any figure or finding AndMaverick publishes states the composition of the evidence under it, for example "136 of 147 claims rest on a primary source (grade A), 6 on secondary sources, 5 on inference". A number without its composition is not published.

## Procedure

1. `tools/archive.py` and the scheduled review store the raw primary page and its hash.
2. `python3 tools/reassess.py grade` gives a first grade by finding the named parties in the page.
3. A reviewer reads the passage for every claim and records overrides and flags in `docs/research/reassessment-DATE-review.json`.
4. The result is kept in `docs/findings/evidence-reassessment-DATE.json`. Grades are a record beside the claims log. They do not change claim status.
5. Anything not A is a research task: find a primary source, or say the claim is inferred.
