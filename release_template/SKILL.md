---
name: sovereign-map
description: Read a code repository locally and report which AI and infrastructure providers it depends on, who owns and hosts them, where they are domiciled, and how concentrated that dependence is. Nothing leaves the machine.
---

# sovereign.map

sovereign.map reads a repository as text and reports who stands behind the providers it uses: who owns each one, which cloud hosts it, who processes data for it, and where each is domiciled. It also scores the repository's Sovereignty Fingerprint and shows the arithmetic.

## The promise

It runs entirely on this machine. No account, no repository upload, no external processing, no usage tracking, and no network call during analysis. It is Python 3.11 or newer. One package must be installed first, `cryptography`, which checks the snapshot signature: `pip install -r requirements.txt`. Installing it is the only time anything needs a network.

## Run it

From this folder:

```
python3 -m living_atlas map PATH --out report.html     a page with findings, who is behind each provider, and the fingerprint
python3 -m living_atlas exposure PATH                  who owns, hosts and controls the providers PATH uses
python3 -m living_atlas fingerprint PATH               the Sovereignty Fingerprint, with its arithmetic
python3 -m living_atlas sphere PATH OpenAI             what one organization touches across the repository (name it in plain words)
python3 -m living_atlas dossier PROVIDER               what is documented about one provider
python3 -m living_atlas coverage                       how deeply each of the 50 providers is documented
```

Run the commands from this folder, or put this folder first on `PYTHONPATH`. `exposure`, `sphere`, `fingerprint`, `dossier` and `coverage` accept `--as-of YYYY-MM-DD` and `--json`. `map` accepts `--json` and `--out`; without `--out` it writes its page into the current folder.

## How to read the output

- Every relationship in the snapshot carries a status and its source citations (the document's address, when it was read, and a hash). They are in `claims.jsonl` inside the snapshot folder. The reports name relationships and show the claim they rest on, not the address. "reported" means a source says so. "verified" means it met the evidence bar for its kind of document.
- Dates on hosting and sub-processor relationships are the date of the source document, not the date the relationship began. "Since" means "as of that document".
- A provider listed as a sub-processor or host is a stated relationship. It does not say how much of a workload runs there.
- "Not documented" means the research has not found it, not that it does not exist. Research coverage is reported separately from the architecture scores and never inflates them.
- The product records relationships. It makes no statement about what any law requires and is not legal advice.
- Every report names the snapshot it was produced from and says its signature was verified, as "AndMaverick Living Atlas, snapshot ..., signature verified (...)".

## What it does not see

- It reads source, configuration and documentation files as text. It skips folders named `node_modules`, `dist`, `build`, `target`, `vendor`, `test`, `tests`, `coverage` and virtual environments, and lock files.
- It recognises specific SDK clients, provider addresses and manifest entries. A provider it does not know is named as not yet in the Atlas, not guessed. An address inside a comment or docstring can be read as a connection.
- A cloud region it cannot place in a country is not counted as a location. Google Cloud regions are not yet placed, and some Azure regions name a geography group, not a country.
- A provider's data location, domicile and host appear in the report only when the repository's own configuration or the snapshot's shared owners and hosts make them relevant. Use `dossier PROVIDER` for the full record of one provider.
- Coverage counts and the ownership transparency score reflect research done so far. Most cells are "not yet documented".

## Snapshots

The intelligence comes from a signed snapshot installed with the product. Each snapshot is signed by AndMaverick. A snapshot that is unsigned, altered, or signed by an unknown key is refused, and the product says so and stops. If `cryptography` is missing, the product refuses to read any snapshot. A newer snapshot can be read with `python3 -m living_atlas --snapshot FOLDER ...`.

## Licence

See LICENSE.txt and THIRD_PARTY.txt.
