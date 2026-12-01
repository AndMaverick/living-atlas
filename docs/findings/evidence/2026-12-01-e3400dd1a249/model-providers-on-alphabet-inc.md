4 of 5 model providers with documented infrastructure document Alphabet Inc. among their hosts.

Snapshot 2026-12-01-e3400dd1a249, as of 2026-12-01.
Population: 5. model providers with documented infrastructure, out of 10 model providers listed.

Method: A provider counts if any documented host resolves to this ultimate parent.

Claims behind it (5; status counts {'reported': 5}):

- org:cohere-inc runs_on org:google-llc (from 2026-12-01, reported), claim 71958fb68d6b
    contractual_disclosure: https://trustcenter.cohere.com retrieved 2026-12-01T07:14:03Z, extract sha256 7c3450563cd2917c
- org:openai-group-pbc runs_on org:google-llc (from 2026-10-14, reported), claim 86dc0a9205e9
    contractual_disclosure: https://openai.com/policies/sub-processor-list/ retrieved 2026-12-01T06:40:00Z, extract sha256 0205d41c747e0727
- org:alphabet-inc owns org:google-llc (from 2025-12-31, reported), claim c337a622c0f2
    regulatory_filing: https://www.sec.gov/Archives/edgar/data/1652044/000165204426000018/googexhibit2101q42025.htm retrieved 2026-12-01T06:40:00Z, extract sha256 6547d25c76aa61a8
- org:hugging-face-inc runs_on org:google-llc (from 2023-03-28, reported), claim e4fbf7a5765d
    official_documentation: https://huggingface.co/privacy retrieved 2026-12-01T07:18:02Z, extract sha256 5bc8ebfe828b4205
- org:anthropic runs_on org:google-llc (from 2026-10-15, reported), claim e861018ac7dd
    independent_reporting: https://conductatlas.com/platform/anthropic/anthropic-sub-processors/ retrieved 2026-12-01T07:00:00Z, extract sha256 c86e6170a6c4acb3

extracts: summaries returned by the fetch tool, hashed as saved. No claim is yet anchored to an archived primary document.
Reproduce: python3 tools/dispatch_analysis.py --as-of 2026-12-01 --evidence
AndMaverick Living Atlas, snapshot 2026-12-01-e3400dd1a249.
