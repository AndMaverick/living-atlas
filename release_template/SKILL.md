---
name: sovereign-map
description: Use when a task involves AI or cloud data residency, data sovereignty, vendor or provider selection, who owns or hosts a dependency, jurisdiction or cross border transfer risk, or checking an architecture against residency rules. Scans a repository locally, traces each AI and cloud provider to its owner, host and country of incorporation from a signed snapshot, and enforces residency, control and transfer rules with JSON findings. Offline, read only.
when_to_use: The user asks which AI, LLM, cloud or SaaS vendors a codebase depends on, who owns or hosts a provider, where a vendor is incorporated, whether a vendor choice concentrates risk in one company or country, whether an architecture meets residency, localisation or sovereignty requirements, or wants a pull request gate on new data flows. Not for legal advice, vulnerability scanning, cost or code licence checks.
summary: Find who stands behind your AI and cloud providers, then enforce your own residency, control and transfer rules. Local, offline, signed evidence.
version: "1.0.0"
tags: [data-residency, sovereignty, vendor-risk, ai-governance, compliance, due-diligence, architecture-review]
keywords: [data residency, data sovereignty, vendor selection, subprocessor, jurisdiction, cross border transfer, LLM provider, ownership, hosting, SARIF, GCC, GDPR, localisation]
use_cases: [Which AI and cloud vendors does this repo depend on and who owns them, Check this architecture against our residency rules, Compare two AI providers on ownership hosting and jurisdiction, Block a pull request that sends customer data to a new region or vendor, Answer a regulator or customer question about where our AI runs]
license: Proprietary. LICENSE.txt has complete terms. The sovereign_map engine is MIT.
compatibility: Python 3.11 or newer and the cryptography package. Runs locally, no network access after install. Works in Claude Code, Codex CLI, Cursor and any agent that can run Python from a folder.
---

# sovereign.map

Tells you who stands behind the AI and cloud providers a codebase uses, and enforces your own residency, control and transfer rules against its architecture. Every relationship it reports cites its source and comes from a snapshot signed by AndMaverick. It runs on this machine, reads files and writes only what you ask it to.

## When to use it

- A task asks which AI, LLM, cloud or SaaS providers a repository depends on, or who owns, hosts or processes data for a provider (for example "who is behind this API", "is this vendor US owned", "where is this company incorporated").
- A vendor or model choice depends on ownership, hosting or jurisdiction, or on whether two options share the same parent or cloud ("OpenAI or Anthropic for resilience", "do these vendors concentrate us on one company").
- A data residency, sovereignty, localisation or cross border transfer review: a regulator, customer, board or security questionnaire asks where data is processed and who controls the systems.
- An architecture needs checking against residency, control or transfer rules, or a pull request should fail when it adds a flow to a new country or vendor.
- Due diligence on a dependency, an acquisition target or a supplier list.

## When not to use it

- Questions about what a law requires. It enforces the rules you write and states nothing about any statute.
- Vulnerability, secret or licence scanning, cost analysis, or performance. It does none of these.
- A repository with no AI or cloud providers in it. `providers` comes back empty, and empty `findings` then means nothing was found to report, not that the repository was checked and cleared. Do not run it speculatively.
- Anything that needs live traffic or runtime inspection. It reads source and configuration as text.

## Run it (for an agent)

Set up once, from this skill's folder: `pip install -r requirements.txt`. Use a virtual environment if the project has one. Run every command from this folder, or set `PYTHONPATH` to it. The repository you analyse can be anywhere.

Each command prints JSON with `--json` (for `govern`, `--format json`). Every JSON result carries `snapshot` and `signature`, so you can cite the evidence.

| Question | Command | What comes back |
|---|---|---|
| Which providers does this repo use, with findings | `python3 -m living_atlas map PATH --json` | `providers` found; `findings` ranked by consequence, each with `headline`, `detail`, `evidence` (file and line), `fix`; `fingerprint`; `snapshot`, `signature` |
| Who owns and hosts them, where incorporated | `python3 -m living_atlas exposure PATH --json` | `vendors` with `behind` (owners) and `hosts` (each with `status`, `coverage`, `data_locations`); `lines` in plain words; `unknown` and `undocumented` providers |
| What changed between two dates | `python3 -m living_atlas exposure PATH --since YYYY-MM-DD --json` | per provider, owners and jurisdictions before and after |
| What one company touches in this repo | `python3 -m living_atlas sphere PATH "Amazon" --json` | `ties` with relationship, status and claim id |
| Everything documented about one provider | `python3 -m living_atlas dossier openai --json` | `states` for ownership, governance, infrastructure, processing, jurisdiction |
| How well documented is a provider | `python3 -m living_atlas coverage --json` | per provider status for each of the five relationships |
| Starting rules from what the scan found | `python3 -m living_atlas draft PATH --home AE --out DIR` | `DIR/architecture.json` and `DIR/policy.json` to edit |
| Enforce rules | `python3 -m living_atlas govern check ARCH POLICY --format json` | `ok`, `findings` (rule, reason, `hint` with the fix), `summary`, `exposure`, `egress`; `--format sarif` for code scanning |
| Gate a change | `python3 -m living_atlas govern diff BEFORE AFTER POLICY --fail-on-new` | new and fixed violations; exit 1 only if the change adds an error |

Exit codes: `0` ok, `1` a rule gate was hit (`govern` only), `2` bad input or a snapshot that cannot be trusted. On exit 2 do not report any finding as fact; say the snapshot could not be verified.

Safe to run unattended: it makes no network call, reads the folder you name, and writes only the file you pass to `--out`. Planted secrets in a scanned repository are masked in every output.

Choose the command by the question. For a first look at an unknown repository run `map PATH --json`, then `exposure PATH --json` if the user wants ownership and hosting. Do not run `govern` until there is an architecture and a policy; `draft` creates a starting pair, but its data classes are a placeholder that the user must correct.

## What an agent may and may not say

- Say what the evidence says, with the `snapshot` id: "per snapshot 2026-12-01-xxxx, OpenAI Group PBC is owned by ... (reported)". The `status` tells how firm it is.
- "Not documented" means the research has not found it. It never means a relationship does not exist. `unknown` means the repository uses a provider the snapshot has no record of.
- A host or sub processor listed by a source is a stated relationship, not a measure of how much runs there.
- A provider's location is only what the repository itself states. If it says nothing, the finding says it does not say.
- Never turn a finding into a statement about legal compliance. The product records relationships and enforces rules the user wrote.
- Quote the line numbers in `evidence` so the user can check them. The tool can misread a configuration (a blocked provider can look like a connection), and `fix` suggests what to verify.

## Workflows worth repeating

- Before adding a new AI or cloud SDK: run `exposure PATH --json` before and after, and report whether a new owner, host or country appears.
- On every pull request that touches architecture: `govern diff main.json branch.json policy.json --fail-on-new`, and write the SARIF with `govern check ... --format sarif`.
- When choosing between two providers: `dossier A --json` and `dossier B --json`, then compare owners, hosts and jurisdiction, and say where the evidence is thin.
- On a schedule or before a review: `exposure PATH --since DATE` to see whether who stands behind your providers changed.
- Across many repositories: `portfolio FOLDER --out estate.html` joins them and shows which companies the whole estate leads back to.

## Hand something to a person

`map PATH --out report.html` writes one self contained report with the opening discovery, a map and the chain of companies behind each provider. `card PATH --out card.svg` writes one shareable image. Say where the file is; the person opens it in a browser.

## The five step journey

1. Discover: `python3 -m living_atlas map sample/acme-support-copilot --out report.html` reads a repository and finds the providers it uses.
2. Understand: open the report. Each provider is traced to the company behind it and the country that company is incorporated in.
3. Govern: `python3 -m living_atlas draft sample/acme-support-copilot --home US-East --out draft` writes a starting `architecture.json` and `policy.json` from what the scan found. A scan cannot see what data flows, so every flow carries one placeholder data class and the starter rule keeps processing and control in your home country. Edit both files to say what is true and what your rules are.
4. Enforce: `python3 -m living_atlas govern check draft/architecture.json draft/policy.json --lint` reports every flow that breaks a rule and says what would fix it. Use `--format sarif` for code scanning and `--fail-on error` as a build gate.
5. Monitor: `python3 -m living_atlas govern diff before.json after.json draft/policy.json --fail-on-new` fails a pull request only when a change adds a violation. `python3 -m living_atlas exposure PATH --since YYYY-MM-DD` shows whether who stands behind your providers changed between two dates.

A sample to try without your own code: `python3 -m living_atlas map sample/harbor-portal --out report.html`. The engine on its own, with its reference architecture, a retail bank assistant in the Gulf: `python3 -m living_atlas govern check examples/gulf_rag/architecture.json examples/gulf_rag/policy.json --lint`. It reports nine errors. `govern graph ARCH POLICY --format mermaid` draws it. The `govern` command is also available directly as `python3 -m sovereign_map`.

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
