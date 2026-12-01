Microsoft Corporation appears in the documented infrastructure, ownership or processing of 11 of 40 companies.

Snapshot 2026-12-01-e3400dd1a249, as of 2026-12-01.
Population: 40. listed providers that are companies in their own right; products of a larger company (Google AI, Google Cloud, Firebase, Microsoft Azure, Microsoft Entra, Alibaba Qwen, Alibaba Cloud, SendGrid, Slack, Oracle Cloud) are excluded because a parent's ties say nothing about the product's own.

Method: A company counts once if the ultimate parent is behind any of its documented hosts, owners or processors. Hosts the customer chooses are not counted. Companies with nothing documented stay in the denominator.

Claims behind it (13; status counts {'reported': 13}):

- org:openai-group-pbc runs_on org:microsoft-corp (from 2026-10-14, reported), claim 0496c4703a13
    contractual_disclosure: https://openai.com/policies/sub-processor-list/ retrieved 2026-12-01T06:40:00Z, extract sha256 0205d41c747e0727
- org:openai-group-pbc subprocessor_of org:databricks-inc (from 2026-06-09, reported), claim 05ef0d5a87f1
    contractual_disclosure: https://www.databricks.com/subprocessors retrieved 2026-12-01T07:13:39Z, extract sha256 1d100ec2d98f7954
- org:pinecone-systems-inc runs_on org:microsoft-corp (from 2026-09-24, reported), claim 1e146f224364
    independent_reporting: https://www.blocksandfiles.com/ai-ml/2026/09/24/byoc-pinecone-vector-database-managed-service-expands-to-aws-azure-gcp/5298778 retrieved 2026-12-01T07:00:00Z, extract sha256 ffa5dab542f325dd
- org:stripe runs_on org:microsoft-corp (from 2026-09-27, reported), claim 5c8e66ea0fd5
    contractual_disclosure: https://stripe.com/en-be/legal/service-providers retrieved 2026-12-01T07:00:00Z, extract sha256 ed0ec1b28299c107
- org:openai-foundation owns org:openai-group-pbc (from 2025-10-28, reported), claim 6527ddb7e5b1
    company_statement: https://openai.com/our-structure retrieved 2026-12-01T06:40:00Z, extract sha256 6fe5e009385634f4
- org:datadog-inc runs_on org:microsoft-corp (from 2026-11-20, reported), claim 7ac3c5219051
    contractual_disclosure: https://datadoghq.com/ja/legal/subprocessors retrieved 2026-12-01T07:00:00Z, extract sha256 559f90d745df22f5
- org:new-relic-inc runs_on org:microsoft-corp (from 2026-12-01, reported), claim 7f4ab385764a
    contractual_disclosure: https://newrelic.com/sub-processors retrieved 2026-12-01T07:00:00Z, extract sha256 ffdb8f77552dc9f4
- org:openai-group-pbc subprocessor_of org:grafana-labs (from 2026-12-01, reported), claim 8d436c986b7f
    contractual_disclosure: https://grafana.com/legal/list-of-subprocessors/ retrieved 2026-12-01T07:13:39Z, extract sha256 8ca6d00d54571639
- org:openai-group-pbc subprocessor_of org:upstash-inc (from 2026-12-01, reported), claim 905ce9cefbfb
    contractual_disclosure: https://upstash.com/trust/subprocessors.pdf retrieved 2026-12-01T07:13:39Z, extract sha256 ee05357dfd5f6f3d
- org:zilliz runs_on org:microsoft-corp (from 2026-12-01, reported), claim 91b8b36b3a72
    contractual_disclosure: https://zilliz.com/trust-center/subprocessors-list retrieved 2026-12-01T07:11:18Z, extract sha256 14fcc662f60878f7
- org:microsoft-corp owns org:openai-group-pbc (from 2025-10-28, reported), claim c96150e8186e
    company_statement: https://openai.com/our-structure retrieved 2026-12-01T06:40:00Z, extract sha256 6fe5e009385634f4
- org:vercel-inc runs_on org:microsoft-corp (from 2026-03-17, reported), claim eaf0bab29e10
    contractual_disclosure: https://vercel.com/legal/dpa retrieved 2026-12-01T07:18:02Z, extract sha256 5f4edcbbbf523d0b
- org:anthropic runs_on org:microsoft-corp (from 2026-10-15, reported), claim eb4289c394b9
    independent_reporting: https://conductatlas.com/platform/anthropic/anthropic-sub-processors/ retrieved 2026-12-01T07:00:00Z, extract sha256 c86e6170a6c4acb3

extracts: summaries returned by the fetch tool, hashed as saved. No claim is yet anchored to an archived primary document.
Reproduce: python3 tools/dispatch_analysis.py --as-of 2026-12-01 --evidence
AndMaverick Living Atlas, snapshot 2026-12-01-e3400dd1a249.
