---
name: sovereign-map
description: Discover which AI and infrastructure providers a repository depends on, see who owns and hosts them and where they are incorporated, then write sovereignty rules and enforce them in CI. Nothing leaves the machine.
---

# sovereign.map

sovereign.map does two jobs and joins them. The Living Atlas side reads a repository as text and reports who stands behind the providers it uses: who owns each one, which cloud hosts it, who processes data for it, and where each is domiciled. It also scores the repository's Sovereignty Fingerprint and shows the arithmetic. The Sovereignty Engine side, the original open source sovereign.map, lets you write residency, control and transfer rules for your data and checks your architecture against them, with findings that name the fix, a pull request gate and SARIF output.

One path runs through both: discover, understand, govern, enforce, monitor.

## Quick start

1. Install the one dependency, once: `pip install -r requirements.txt` (Python 3.11 or newer).
2. See a full report straight away, on a sample that ships in this folder: `python3 -m living_atlas map sample/harbor-portal --out report.html`
3. Open `report.html`. It opens with the most consequential finding and a map of where the data goes. Scroll to "What your stack stands on" and hover a company to follow its thread from your providers to where that company is incorporated. Gold lines are ownership, crimson lines are hosting, dotted lines are a minority stake or part of a service, violet means not documented.
4. Point it at your own code: `python3 -m living_atlas map /path/to/your/repo --out report.html`

The report is one self contained file with no outside requests, so it opens anywhere and can be handed to the people who work on that repository. It carries one fixed script that only highlights lines when you hover; the page reads fine without it. Nothing is uploaded and nothing is written except the file you ask for.

## The five step journey

1. Discover: `python3 -m living_atlas map sample/acme-support-copilot --out report.html` reads a repository and finds the providers it uses.
2. Understand: open the report. Each provider is traced to the company behind it and the country that company is incorporated in.
3. Govern: `python3 -m living_atlas draft sample/acme-support-copilot --home US-East --out draft` writes a starting `architecture.json` and `policy.json` from what the scan found. A scan cannot see what data flows, so every flow carries one placeholder data class and the starter rule keeps processing and control in your home country. Edit both files to say what is true and what your rules are.
4. Enforce: `python3 -m living_atlas govern check draft/architecture.json draft/policy.json --lint` reports every flow that breaks a rule and says what would fix it. Use `--format sarif` for code scanning and `--fail-on error` as a build gate.
5. Monitor: `python3 -m living_atlas govern diff before.json after.json draft/policy.json --fail-on-new` fails a pull request only when a change adds a violation. `python3 -m living_atlas exposure PATH --since YYYY-MM-DD` shows whether who stands behind your providers changed between two dates.

The engine on its own, with its reference architecture, a retail bank assistant in the Gulf: `python3 -m living_atlas govern check examples/gulf_rag/architecture.json examples/gulf_rag/policy.json --lint`. It reports nine errors. `govern graph ARCH POLICY --format mermaid` draws it.

The `govern` command runs the rule checker. It is also available directly as `python3 -m sovereign_map`. The rule checker takes the rules you write and enforces them. It does not know what any law requires and is not legal advice.

## Three ways to look at the same truth

- `map` is the full report for one repository: the opening discovery, the map, the chain of companies behind your providers, the fingerprint and every finding with its lines.
- `card PATH --out card.svg` writes one image, drawn as an intelligence brief: the company that reaches into the most of your providers at the centre, five evidence meters beneath. It is made to share. It carries the snapshot it was drawn from and says the signature was verified. Keep that line when you share it.
- `portfolio FOLDER --out estate.html` reads every repository inside a folder and joins them: which companies stand behind the whole estate, which providers you lean on most, and where those companies are incorporated. The estate view draws every repository flowing into the few companies they converge on. Try it on the sixteen invented apps in `sample`: `python3 -m living_atlas portfolio sample --out estate.html`

## Worth trying next

- `sphere PATH "Amazon.com, Inc."` shows everything one organization touches across your repository, split into ownership and infrastructure.
- `dossier OpenAI` prints what is documented about one provider: owners, governance, hosts, and the processors that handle its data, each with a status and where it applies.
- `exposure PATH --as-of YYYY-MM-DD` asks who stood behind the providers on a given date. Relationships carry the date their source gives, so a change shows up on the date it took effect.
- `coverage` shows how deeply each of the 50 providers is researched, including the gaps.
- Every result ends with a "Go deeper" line chosen from what your repository turned up.

## The promise

It runs entirely on this machine. No account, no repository upload, no external processing, no usage tracking, and no network call during analysis. It is Python 3.11 or newer. One package must be installed first, `cryptography`, which checks the snapshot signature: `pip install -r requirements.txt`. Installing it is the only time anything needs a network.

## Run it

From this folder:

```
python3 -m living_atlas map PATH --out report.html     a page with findings, who is behind each provider, and the fingerprint
python3 -m living_atlas exposure PATH                  who owns, hosts and controls the providers PATH uses
python3 -m living_atlas fingerprint PATH               the Sovereignty Fingerprint, with its arithmetic
python3 -m living_atlas sphere PATH OpenAI             what one organization touches across the repository (name it in plain words; if it is ambiguous the error says so)
python3 -m living_atlas dossier PROVIDER               what is documented about one provider
python3 -m living_atlas coverage                       how deeply each of the 50 providers is documented
python3 -m living_atlas draft PATH --home AE --out DIR  a starting architecture and policy from a scan
python3 -m living_atlas govern check ARCH POLICY       enforce your rules (also: diff, graph, exposure, egress, paths, fingerprint)
```

Run the commands from this folder, or put this folder first on `PYTHONPATH`. `exposure`, `sphere`, `fingerprint`, `dossier` and `coverage` accept `--as-of YYYY-MM-DD` and `--json`. `map` accepts `--json` and `--out`; without `--out` it writes its page into the current folder.

## How to read the output

- Every relationship in the snapshot carries a status and its source citations (the document's address, when it was read, and a hash). They are in `claims.jsonl` inside the snapshot folder. The reports name relationships and show the claim they rest on, not the address. "reported" means a source says so. "verified" means it met the evidence bar for its kind of document.
- Dates on hosting and sub-processor relationships are the date of the source document or the day it was read, not the date the relationship began. "Since" means "as of that document".
- A host listed by a source says nothing about how much of a workload runs there. Where the text says providers share a host, read it as "they share it", not as a measure of risk.
- A provider listed as a sub-processor or host is a stated relationship. It does not say how much of a workload runs there.
- "Not documented" means the research has not found it, not that it does not exist. Research coverage is reported separately from the architecture scores and never inflates them.
- The product records relationships. It makes no statement about what any law requires and is not legal advice.
- Every report names the snapshot it was produced from and says its signature was verified, as "AndMaverick Living Atlas, snapshot ..., signature verified (...)".

## What it does not see

- It reads source, configuration and documentation files as text, by file type. It does not read notebooks, `.vue` or `.bicep` files, Makefiles, Gradle files, `go.mod`, or requirements files kept in a `requirements/` folder. It skips files larger than 1 MB, files with `.test.`, `.mock.` or `.min.` in the name, links, folders named `node_modules`, `dist`, `build`, `target`, `vendor`, `test`, `tests`, `coverage`, virtual environments and lock files, and says nothing when it does.
- It treats a repository named exactly for a domain as using its own address. It does not read an address or key written as a connection string for a database.
- It recognises specific SDK clients, provider addresses and manifest entries. A provider it does not know is named as not yet in the Atlas, not guessed. An address inside a comment or docstring can be read as a connection.
- A cloud region it cannot place in a country is not counted as a location. Google Cloud regions are not yet placed, and some Azure regions name a geography group, not a country. When a repository names such a region, the report says it was named and could not be placed.
- A provider's data location, domicile and host appear in the report only when the repository's own configuration or the snapshot's shared owners and hosts make them relevant. Use `dossier PROVIDER` for the full record of one provider.
- Coverage counts reflect research done so far. Most cells are "not yet documented". The ownership transparency score is shown only when ownership has been researched for every provider read.
- A provider the Atlas knows, but for which no ownership, hosting or processing relationship meets its evidence standard yet, is reported as "in the Atlas, with no relationship documented to its evidence standard yet". A provider the product sees but has no Atlas record for is reported as "seen in the repository, not linked to an Atlas record". The snapshot ships only relationships that a primary source states or that two independent authoritative sources state; weaker ones stay in AndMaverick's research until they are firmed up.
- It can misread a repository. A configuration that blocks a provider can look like a connection, a client that points at a different provider's address is reported as the SDK's own vendor, and text about where data stays is quoted as the repository's claim. Check the lines the report cites.
- A secret it recognises is masked before a line is shown. The masking is pattern based. Read a report before sharing it.

## Snapshots

The intelligence comes from a signed snapshot installed with the product. Each snapshot is signed by AndMaverick. A snapshot that is unsigned, altered, or signed by an unknown key is refused, and the product says so and stops. If `cryptography` is missing, the product refuses to read any snapshot. A newer snapshot can be read with `python3 -m living_atlas --snapshot FOLDER ...`.

## Licence

See LICENSE.txt and THIRD_PARTY.txt. The rule checker in `sovereign_map` and the files in `examples` are AndMaverick's open source engine under the MIT licence, in `sovereign_map/LICENSE`. Everything else is under LICENSE.txt.
