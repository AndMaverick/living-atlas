# Agensi conversation brief

A preparation sheet for AndMaverick. Nothing has been sent to Agensi, no message is drafted in his voice, and nothing is listed. Every answer below that is not marked "known" is a question, not an assumption. Agensi's terms are not guessed at here.

## Known

- Agensi approached through his GitHub account, not through AndMaverick.
- The working figure is $40, about $28 to AndMaverick after the marketplace's share. The marketplace's share and any fees are to be confirmed in writing.
- The price holds at $40 for the first market experiment. No discount is offered before customer evidence shows price is an obstacle.
- The product makes no network calls, collects nothing and has no account. That is a selling point and a fixed rule.

## What to settle, in the order that matters

### 1. Analytics available

This comes first, because the product cannot measure itself.

- What aggregate numbers does Agensi report to a seller: listing views, installs, purchases, refunds, ratings, search terms that led to the listing?
- Can they be broken down by week, and exported?
- Does Agensi collect any usage data from the skills themselves? If it does, will it say so on the listing, and can this skill be excluded? A skill sold as "no tracking" must not be tracked by its marketplace without its seller knowing.
- Can a free version or trial be offered, and does Agensi report conversion from it?

### 2. Commercial terms

- The marketplace's share, payment schedule, minimum payout, currency, and who pays the payment processor.
- Tax handling for a seller in Dubai: who collects and remits what, and which forms are needed.
- Refund policy, who decides, and whether a refund comes out of the seller's share.
- Whether the listing is exclusive. It should not be.
- How either side ends the agreement, and what happens to existing customers if it ends.

### 3. Marketplace placement

- Which category the skill sits in, and who chooses.
- Whether placement can be requested or bought, and at what cost.
- How listings are ranked, and whether the "no network, no account" property can appear on the listing page.
- Whether Agensi reviews or tests a skill before listing it, and what that review reads. If it runs the skill, what does it keep?

### 4. Update mechanism

The product receives intelligence snapshots (see `docs/architecture/separation.md`), so this decides how fresh it can be.

- Can a seller publish a new version of a listed skill, and how quickly is it live?
- Do existing customers receive updates automatically, on request, or not at all? Is there a charge to them?
- Can a version number and a changelog show on the listing?
- Is there a size limit on a skill package? The whole release candidate is about 100 kilobytes zipped.
- Can a customer see which version they hold?

### 5. Ownership of customer relationships

- Does the seller receive any customer contact detail, or only aggregate numbers?
- May the seller contact buyers, for example to tell them about a new snapshot or a paid tier, and under what conditions?
- If a buyer reaches AndMaverick independently, are there terms that stop a direct sale?
- Who handles support requests, and where do they arrive?
- May the seller link from the listing to AndMaverick's own pages?

### 6. Protection of AndMaverick's intellectual property

- The licence the buyer receives is `release_template/LICENSE.txt`, a proprietary draft awaiting counsel. AndMaverick LLC keeps ownership of the Product and the Atlas, and the distributor receives distribution rights only. It should permit use of the skill by the buyer, and forbid resale, redistribution and reuse of the intelligence snapshot in another product.
- Whether Agensi takes any rights over the content, and what it may do with the package beyond hosting and delivering it.
- Whether Agensi can copy, mirror, bundle or train on a listed skill.
- What happens to the listing and the package if the seller removes it.
- How Agensi handles a copy of the skill appearing elsewhere.
- Whether the seller can see and approve every place the skill name and description appear.

## Settled, and what it means for the call

1. **What ships.** A reduced, signed snapshot: the relationships and their source citations, with none of the history, research notes, archived documents or tooling. The full Atlas stays private. Anything shipped is extractable by a buyer, so the listing and the licence assume the relationships and citations can be copied. See `docs/architecture/separation.md`.
2. **A later paid tier.** Broader Atlas access is reserved for a future commercial intelligence product. Its pricing and packaging are not set. Section 5 should ask whether Agensi permits a buyer to be pointed to it.
3. **How much to say about the Atlas.** The listing describes the skill, not the research behind it.

## What the product can truthfully say today

From `docs/release/readiness.md`: it reads a repository as text and makes no network calls; it names where a repository says nothing about where its providers run; the Atlas covers 50 providers, each with a dossier, with 54 of 200 relationship cells documented; its claims cite their sources. It must not say "verified" as a headline, and must not state statistics about the AI economy until the primary documents are read.

## Before anything is sent

AndMaverick reviews and approves the first message. It should be written from his own writing samples. Nothing is sent, listed or shared with Agensi until he says so.
