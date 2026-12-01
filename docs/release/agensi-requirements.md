# What Agensi and the agent tools require, established 2026-12-01

Sources are Agensi's own pages and the open Agent Skills specification, read on this date. Anything Agensi did not state is marked unknown. Nothing here was confirmed with Agensi directly.

## Skill format (agentskills.io specification, which Agensi says it is built on)

- A skill is a folder with `SKILL.md`. Frontmatter requires `name` (up to 64 characters, lowercase letters, digits and single hyphens, must match the folder name) and `description` (up to 1024 characters, what it does and when to use it).
- Agents load progressively: name and description at startup, the full SKILL.md when the skill is chosen (under 5000 tokens recommended, under 500 lines), other files only on demand.
- Claude Code combines `description` and `when_to_use` under a cap of 1536 characters, and all skills share a listing budget of about 1 percent of the context window. When it is exceeded, descriptions of the least used skills are dropped first, so a skill that is never invoked loses its description. The name stays. Trigger words therefore belong at the front of the description.
- `when_to_use` is read by Claude Code, Codex CLI and OpenClaw. Other agents may ignore it, so the description carries the triggers on its own.

## Agensi

- Upload one ZIP with one top level folder named after the skill and SKILL.md at its root. The upload form reads `name`, `description`, `summary`, `version`, `tags`, `keywords` and `use_cases` from the frontmatter. Names are unique across Agensi.
- Text and code files only. Executables and binaries are blocked, as are dependency folders and symlinks. Limits: 50 MB zip, 1000 files, and a buyer's agent receives every SKILL.md plus up to 200 other text files within 6 million characters. sovereign.map is 139 files and about 450 thousand characters.
- Every listing gets an automated security scan (prompt injection, exfiltration, dangerous commands, secrets, obfuscation, network access) and a human quality review. Approval usually takes a few hours and up to 48.
- Discovery: buyers browse by category or describe the job in plain words to an AI search. Agents connected through the Agensi MCP server search and load skills themselves. Descriptions are what both use.
- Creators keep 70 percent of each sale.

## The delivery model is the open question

Agensi states that purchases are delivered through its MCP server only, that buyers cannot download a ZIP, and that the licence forbids saving any part of a skill to disk. Scripts are described as running in the buyer's session: the agent writes each script unchanged to a temporary file, runs it and deletes it, and each script runs alone and cannot read other files in the package. Their guideline is under 20 KB of logic per script, with any data embedded in the script.

sovereign.map is a multi file Python package (about 300 KB of code across modules that import each other) that reads a signed snapshot folder from disk and needs the `cryptography` package installed. As built, it runs from a folder. Whether Agensi's delivery can place a multi file package and its data in a working folder and run it, or can install a dependency, is not stated in anything public. If it cannot, the product as built cannot run from an Agensi purchase.

Questions only Agensi can answer, in order of importance:
1. Can a listing's scripts and data files be written together into one working folder in the buyer's session, so that `python3 -m living_atlas` runs with its package imports and the signed snapshot beside it?
2. Can a skill require `pip install cryptography`, or is a skill limited to the Python standard library?
3. Does a listing that bundles about 140 text files, 450 thousand characters and one Python package pass the scan? Specific concern: the word "subprocessor" appears 143 times in the snapshot data, and a pattern scan for "subprocess" could flag it.
4. Is the licence notice added to each paid load compatible with the commercial licence in the package?
5. Will the human review accept a skill whose evidence snapshot is a data file the agent reads, rather than instructions?

## What was optimised without waiting for answers

SKILL.md frontmatter and body were rewritten to the specification and to how agents choose between skills: a description that opens with "Use when", the triggers repeated as keywords and use cases, an explicit "when not to use it", exact non interactive commands with JSON output and exit codes, rules for what an agent may and may not claim from the output, and repeatable engineering workflows. These improvements hold in Claude Code, Codex CLI, Cursor and any folder based agent whatever Agensi decides.
