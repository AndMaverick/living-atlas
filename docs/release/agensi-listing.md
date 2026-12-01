> Update 2026-12-01 for the listing owner: 1.0.0 now contains two engines under one entry point. The Sovereignty Engine (the original open source sovereign.map: residency, control and transfer rules, findings with fixes, a pull request gate, SARIF, Mermaid and DOT) and the Living Atlas intelligence (repository discovery, ownership and hosting chains, Sovereignty Cards, the estate view). The journey is discover, understand, govern, enforce, monitor. The text below was written before the engine was added and describes only the intelligence side. Facts to use: `docs/release/customer-journey.md`.

# Agensi listing: sovereign.map

Status: drafted for AndMaverick's edit. Nothing has been sent to Agensi. No samples of his own writing were available, so this is plain product copy to be put in his voice before it goes anywhere.

Price: $40.

Name: sovereign.map

Tagline: See who really stands behind the AI and cloud providers your code depends on.

Short description (under 200 characters): Point it at a repository. It reads the code locally and shows who owns, hosts and processes for each AI and infrastructure provider, with sources. Nothing leaves your machine.

Category: Developer tools, security and compliance.

Tags: ai infrastructure, vendor risk, data residency, supply chain, sovereignty, due diligence.

## Description

Your repository calls OpenAI, keeps a replica in another country, and sends events to an analytics service. Who is actually behind all of that?

sovereign.map reads your code locally and shows you. In one command it produces a report you will want to open: it leads with the single most consequential thing it found, draws where your data goes, and then shows what your stack stands on.

**What your stack stands on.** A diagram that follows each provider to the company it leads back to and on to where that company is incorporated. Ownership, a minority stake and hosting are drawn as different things. Hover a name and its thread lights up. This is where it gets interesting: the sample app in the box has four providers that look unrelated, and three of them lead back to one company.

**One image to show someone.** `card` writes a single shareable image drawn as an intelligence brief: the company that reaches into the most of your providers at the centre, five evidence meters beneath, and the snapshot it was drawn from printed on it.

**Your whole estate in one view.** Point `portfolio` at a folder of repositories. It reads each one and joins them: which companies stand behind all of it, which providers you lean on most, where those companies are incorporated. Every repository flows into the few companies they converge on: concentration you cannot see from any single repository.

**Evidence you can defend.** Every relationship in the snapshot carries its status and the source it rests on. The snapshot ships only relationships that a primary document states. Where nothing is documented it says so, and draws the gap, rather than guessing.

You also get:

- Findings tied to the exact lines of your code, such as a replica region in another country, a service called but not declared, or a provider with no stated location.
- A Sovereignty Fingerprint with every calculation shown beside the score, and a research coverage view that never inflates it.
- `dossier` for any of 50 providers: owners, governance, hosts, and the processors that handle its data, with where each applies.
- A signed snapshot of 140 sourced relationships, checked on every run. An altered snapshot is refused.
- Sixteen invented sample apps in the box, so your first report and a full estate view appear before you touch your own code.

Private by design. It runs on your machine. No account, no upload, no usage tracking, no network call during analysis. The report is one self contained file with no outside requests. Secrets it recognises in your code are masked before any line is shown.

## What it is not

It is not legal or compliance advice and makes no statement about what any law requires. It does not measure how much of a workload runs on any provider. It reads source, configuration and documentation files by type, and says in the documentation what it skips. Research coverage is partial: 49 of 200 relationship cells across 40 providers are documented so far, and the product reports that figure rather than hiding it.

## Requirements

Python 3.11 or newer and one package, `cryptography`, installed once with `pip install -r requirements.txt`. Tested on Linux, macOS and Windows with Python 3.11, 3.12 and 3.13.

## Install and first run

1. Unzip. Run `pip install -r requirements.txt` once.
2. See it at once on a sample: `python3 -m living_atlas map sample/harbor-portal --out report.html`, then open `report.html`.
3. Try your own code: `python3 -m living_atlas map /path/to/repo --out report.html`
4. Try your whole estate: `python3 -m living_atlas portfolio /path/to/your/repos --out estate.html`

## Licence

A commercial licence from AndMaverick LLC. One purchase covers use on computers you own or control, for your own business, including the reports it produces. It does not allow redistribution, hosted resale, or extracting the snapshot into another dataset. Full text in LICENSE.txt.

## Support and updates

Questions to research@andmaverick.com. New signed snapshots are published by AndMaverick from time to time, with no promised schedule.

## Delivery file

sovereign-map.zip, with SHA256 in sovereign-map.SHA256SUMS.

## Listing images (supplied with the package)

1. The discovery: the opening finding and the map of where the data goes.
2. What your stack stands on: providers, the companies they lead back to, where those companies are incorporated.
3. Pull the thread: one company selected, everything behind it lit.
4. The Sovereignty Card.
5. The estate view.

All five are made from the sample apps in the box, which are invented. They are not real companies.
