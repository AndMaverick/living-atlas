# Living Atlas

Dated, sourced claims about who owns, operates and hosts AI infrastructure, with two clocks. Proprietary. All rights reserved.

## The two clocks

- **Valid time** is when a fact was true in the world. The interval is half open: valid from the first day, until but not including the last.
- **Transaction time** is when the Atlas recorded the fact, and when it stopped believing it. Nothing is overwritten. A correction is a new claim plus a supersession, so the Atlas can answer both "what was true in March" and "what did we believe in March".

## The rules the code enforces

- No source, no claim. Every claim that is not inferred cites an https page, a retrieval time and the hash of the archived page.
- A claim cannot cite a page retrieved after the claim was recorded.
- An inferred claim names the claims it came from, and they must already be on record.
- Unknown keys, bad dates, wrong entity types for a predicate and a share outside (0, 1] are errors, never silently dropped.
- Every claim id is the hash of its content. A snapshot id is the hash of every claim believed on a date, so a report can cite the exact Atlas it ran under.

## Use

```python
from living_atlas import Atlas, ultimate_parents, jurisdictions

atlas = Atlas.load("atlas.jsonl")
atlas.true_at("2025-07-01", known_at="2025-08-01")      # what was true then, as believed then
tree = atlas.chain("org:example", "2025-07-01")          # ownership upward, with domiciles
ultimate_parents(tree), jurisdictions(tree)
atlas.changes_valid("2025-01-01", "2026-01-01")          # what changed in the world
atlas.changes_known("2026-01-01", "2026-02-01")          # what the Atlas learned
snap = atlas.snapshot("2026-02-01")
atlas.cite(claim_id, snap)                               # "AndMaverick Living Atlas, snapshot ..., claim ..."
```

Command line: `python -m living_atlas verify|as-of|chain|changes LOG`. Exit 0 ok, 2 bad input.

`living_atlas.index.build_index` builds a SQLite index from the log. The log stays the source of truth.

Standard library only, Python 3.10 or newer.

## Tests

```bash
python -m pytest
```

Every fixture is synthetic. The tests check the bitemporal rules by hand, then check 25 seeded random atlases against a brute force implementation written from the definitions and against the SQL index. They also check that snapshots do not depend on load order and that records added later never change what was believed earlier. Mutating the rules (an inclusive end date, ignoring a supersession, ignoring the recording date) makes tests fail.

## What is not here yet

No real claim has been recorded. The first real claims come only from pages that were fetched, archived and reviewed. Nothing is filled in from memory.

<!-- connected-work:start -->
## Connected work

Part of **Borders and language** in the AndMaverick body of work. Whose jurisdiction, whose script, whose data.

**Read:**

- [Your AI Has a Passport Problem](https://blog.andmaverick.com/your-ai-has-a-passport-problem)

**Next to this:**

- [sovereign.map](https://github.com/AndMaverick/sovereign.map). sovereign.map checks an architecture against your rules. living-atlas holds the dated, sourced ownership facts the rules depend on.

**The problem area behind it:** working across borders. Built independently, with no employer or client material.

[The whole map](https://github.com/AndMaverick/AndMaverick#how-it-connects)
<!-- connected-work:end -->
