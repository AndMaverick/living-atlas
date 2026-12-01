# Agensi listing: sovereign.map

Status: drafted for AndMaverick's edit. Nothing has been sent to Agensi. No samples of his own writing were available, so this is plain product copy to be put in his voice before it goes anywhere.

Price: $40.

Name: sovereign.map

Tagline: See who really stands behind the AI and cloud providers your code depends on.

Short description (under 200 characters): Point it at a repository. It reads the code locally and shows who owns, hosts and processes for each AI and infrastructure provider, with sources. Nothing leaves your machine.

Category: Developer tools, security and compliance.

Tags: ai infrastructure, vendor risk, data residency, supply chain, sovereignty, due diligence.

## Description

Your repository calls OpenAI, stores data in a cloud region, and sends events to an analytics service. Do you know who owns each of them, which cloud each one runs on, who processes data for them, and where they are incorporated?

sovereign.map reads a repository as text and answers that. In one command it produces a report that leads with the most consequential finding, draws where your data goes, shows who stands behind each provider, and scores the repository's Sovereignty Fingerprint with the arithmetic beside every score.

What you get:

- A report page for any repository, from one command, with no service to wait on.
- Who owns, governs, hosts and processes for each provider it recognises, each relationship with a status and the source it rests on.
- Concentration you would not see from the manifest: providers that look independent but share an owner or a host.
- Findings tied to the exact lines of your code, such as a replica region in another country, a service called but not declared, or a provider with no stated location.
- A Sovereignty Fingerprint across five dimensions, with every calculation shown, and a research coverage view that never inflates the scores.
- A snapshot of 137 sourced relationships, covering 50 recognised providers, signed by AndMaverick, checked every time you run it.

Private by design. It runs on your machine. No account, no upload, no usage tracking, no network call during analysis. Secrets it recognises in your code are masked before any line is shown.

Honest by design. It ships only relationships that a primary document states. Where the research has not found something, it says "not documented", never a guess. Every report names its snapshot. Where it cannot see something, it says so.

## What it is not

It is not legal or compliance advice and makes no statement about what any law requires. It does not measure how much of a workload runs on any provider. It reads source, configuration and documentation files by type, and says in the documentation what it skips. Research coverage is partial: 49 of 200 relationship cells across 40 providers are documented so far, and the product reports that figure rather than hiding it.

## Requirements

Python 3.11 or newer and one package, `cryptography`, installed once with `pip install -r requirements.txt`. Developed and tested on Linux. It is plain Python, so it is expected to run on macOS and Windows, but only Linux has been verified.

## Install and first run

1. Unzip. Run `pip install -r requirements.txt` once.
2. In the folder: `python3 -m living_atlas map /path/to/repo --out report.html`
3. Open `report.html`.

## Licence

A commercial licence from AndMaverick LLC. One purchase covers use on computers you own or control, for your own business, including the reports it produces. It does not allow redistribution, hosted resale, or extracting the snapshot into another dataset. Full text in LICENSE.txt.

## Support and updates

Questions to research@andmaverick.com. New signed snapshots are published by AndMaverick from time to time, with no promised schedule.

## Delivery file

sovereign-map.zip, with SHA256 in sovereign-map.SHA256SUMS.
