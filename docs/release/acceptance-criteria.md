# sovereign.map launch acceptance criteria

Defined 2026-12-01 before the final work began. The standard is Level 4: enterprise grade commercial software at $40. `tools/acceptance.py PACKAGE.zip` checks C1 to C7, C9 and C11 mechanically. The rest are checked by reading, as noted.

Priority classes. P0: security, credential exposure, materially false findings, broken functionality, compromised IP. P1: installation failure, poor customer experience, inadequate documentation, anything that undermines the purchase. P2: cosmetic, refinement, future.

| # | Criterion | Check |
|---|---|---|
| C1 | The package unzips to one folder, matches its published SHA256, and runs with Python 3.11+ and only `cryptography` installed. | acceptance.py |
| C2 | The snapshot is signed by the permanent release key. An altered or unsigned snapshot is refused and nothing is presented as fact. | acceptance.py |
| C3 | No network use. Every command succeeds with network access disabled. No network capable imports in the package. | acceptance.py, build audit |
| C4 | Only the allowlisted files ship. The snapshot holds claims, dossiers, targets and its signed record. No history, no superseded claims, no derivation, no research notes, no archived documents, no tooling. | acceptance.py, build audit |
| C5 | Secrets in a scanned repository never appear in any output. | acceptance.py (planted fakes) |
| C6 | Every shipped claim is grade A, B or S under the evidence standard, and cites a source. Findings do not claim more than the evidence shows, including about geography. | acceptance.py, test suite |
| C7 | A buyer gets a result on first run: all six commands work on four sample repositories, the report leads with the most consequential finding, names its snapshot and says the signature was verified. | acceptance.py, visual read |
| C8 | Customer documentation: quick start, how to read output, what it does not see, snapshots, licence. Marketplace listing and install steps written. | read |
| C9 | The licence is complete except the governing law, which is a build input. A final build refuses to run without it. | acceptance.py, build audit |
| C10 | Research integrity: evidence composition is disclosed with any figure. Unsupported claims are withheld, not shipped. Open research items are listed. | launch-readiness.md |
| C11 | Authorship: every commit is by AndMaverick. No attribution, session or generator text in the package or the repository. | acceptance.py, pre push scan |
| C12 | The full test suite passes once at the end. | pytest |
