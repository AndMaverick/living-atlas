4 of 5 model providers with documented infrastructure document Amazon.com, Inc. among their hosts.

Snapshot 2026-12-01-e3400dd1a249, as of 2026-12-01.
Population: 5. model providers with documented infrastructure, out of 10 model providers listed.

Method: A provider counts if any documented host resolves to this ultimate parent.

Claims behind it (5; status counts {'reported': 5}):

- org:hugging-face-inc runs_on org:amazon-web-services-inc (from 2023-03-28, reported), claim 0c78943500ac
    official_documentation: https://huggingface.co/privacy retrieved 2026-12-01T07:18:02Z, extract sha256 5bc8ebfe828b4205
- org:anthropic runs_on org:amazon-web-services-inc (from 2026-10-15, reported), claim 1c9f9c91f972
    independent_reporting: https://conductatlas.com/platform/anthropic/anthropic-sub-processors/ retrieved 2026-12-01T07:00:00Z, extract sha256 c86e6170a6c4acb3
- org:amazon.com-inc owns org:amazon-web-services-inc (from 2025-12-31, reported), claim 3fdc0bc80f26
    regulatory_filing: https://www.sec.gov/Archives/edgar/data/1018724/000101872426000004/amzn-20251231xex211.htm retrieved 2026-12-01T06:40:00Z, extract sha256 8118ff1542275ea9
- org:x-ai runs_on org:amazon-web-services-inc (from 2026-12-01, reported), claim 509195a61fa6
    contractual_disclosure: https://x.ai/legal/subprocessor-list retrieved 2026-12-01T07:13:39Z, extract sha256 3fbf77a1dfeb41f5
- org:openai-group-pbc runs_on org:amazon-web-services-inc (from 2026-10-14, reported), claim d693aca96313
    contractual_disclosure: https://openai.com/policies/sub-processor-list/ retrieved 2026-12-01T06:40:00Z, extract sha256 0205d41c747e0727

extracts: summaries returned by the fetch tool, hashed as saved. No claim is yet anchored to an archived primary document.
Reproduce: python3 tools/dispatch_analysis.py --as-of 2026-12-01 --evidence
AndMaverick Living Atlas, snapshot 2026-12-01-e3400dd1a249.
