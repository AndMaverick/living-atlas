# The customer journey, run on the shipped 1.0.0 package

Recorded 2026-12-01 from the unzipped package in a clean folder, with its one dependency installed, using the bundled invented sample app. Each command is what a customer types. Output is shown as printed, trimmed where marked. In steps 4 and 5 the edits a customer would make by hand in the two JSON files (real locations, real data classes, their own rules) were applied by a short script for the recording.

## 1. Discover and understand
```
$ python3 -m living_atlas map sample/acme-support-copilot --out report.html
sovereign.map  acme-support-copilot
  Read 5 files, recognised 6 providers, and followed who owns and hosts them in the signed snapshot, in 0.00s.

  Every location this repo states is in the United States. It never says where Anthropic and OpenAI run.
  Amazon reaches into 5 of your 6 providers: it owns AWS; it is one of the documented hosts of Anthropic, PostHog and Sentry; it hosts part of OpenAI. Every company the snapshot can trace is incorpora

  Open report.html, then hover a company to follow its thread.
  Share a one image summary: python3 -m living_atlas card sample/acme-support-copilot --out card.svg
  AndMaverick Living Atlas, snapshot 2026-12-01-a590a3c4c1da, signature verified (release-2026-12).
```

## 2. Govern: turn the scan into rules to edit
```
$ python3 -m living_atlas draft sample/acme-support-copilot --home US-East --out draft
sovereign.map  draft for acme-support-copilot
  Wrote draft/architecture.json and draft/policy.json: 6 providers, placed where your repository says and otherwise unknown.
  The data classes are a placeholder, because a scan cannot see what data flows. Edit both files, then enforce them:
    python3 -m living_atlas govern check draft/architecture.json draft/policy.json --lint
  Note: Anthropic: the repository does not say where it runs, so its location is unknown.
  (notes trimmed)
```

## 3. Enforce: the unedited draft fails honestly, because the scan cannot see where five providers run or what data flows
```
$ python3 -m living_atlas govern check draft/architecture.json draft/policy.json
sovereign.map 0.2.0  fingerprint 90be381b730ccf91
7 nodes, 6 flows: 4 errors, 4 warnings
  ERROR   processing [acme-support-copilot -> Anthropic [application-data]]: application-data may not be processed in an unknown location (Anthropic)
          fix: permitted: US; compliant provider already in this architecture: AWS, PostHog
  ERROR   processing [acme-support-copilot -> OpenAI [application-data]]: application-data may not be processed in an unknown location (OpenAI)
          fix: permitted: US; compliant provider already in this architecture: AWS, PostHog
  (exit 1)
```

## 4. Enforce again after the owner states locations, data classes and rules
```
$ python3 -m living_atlas govern check arch.json policy.json
sovereign.map 0.2.0  fingerprint 8df694ddf6f41c74
7 nodes, 6 flows: 0 errors, 0 warnings
  exposure customer-pii: US, US-East
  exposure telemetry: US, US-East
  egress from US: 0 flow(s)
PASS
```

## 5. Monitor: a pull request adds a vendor in Singapore that receives customer data
```
$ python3 -m living_atlas govern diff arch.json arch-after.json policy.json --fail-on-new
NEW      error control: customer-pii is handled by Summariser, operated under SG law
NEW      error processing: customer-pii may not be processed in SG (Summariser)
EXPOSED  customer-pii now also touches SG
EGRESS   acme-support-copilot -> Summariser [customer-pii]
WORSE
  (exit 1)
```

## 6. The original engine on its reference architecture
```
$ python3 -m living_atlas govern check examples/gulf_rag/architecture.json examples/gulf_rag/policy.json
sovereign.map 0.2.0  fingerprint 50d4fa78e3addb35
10 nodes, 10 flows: 9 errors, 0 warnings
  ERROR   control [vector-db -> embeddings-api [financial-records]]: financial-records is handled by embeddings-api, operated under US law
  (exit 1, nine errors, each with a fix)
```
