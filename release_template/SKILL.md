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
python3 -m living_atlas sphere PATH "org:example"      what one organization touches across the repository
python3 -m living_atlas dossier PROVIDER               what is documented about one provider
python3 -m living_atlas coverage                       how deeply each of the 50 providers is documented
```

Add `--as-of YYYY-MM-DD` to read the relationships as they stood on a date. Add `--json` for machine readable output.

## How to read the output

- Every relationship cites its source and carries a status. "reported" means a source says so. "verified" means it met the evidence bar for its kind of document.
- A provider listed as a sub-processor or host is a stated relationship. It does not say how much of a workload runs there.
- "Not documented" means the research has not found it, not that it does not exist. Research coverage is reported separately from the architecture scores and never inflates them.
- The product records relationships. It makes no statement about what any law requires and is not legal advice.
- Every report names the snapshot it was produced from, as "AndMaverick Living Atlas, snapshot ...".

## Snapshots

The intelligence comes from a signed snapshot installed with the product. Each snapshot is signed by AndMaverick. A snapshot that is unsigned, altered, or signed by an unknown key is refused, and the product says so and stops. If `cryptography` is missing, the product refuses to read any snapshot. A newer snapshot can be read with `python3 -m living_atlas --snapshot FOLDER ...`.

## Licence

See LICENSE.txt and THIRD_PARTY.txt.
