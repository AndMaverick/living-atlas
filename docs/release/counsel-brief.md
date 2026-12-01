# Brief for counsel: governing law and venue clause, sovereign.map

Prepared 2026-12-01 for AndMaverick LLC. This is the one open item before a final release.

## What is being sold

sovereign.map is a software package (Python code plus a signed data snapshot) that reads a customer's source repositories on the customer's own computer and reports which companies and jurisdictions stand behind the AI and cloud providers the code connects to. It runs offline. It sends nothing to AndMaverick. The first channel is a marketplace (Agensi) at a $40 one time price. The marketplace receives distribution rights only.

## What the licence already does

The proprietary licence (LICENSE.txt, 12 clauses, in the package) covers: grant to install and use internally; restrictions on resale, hosting, and extracting or republishing the data snapshot; AndMaverick LLC ownership of the product and the underlying Living Atlas; distributor receives distribution rights, not ownership; no obligation to update; the data is not legal, financial or compliance advice; no warranty; liability capped at the price paid; termination on breach, with clauses 3, 4, 7, 8, 9 and 11 surviving.

## What is needed

Clause 11 currently reads: `[GOVERNING LAW AND VENUE: to be set by AndMaverick LLC with its counsel before release.]`

Please supply the replacement text for clause 11. The build refuses to produce a final release while the placeholder remains. Points for counsel to settle:

1. Governing law and the court or arbitration venue. AndMaverick LLC is based in Dubai. Customers will be worldwide, mostly businesses and individual developers, bought through a marketplace.
2. Whether the venue should be exclusive, and how it works with consumer protection rules that customers in some countries cannot waive.
3. Whether the liability cap in clause 9 (the amount paid, about $40) and the exclusion of indirect loss are enforceable in the chosen law, and whether clause 9 should be reworded to fit it.
4. Whether the reference to an "authorised distributor" in the preamble and clause 5 is sufficient given the marketplace's own terms, which may take precedence over this licence for sales through it. Please check the Agensi seller terms.
5. Export control and sanctions language, if counsel wants any. None is in the licence now. The product is software and a data snapshot of publicly stated relationships.
6. Data and privacy: the product does not collect or transmit customer data. Counsel to confirm no further notice is needed.
7. The notice that the snapshot "is not legal, financial, regulatory or compliance advice" (clause 7). Please confirm the wording is adequate.

## How the text gets used

Save the clause text to a file, then run:

`python3 tools/build_release.py OUTDIR SNAPDIR 1.0.0 --governing-law-file FILE`

The text replaces the placeholder in LICENSE.txt. The data snapshot is unchanged and is not re-signed. The current signed snapshot is `releases/2026-12-01-a590a3c4c1da` (release key release-2026-12). The acceptance suite then runs against the final zip and its governing law check should pass.

## Not legal advice from AndMaverick or its tools

This brief states facts about the product for counsel to work from. Nothing in it is a legal conclusion.
