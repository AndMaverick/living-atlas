"""Build the Living Atlas claims file from saved source extracts.

Every claim below names the extract it rests on and the exact words it relies on.
The build refuses to run if any quoted words are missing from the saved extract
or if an extract's hash no longer matches PROVENANCE.json. Status comes from
living_atlas.evidence: authority, independence, specificity and freshness.
Nothing here is inferred.
"""
from __future__ import annotations

import hashlib
from datetime import date
import json
import os
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from living_atlas.evidence import assess  # noqa: E402
from living_atlas.model import Claim, Source  # noqa: E402
from living_atlas.store import Atlas  # noqa: E402

SRC = os.path.join(ROOT, "living_atlas", "data", "atlas", "sources")
OUT = os.path.join(ROOT, "living_atlas", "data", "atlas", "claims.jsonl")
RECORDED_AT = "2026-12-01T07:18:42Z"
TODAY = date(2026, 12, 1)  # the date freshness is measured from, fixed so the build is repeatable

# Each entry: subject, predicate, object, valid_from, attrs, support=[(extract, [quotes])]
# Quotes are copied from the saved extract text and checked against it.
CLAIMS = [
    # Ownership ---------------------------------------------------------
    dict(s="org:amazon.com-inc", p="owns", o="org:amazon-web-services-inc", vf="2025-12-31",
         attrs={"specificity": 0.85, "spec_note": "start of ownership not stated", "basis": "listed as a significant subsidiary; the start of ownership is not stated, date is the period of the annual report"},
         support=[("amazon_ex21", ['"Amazon Web Services, Inc."', '"LIST OF SIGNIFICANT SUBSIDIARIES."'])]),
    dict(s="org:alphabet-inc", p="owns", o="org:google-llc", vf="2025-12-31",
         attrs={"specificity": 0.85, "spec_note": "start of ownership not stated", "basis": "listed as a subsidiary as of the date stated; the start of ownership is not stated"},
         support=[("alphabet_ex21", ['"Google LLC"', '"a list of subsidiaries of Alphabet Inc."', '"as of December 31, 2025"'])]),
    dict(s="org:twilio-inc", p="owns", o="org:segment-io-inc", vf="2020-11-02",
         attrs={"basis": "acquisition completed"},
         support=[("twilio_press", ['"today announced the successful completion of its previously announced acquisition of Segment"', '"November 02, 2020"']),
                  ("twilio_8k", ['"completed its previously announced acquisition of Segment.io, Inc."', 'On November 2, 2020, Twilio Inc.'])]),
    dict(s="org:microsoft-corp", p="owns", o="org:github", vf="2018-10-26",
         attrs={"basis": "acquisition completed"},
         support=[("microsoft_github", ['"Microsoft has completed its acquisition of GitHub."', 'October 26, 2018'])]),
    dict(s="org:openai-foundation", p="owns", o="org:openai-group-pbc", vf="2025-10-28",
         attrs={"share": 0.26, "basis": "date is when the structure was announced"},
         support=[("openai_structure", ['"the OpenAI Foundation holds a 26% equity stake in OpenAI Group."',
                                         '"The OpenAI Foundation continues to control the OpenAI Group."',
                                         '"announced on October 28, 2025."'])]),
    dict(s="org:openai-foundation", p="governs", o="org:openai-group-pbc", vf="2025-10-28",
         attrs={"basis": "controls the group and appoints all members of its board; date is when the structure was announced"},
         support=[("openai_structure", ['"The OpenAI Foundation continues to control the OpenAI Group."',
                                         '"appoints all members of the board of directors of OpenAI Group."',
                                         '"announced on October 28, 2025."'])]),
    dict(s="org:microsoft-corp", p="owns", o="org:openai-group-pbc", vf="2025-10-28",
         attrs={"share": 0.27, "precision": "roughly", "basis": "date is when the structure was announced"},
         support=[("openai_structure", ['"Microsoft holds roughly 27% of OpenAI Group."', '"announced on October 28, 2025."'])]),
    # Domicile ----------------------------------------------------------
    dict(s="org:amazon-web-services-inc", p="domiciled_in", o="jur:US", vf="2025-12-31",
         attrs={"state": "Delaware", "basis": "jurisdiction column of the subsidiary list"},
         support=[("amazon_ex21", ['"Delaware"', '"Amazon Web Services, Inc."'])]),
    dict(s="org:google-llc", p="domiciled_in", o="jur:US", vf="2025-12-31",
         attrs={"state": "Delaware", "basis": "jurisdiction column of the subsidiary list"},
         support=[("alphabet_ex21", ['"Google LLC"', 'Delaware'])]),
    dict(s="org:twilio-inc", p="domiciled_in", o="jur:US", vf="2020-11-02",
         attrs={"state": "Delaware", "basis": "state of incorporation on the cover page of the filing"},
         support=[("twilio_8k", ['"Delaware | 001-37806 | 26-2574840,"', '"(State or other Jurisdiction of Incorporation)."'])]),
    dict(s="org:posthog-inc", p="domiciled_in", o="jur:US", vf="2026-06-29",
         attrs={"specificity": 0.85, "spec_note": "based in, not incorporated in", "state": "California", "basis": "based_in, from a non binding summary; incorporation is not stated"},
         support=[("posthog_terms", ['"the laws of the State of California, United States,"', '"where PostHog is based."'])]),
    dict(s="org:amazon.com-inc", p="domiciled_in", o="jur:US", vf="2025-12-31",
         attrs={"state": "Delaware", "basis": "cover page of the annual report, read from a mirror of the filing on fortune.com"},
         support=[("amazon_10k", ['"AMAZON.COM, INC."', '"Delaware"', '"For the fiscal year ended December 31, 2025"'])]),
    dict(s="org:alphabet-inc", p="domiciled_in", o="jur:US", vf="2025-12-31",
         attrs={"state": "Delaware", "basis": "cover page of the annual report"},
         support=[("alphabet_10k", ['"Alphabet Inc."', '"Delaware"', '"For the fiscal year ended December 31, 2025"'])]),
    dict(s="org:microsoft-corp", p="domiciled_in", o="jur:US", vf="2026-06-30",
         attrs={"state": "Washington", "basis": "cover page of the annual report, read from a mirror of the filing on fortune.com"},
         support=[("microsoft_10k", ['"MICROSOFT CORPORATION"', '"WASHINGTON"', '"For the Fiscal Year Ended June 30, 2026"'])]),
    dict(s="org:cloudflare-inc", p="domiciled_in", o="jur:US", vf="2025-12-31",
         attrs={"state": "Delaware", "basis": "cover page of the annual report"},
         support=[("cloudflare_10k", ['"Cloudflare, Inc."', '"Delaware."', '"For the fiscal year ended December 31, 2025"'])]),
    # Hosting dependence ------------------------------------------------
    dict(s="org:posthog-inc", p="runs_on", o="org:amazon-web-services-inc", vf="2026-11-06",
         attrs={"jurs": "DE,US", "coverage": "stated", "locations": "USA (PostHog US Cloud) or Germany (PostHog EU Cloud)"},
         support=[("posthog_subprocessors", ['"Amazon Web Services, Inc."', '"Cloud storage of PostHog Cloud data."', '"USA (PostHog US Cloud) or Germany (PostHog EU Cloud)"'])]),
    dict(s="org:sentry", p="runs_on", o="org:amazon-web-services-inc", vf="2026-12-01",
         attrs={"jurs": "EU,US", "coverage": "stated", "date_basis": "first observed, the page shows no date"},
         support=[("sentry_subprocessors", ['"Amazon Web Services, Inc."', '"Cloud infrastructure services."', '"European Union" and "United States."'])]),
    dict(s="org:sentry", p="runs_on", o="org:cloudflare-inc", vf="2026-12-01",
         attrs={"jurs": "EU,US", "coverage": "stated", "date_basis": "first observed, the page shows no date"},
         support=[("sentry_subprocessors", ['"Cloudflare, Inc."', '"Cloud infrastructure services."'])]),
    dict(s="org:sentry", p="runs_on", o="org:google-llc", vf="2026-12-01",
         attrs={"jurs": "EU,US", "coverage": "stated", "named_as": "Google LLC (Google Cloud Platform)", "date_basis": "first observed, the page shows no date"},
         support=[("sentry_subprocessors", ['"Google LLC (Google Cloud Platform)"', '"Cloud infrastructure services."'])]),
    dict(s="org:openai-group-pbc", p="runs_on", o="org:microsoft-corp", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "location list may be partial", "jurs": "DE,US", "coverage": "partial", "named_as": "Microsoft Corporation", "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_subprocessors", ['"Microsoft Corporation"', '"Cloud infrastructure"', '"Germany"', '"United States"'])]),
    dict(s="org:openai-group-pbc", p="runs_on", o="org:coreweave-inc", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "location list may be partial", "jurs": "NO,GB", "coverage": "partial", "named_as": "CoreWeave, Inc.", "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_subprocessors", ['"CoreWeave, Inc."', '"Norway"', '"United Kingdom"'])]),
    dict(s="org:openai-group-pbc", p="runs_on", o="org:oracle-cloud-infrastructure", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "location list may be partial", "jurs": "BR,NL", "coverage": "partial", "named_as": "Oracle Cloud Infrastructure", "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_subprocessors", ['"Oracle Cloud Infrastructure"', '"Brazil"', '"Netherlands"'])]),
    dict(s="org:openai-group-pbc", p="runs_on", o="org:google-llc", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "location list may be partial", "jurs": "FI,SG", "coverage": "partial", "named_as": "Google Cloud Platform",
                "alias_basis": "Google LLC (Google Cloud Platform) on sentry.io/legal/subprocessors", "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_subprocessors", ['"Google Cloud Platform"', '"Finland"', '"Singapore"'])]),
    dict(s="org:openai-group-pbc", p="runs_on", o="org:amazon-web-services-inc", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "location list may be partial", "jurs": "US", "coverage": "partial", "named_as": "Amazon Web Services, Inc.", "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_subprocessors", ['"Amazon Web Services, Inc."', '"United States"'])]),
    dict(s="org:openai-group-pbc", p="runs_on", o="org:cerebras", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "location list may be partial", "jurs": "US,CA", "coverage": "partial", "named_as": "Cerebras", "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_subprocessors", ['"Cerebras"', '"United States"', '"Canada"'])]),
    # Processing: entities that handle data for OpenAI, from its sub-processor list ----------
    dict(s="org:snowflake-inc", p="subprocessor_of", o="org:openai-group-pbc", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "the summary of the table may be partial", "purpose": "Data warehousing", "jurs": "US", "named_as": "Snowflake, Inc.",
                "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_processors", ['"Snowflake, Inc."', '"Data warehousing"'])]),
    dict(s="org:taskus-llc", p="subprocessor_of", o="org:openai-group-pbc", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "the summary of the table may be partial", "purpose": "Customer support and content moderation", "jurs": "PH", "named_as": "TaskUs, LLC",
                "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_processors", ['"TaskUs, LLC"', '"Customer support"', '"Moderation of content"', '"Philippines"'])]),
    dict(s="org:salesforce", p="subprocessor_of", o="org:openai-group-pbc", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "the summary of the table may be partial", "purpose": "Customer support", "jurs": "AU,BR,CA,FR,DE,IN,ID,IE,IT,JP,SG,ZA,KR,SE,CH,NL,AE,GB,US", "named_as": "Salesforce",
                "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_processors", ['"Salesforce"', '"Customer support"', '"United Arab Emirates"'])]),
    dict(s="org:pylon-labs", p="subprocessor_of", o="org:openai-group-pbc", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "the summary of the table may be partial", "purpose": "Customer support", "jurs": "US", "named_as": "Pylon Labs",
                "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_processors", ['"Pylon Labs"', '"Customer support"'])]),
    dict(s="org:accenture-international-limited", p="subprocessor_of", o="org:openai-group-pbc", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "the summary of the table may be partial", "purpose": "Customer support and content moderation", "jurs": "US,CA,PH", "named_as": "Accenture International Limited",
                "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_processors", ['"Accenture International Limited"', '"Moderation of content"', '"Philippines"'])]),
    dict(s="org:fivetran-inc", p="subprocessor_of", o="org:openai-group-pbc", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "the summary of the table may be partial", "purpose": "ETL provider", "jurs": "US", "named_as": "Fivetran, Inc.",
                "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_processors", ['"Fivetran, Inc."', '"ETL provider"'])]),
    dict(s="org:cinder-technologies-inc", p="subprocessor_of", o="org:openai-group-pbc", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "the summary of the table may be partial", "purpose": "Content moderation platform", "jurs": "US", "named_as": "Cinder Technologies, Inc.",
                "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_processors", ['"Cinder Technologies, Inc."', '"Platform for content moderation"'])]),
    dict(s="org:workos-inc", p="subprocessor_of", o="org:openai-group-pbc", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "the summary of the table may be partial", "purpose": "Cross-domain identity management", "jurs": "US", "named_as": "WorkOS, Inc.",
                "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_processors", ['"WorkOS, Inc."', '"Cross-domain identity management"'])]),
    dict(s="org:merge-api-inc", p="subprocessor_of", o="org:openai-group-pbc", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "the summary of the table may be partial", "purpose": "Infrastructure management", "jurs": "AU,CA,FR,IN,IE,JP,SG,KR,SE,GB,US", "named_as": "Merge API, Inc.",
                "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_processors", ['"Merge API, Inc."', '"Infrastructure management"'])]),
    dict(s="org:cloudflare-ltd", p="subprocessor_of", o="org:openai-group-pbc", vf="2026-10-14",
         attrs={"specificity": 0.9, "spec_note": "the summary of the table may be partial", "purpose": "Content delivery network and web hosting", "jurs": "US", "named_as": "Cloudflare, Ltd.",
                "entity_note": "the list is headed OpenAI; the operating entity is not named"},
         support=[("openai_processors", ['"Cloudflare, Ltd."', '"Content delivery network provider"', '"Web Hosting"'])]),
]


def _runs_on(subject, host, extract, quotes, vf, jurs="", spec=1.0, note="", **extra):
    attrs = {"coverage": "stated"}
    if jurs:
        attrs["jurs"] = jurs
    if spec < 1.0:
        attrs["specificity"], attrs["spec_note"] = spec, note
    attrs.update(extra)
    return dict(s=subject, p="runs_on", o=host, vf=vf, attrs=attrs, support=[(extract, quotes)])


def _domicile(subject, extract, quotes, vf, state="Delaware", **extra):
    attrs = {"state": state, "basis": "cover page of the annual report"}
    attrs.update(extra)
    return dict(s=subject, p="domiciled_in", o="jur:US", vf=vf, attrs=attrs, support=[(extract, quotes)])


AWS, MSFT, GOOG, CF = "org:amazon-web-services-inc", "org:microsoft-corp", "org:google-llc", "org:cloudflare-inc"
CLAIMS += [
    # Domicile from annual report cover pages
    _domicile("org:snowflake-inc", "snowflake_10k", ['"SNOWFLAKE INC."', '"Delaware"', '"For the fiscal year ended January 31, 2025"'], "2025-01-31",
              basis="cover page of the annual report, read from a copy on the company's investor site"),
    _domicile("org:mongodb-inc", "mongodb_10k", ['"MONGODB, INC."', '"Delaware"', '"For the fiscal year ended January 31, 2026"'], "2026-01-31"),
    _domicile("org:datadog-inc", "datadog_10k", ['"Datadog, Inc."', '"Delaware"', '"For the fiscal year ended December 31, 2020"'], "2020-12-31"),
    _domicile("org:okta-inc", "okta_10k", ['"Okta, Inc."', '"Delaware"', '"For the fiscal year ended January 31, 2021"'], "2021-01-31"),
    dict(s="org:pinecone-systems-inc", p="domiciled_in", o="jur:US", vf="2026-12-01",
         attrs={"state": "Delaware", "basis": "stated in the data processing addendum", "date_basis": "first observed, the page shows no date"},
         support=[("pinecone_dpa", ['"Pinecone Systems, Inc., a Delaware (USA) corporation"'])]),
    # Stripe
    _runs_on("org:stripe", AWS, "stripe_subprocessors", ['"Amazon Web Services, Inc."', '"Cloud service provider"', '"United States"'], "2026-09-27", "US",
             0.9, "the operating entity is named only as Stripe, LLC in the page footer", entity_note="the list names Stripe, LLC only in its footer"),
    _runs_on("org:stripe", "org:amazon-internet-services-private-limited", "stripe_subprocessors", ['"Amazon Internet Services Private Limited"', '"India"'], "2026-09-27", "IN",
             0.9, "the operating entity is named only as Stripe, LLC in the page footer"),
    _runs_on("org:stripe", MSFT, "stripe_subprocessors", ['"Microsoft Corporation (Microsoft Azure)"', '"Cloud Service Provider"'], "2026-09-27", "US",
             0.9, "the operating entity is named only as Stripe, LLC in the page footer"),
    _runs_on("org:stripe", "org:snowflake-inc", "stripe_subprocessors", ['"Snowflake, Inc."', '"Cloud Service Provider"'], "2026-09-27", "US",
             0.9, "the operating entity is named only as Stripe, LLC in the page footer"),
    _runs_on("org:stripe", "org:databricks-inc", "stripe_subprocessors", ['"Databricks, Inc."', '"Cloud service provider for Stripe Data Pipeline"'], "2026-09-27", "US",
             0.9, "the operating entity is named only as Stripe, LLC in the page footer", scope="Stripe Data Pipeline only"),
    _runs_on("org:stripe", GOOG, "stripe_subprocessors", ['"Google LLC"', '"Cloud service provider for Stripe Data Pipeline"'], "2026-09-27", "US",
             0.9, "the operating entity is named only as Stripe, LLC in the page footer", scope="Stripe Data Pipeline only"),
    # Datadog
    _runs_on("org:datadog-inc", AWS, "datadog_subprocessors", ['"Amazon Web Services, Inc."', '"Infrastructure services"', 'Australia', 'United Kingdom'], "2026-11-20", "US,AU,IT,JP,GB",
             0.9, "the list names no single contracting entity"),
    _runs_on("org:datadog-inc", GOOG, "datadog_subprocessors", ['"Google LLC"', '"Infrastructure services"', 'Germany'], "2026-11-20", "US,DE",
             0.9, "the list names no single contracting entity"),
    _runs_on("org:datadog-inc", MSFT, "datadog_subprocessors", ['"Microsoft Corporation (Azure)"', '"Infrastructure services"'], "2026-11-20", "US",
             0.9, "the list names no single contracting entity"),
    # Okta and Auth0
    _runs_on("org:okta-inc", AWS, "okta_subprocessors", ['Amazon Web Services, Inc.', 'hosting and cloud infrastructure', '"Standard Service – USA"'], "2026-05-01", "US,CA,IN,DE,IE,AU,JP",
             0.9, "the page is dated May 2026 with no day", date_basis="page says Effective Date May 2026"),
    _runs_on("org:okta-inc", GOOG, "okta_subprocessors", ['Google, Inc.', 'Okta Identity Governance and Privileged Access'], "2026-05-01", "US,CA,IN,DE,BE,AU,JP",
             0.85, "named Google, Inc. on the page, and for two products only", scope="Okta Identity Governance and Privileged Access"),
    _runs_on("org:okta-inc", "org:mongodb-inc", "okta_subprocessors", ['MongoDB, Inc.', 'Privileged Access'], "2026-05-01", "US,DE,BE,NL",
             0.9, "the page is dated May 2026 with no day", scope="Privileged Access"),
    _runs_on("org:auth0-llc", AWS, "okta_subprocessors", ['"Public Cloud: USA, Canada, United Kingdom, European Union, Japan, Australia."', 'Auth0, LLC'], "2026-05-01", "US,CA,GB,EU,JP,AU",
             0.85, "Auth0 is named as an affiliate on a list headed Okta"),
    _runs_on("org:auth0-llc", MSFT, "okta_subprocessors", ['"a regional failover component is hosted on Microsoft Azure"'], "2026-05-01", "CA,JP,AU",
             0.85, "named Microsoft, Inc. on the page, and for failover only", scope="regional failover"),
    _runs_on("org:auth0-llc", CF, "okta_subprocessors", ['Cloudflare, Inc.', '"Global."', 'not core hosting'], "2026-05-01", "",
             0.85, "listed for content delivery and DDoS protection, not core hosting", scope="content delivery and DDoS protection"),
    # Supabase
    *[_runs_on("org:supabase-inc", host, "supabase_subprocessors", [q], "2026-06-01", "", 0.9,
               "a newer list dated 2026-10-12 exists on the company's site and was not read; this list shows no locations")
      for host, q in [(AWS, '"Amazon Web Services, Inc Provision of hosting services"'), (CF, '"Cloudflare, Inc Provision of hosting services"'),
                      (GOOG, '"Google, LLC Provision of hosting services"'), ("org:fly-io-inc", '"Fly.io, Inc Provision of hosting services"'),
                      ("org:vercel-inc", '"Vercel, Inc Provision of hosting services"'), ("org:upstash-inc", '"Upstash, Inc Provision of serverless data hosting services"')]],
    # Resend
    *[_runs_on("org:resend", host, "resend_subprocessors", [q], "2026-11-05", "US", 0.9, "the page does not name the Resend legal entity")
      for host, q in [(AWS, '"Amazon Web Services, Inc. (USA): Third party hosting and sending provider"'), ("org:vercel-inc", '"Vercel Inc. (USA): Server hosting"'),
                      ("org:planetscale-inc", '"PlanetScale, Inc. (USA): Database hosting"'), ("org:datadog-inc", '"Datadog, Inc. (USA): Infrastructure monitoring"'),
                      (CF, '"Cloudflare, Inc. (USA): Web application firewall"')]],
    # New Relic
    *[_runs_on("org:new-relic-inc", host, "newrelic_subprocessors", qs, "2026-12-01", "", 0.9,
               "named by short name or product; the entity appears only in the copyright line; the page shows no date", date_basis="first observed, the page shows no date", named_as=named)
      for host, qs, named in [(AWS, ['Amazon Web Services (AWS)', '"Multiple worldwide."'], "Amazon Web Services (AWS)"),
                              (MSFT, ['Microsoft Azure', '"Multiple Worldwide."'], "Microsoft Azure"),
                              (GOOG, ['Purpose is "Infrastructure; Cloud service provider; including AI services for intelligence features."'], "Google"),
                              (CF, ['CloudFlare (traffic routing and security)'], "CloudFlare"),
                              ("org:fastly-inc", ['Fastly (traffic routing)'], "Fastly")]],
    # Pinecone
    *[_runs_on("org:pinecone-systems-inc", host, "pinecone_blocksandfiles",
               ['"released its proprietary cloud lock by adding support for the AWS, Azure and Google clouds"'], "2026-09-24", "", 0.85,
               "independent reporting of support for the clouds, not a statement of where the service runs")
      for host in (AWS, MSFT, GOOG)],
    # Anthropic
    *[dict(_runs_on("org:anthropic", host, "anthropic_subprocessors", [q, "Products: All Products"], "2026-12-01", "", 0.95,
               "the company's own sub-processor list names the provider as cloud infrastructure for all products, worldwide, with no regions; the page shows no date",
               named_as=named, date_basis="first observed, the page shows no date"),
              recorded="2026-12-01T10:35:00Z")
      for host, q, named in [(AWS, 'Amazon Web Services • Cloud Infrastructure', "Amazon Web Services"),
                             (GOOG, 'Google Cloud Platform • Cloud infrastructure', "Google Cloud Platform"),
                             (MSFT, 'Microsoft Azure • Cloud Infrastructure', "Microsoft Azure")]],
]


CLAIMS += [
    _domicile("org:meta-platforms-inc", "meta_10k", ['"Meta Platforms, Inc."', '"Delaware"', '"For the fiscal year ended December 31, 2025"'], "2025-12-31"),
    _domicile("org:paypal-holdings-inc", "paypal_10k", ['"PayPal Holdings, Inc."', '"Delaware"', '"For the fiscal year ended December 31, 2025."'], "2025-12-31"),
    _domicile("org:oracle-corp", "oracle_10k", ['"Oracle Corporation"', '"Delaware"', '"For the fiscal year ended May 31, 2026"'], "2026-05-31",
              basis="cover page of the annual report, read from a mirror of the filing on fortune.com"),
    _domicile("org:salesforce-inc", "salesforce_10k", ['"Salesforce, Inc."', '"Delaware"', '"For the fiscal year ended January 31, 2026"'], "2026-01-31",
              basis="cover page of the annual report, read from a mirror of the filing on fortune.com"),
    _domicile("org:block-inc", "block_10k", ['"BLOCK, INC."', '"Delaware"', '"For the fiscal year ended December 31, 2025"'], "2025-12-31",
              basis="cover page of the annual report, read from the company's copy of the filing"),
    dict(s="org:oracle-corp", p="owns", o="org:oracle-cloud-infrastructure", vf="2026-05-31",
         attrs={"basis": "the annual report lists Oracle Cloud Infrastructure among Oracle's own cloud offerings; it is a service, not a separate legal entity",
                "specificity": 0.85, "spec_note": "a product line, not a registered subsidiary"},
         support=[("oracle_10k", ['"Oracle cloud offerings include Oracle Cloud Applications (OCA) and Oracle Cloud Infrastructure (OCI,"'])]),
    dict(s="org:salesforce-inc", p="owns", o="org:slack-technologies-inc", vf="2021-07-21",
         attrs={"basis": "completion of the acquisition announced by the acquirer"},
         support=[("salesforce_slack", ['"today announced it has completed its acquisition of Slack Technologies, Inc."', '"SAN FRANCISCO, July 21, 2021"'])]),
]


PARTIAL = "page shows a partial list or a summary of the table"
CLAIMS += [
    # Weaviate
    _runs_on("org:weaviate-bv", AWS, "weaviate_subprocessors", ['Primary Hosting (customer-selected) | Amazon Web Services', 'Cloud infrastructure and hosting'], "2026-09-01", "", 0.9,
             "the fetch summary may be partial; hosting region is chosen by the customer", named_as="Amazon Web Services", locations="customer-selected region", selectable="customer"),
    _runs_on("org:weaviate-bv", MSFT, "weaviate_subprocessors", ['Primary Hosting (customer-selected) | Microsoft Azure', 'Cloud infrastructure and hosting'], "2026-09-01", "", 0.9,
             "the fetch summary may be partial; hosting region is chosen by the customer", named_as="Microsoft Azure", locations="customer-selected region", selectable="customer"),
    _runs_on("org:weaviate-bv", GOOG, "weaviate_subprocessors", ['Primary Hosting (customer-selected) | Google Cloud Platform', 'Cloud infrastructure and hosting'], "2026-09-01", "", 0.9,
             "the fetch summary may be partial; hosting region is chosen by the customer", named_as="Google Cloud Platform",
             alias_basis="Google LLC (Google Cloud Platform) on sentry.io/legal/subprocessors", locations="customer-selected region", selectable="customer"),
    dict(s="org:mongodb-inc", p="subprocessor_of", o="org:weaviate-bv", vf="2026-09-01",
         attrs={"specificity": 0.9, "spec_note": "the fetch summary may be partial", "purpose": "Storage of billing and provisioning data", "named_as": "MongoDB"},
         support=[("weaviate_subprocessors", ['MongoDB | Storage of billing and provisioning data'])]),
    dict(s="org:stripe", p="subprocessor_of", o="org:weaviate-bv", vf="2026-09-01",
         attrs={"specificity": 0.9, "spec_note": "the fetch summary may be partial", "purpose": "Payment processing", "named_as": "Stripe"},
         support=[("weaviate_subprocessors", ['Stripe | Payment processing'])]),
    dict(s="org:twilio-inc", p="subprocessor_of", o="org:weaviate-bv", vf="2026-09-01",
         attrs={"specificity": 0.9, "spec_note": "the fetch summary may be partial", "purpose": "Email, alerts, and marketing communications", "named_as": "Twilio"},
         support=[("weaviate_subprocessors", ['Twilio | Email, alerts, and marketing communications'])]),
    # Zilliz
    _runs_on("org:zilliz", AWS, "zilliz_subprocessors", ['Amazon Web Services (AWS)', 'Cloud infrastructure, storage, and hosting', 'US, CA, EU, AP (SG, JP)'], "2026-12-01", "US,CA,SG,JP", 0.9,
             "regions are given as groups such as EU and AP, and the fetch summary may be partial", named_as="Amazon Web Services (AWS)", coverage="partial"),
    _runs_on("org:zilliz", GOOG, "zilliz_subprocessors", ['Google Cloud Service', 'Cloud infrastructure, storage, and hosting', 'US, EU, AP (SG)'], "2026-12-01", "US,SG", 0.9,
             "regions are given as groups such as EU and AP, and the fetch summary may be partial", named_as="Google Cloud Service", coverage="partial",
             alias_basis="Google LLC (Google Cloud Platform) on sentry.io/legal/subprocessors"),
    _runs_on("org:zilliz", MSFT, "zilliz_subprocessors", ['Microsoft Azure', 'Cloud infrastructure, storage, and hosting', 'US, EU, AP (IN)'], "2026-12-01", "US,IN", 0.9,
             "regions are given as groups such as EU and AP, and the fetch summary may be partial", named_as="Microsoft Azure", coverage="partial"),
    dict(s="org:auth0-llc", p="subprocessor_of", o="org:zilliz", vf="2026-12-01",
         attrs={"specificity": 0.9, "spec_note": "the fetch summary may be partial", "purpose": "Login authentication", "jurs": "US", "named_as": "Auth0"},
         support=[("zilliz_subprocessors", ['Auth0 | Email address, password | Login authentication | US'])]),
    dict(s="org:snowflake-inc", p="subprocessor_of", o="org:zilliz", vf="2026-12-01",
         attrs={"specificity": 0.85, "spec_note": "listed as Snowflake & Tableau, so the entity is a pair of products", "purpose": "User behavior analysis and revenue monitoring", "jurs": "US", "named_as": "Snowflake & Tableau"},
         support=[("zilliz_subprocessors", ['Snowflake & Tableau', 'User behavior analysis and revenue monitoring'])]),
    dict(s="org:stripe", p="subprocessor_of", o="org:zilliz", vf="2026-12-01",
         attrs={"specificity": 0.9, "spec_note": "the fetch summary may be partial", "purpose": "Billing and payment processing", "jurs": "US", "named_as": "Stripe"},
         support=[("zilliz_subprocessors", ['Stripe | Email, billing address, invoices, tax ID | Billing and payment processing | US'])]),
    # Chroma
    _runs_on("org:chroma", AWS, "chroma_subprocessors", ['Amazon Web Services (AWS) | Cloud Infrastructure | USA'], "2026-03-20", "US", 0.95,
             "the fetch summary may be partial", named_as="Amazon Web Services (AWS)"),
    _runs_on("org:chroma", GOOG, "chroma_subprocessors", ['Google Cloud Platform (GCP) | Cloud Infrastructure | EU'], "2026-03-20", "", 0.95,
             "the fetch summary may be partial; the location is given as EU", named_as="Google Cloud Platform (GCP)", coverage="partial",
             alias_basis="Google LLC (Google Cloud Platform) on sentry.io/legal/subprocessors"),
    _runs_on("org:chroma", "org:vercel-inc", "chroma_subprocessors", ['Vercel | Web Hosting'], "2026-03-20", "", 0.95,
             "the fetch summary may be partial; location is the data center closest to the end user", named_as="Vercel", coverage="partial"),
    dict(s="org:stripe", p="subprocessor_of", o="org:chroma", vf="2026-03-20",
         attrs={"specificity": 0.95, "spec_note": "the fetch summary may be partial", "purpose": "Payment Processing", "jurs": "US", "named_as": "Stripe"},
         support=[("chroma_subprocessors", ['Stripe | Payment Processing | USA'])]),
    dict(s="org:posthog-inc", p="subprocessor_of", o="org:chroma", vf="2026-03-20",
         attrs={"specificity": 0.95, "spec_note": "the fetch summary may be partial", "purpose": "Product Analytics", "jurs": "US,DE", "named_as": "PostHog"},
         support=[("chroma_subprocessors", ['PostHog | Product Analytics | USA & EU'])]),
    # Cohere
    _runs_on("org:cohere-inc", GOOG, "cohere_trustcenter", ['Google Cloud', 'Infrastructure Service Provider'], "2026-12-01", "US", 0.85,
             PARTIAL, named_as="Google Cloud", alias_basis="Google LLC (Google Cloud Platform) on sentry.io/legal/subprocessors"),
    _runs_on("org:cohere-inc", "org:vercel-inc", "cohere_trustcenter", ['Vercel', 'Web Application Hosting'], "2026-12-01", "US", 0.85, PARTIAL, named_as="Vercel"),
    dict(s="org:new-relic-inc", p="subprocessor_of", o="org:cohere-inc", vf="2026-12-01",
         attrs={"specificity": 0.85, "spec_note": PARTIAL, "purpose": "Platform Monitoring", "jurs": "US", "named_as": "New Relic"},
         support=[("cohere_trustcenter", ['New Relic', 'Platform Monitoring'])]),
    dict(s="org:sentry", p="subprocessor_of", o="org:cohere-inc", vf="2026-12-01",
         attrs={"specificity": 0.85, "spec_note": PARTIAL, "purpose": "Software Delivery Platform", "jurs": "US", "named_as": "Sentry IO"},
         support=[("cohere_trustcenter", ['Sentry IO', 'Software Delivery Platform'])]),
    dict(s="org:segment-io-inc", p="subprocessor_of", o="org:cohere-inc", vf="2026-12-01",
         attrs={"specificity": 0.85, "spec_note": PARTIAL, "purpose": "Event and Error Handling", "jurs": "US", "named_as": "Segment"},
         support=[("cohere_trustcenter", ['Segment', 'Event and Error Handling'])]),
]


OPT = "optional AI feature"
CLAIMS += [
    # Databricks
    _runs_on("org:databricks-inc", AWS, "databricks_subprocessors", ['Amazon Web Services, Inc. | Cloud hosting | United States | Customer selected (Geo-based)'], "2026-06-09", "", 0.95,
             "hosting location is selected by the customer", named_as="Amazon Web Services, Inc.", locations="customer-selected region", selectable="customer"),
    _runs_on("org:databricks-inc", GOOG, "databricks_subprocessors", ['Google LLC | Cloud hosting | United States | Customer selected (Geo-based)'], "2026-06-09", "", 0.95,
             "hosting location is selected by the customer", named_as="Google LLC", locations="customer-selected region", selectable="customer"),
    _runs_on("org:databricks-inc", MSFT, "databricks_subprocessors", ['Microsoft Corporation | Cloud hosting | United States | Customer selected (Geo-based)'], "2026-06-09", "", 0.95,
             "hosting location is selected by the customer", named_as="Microsoft Corporation", locations="customer-selected region", selectable="customer"),
    _runs_on("org:databricks-inc", "org:oracle-corp", "databricks_subprocessors", ['Oracle Corporation | Cloud hosting | United States | Customer selected (Geo-based)'], "2026-06-09", "", 0.95,
             "hosting location is selected by the customer", named_as="Oracle Corporation", locations="customer-selected region", selectable="customer"),
    dict(s="org:anthropic", p="subprocessor_of", o="org:databricks-inc", vf="2026-06-09",
         attrs={"purpose": "AI-backed services", "jurs": "US", "named_as": "Anthropic, PBC"},
         support=[("databricks_subprocessors", ['Anthropic, PBC | AI-backed services | United States | Customer selected'])]),
    dict(s="org:openai-group-pbc", p="subprocessor_of", o="org:databricks-inc", vf="2026-06-09",
         attrs={"purpose": "AI-backed services", "jurs": "US", "named_as": "OpenAI, L.L.C.", "entity_note": "named as OpenAI, L.L.C.; the Atlas treats it as the OpenAI group on the strength of the name"},
         support=[("databricks_subprocessors", ['OpenAI, L.L.C. | AI-backed services | United States | Customer selected'])]),
    dict(s="org:twilio-inc", p="subprocessor_of", o="org:databricks-inc", vf="2026-06-09",
         attrs={"purpose": "Customer messaging, including in-product and email", "jurs": "US", "named_as": "Twilio Inc."},
         support=[("databricks_subprocessors", ['Twilio Inc. | Customer messaging, including in-product and email | United States'])]),
    # xAI
    _runs_on("org:x-ai", AWS, "xai_subprocessors", ['AWS | Cloud infrastructure | US'], "2026-12-01", "US", 0.9,
             "the page names no publishing entity and carries no date", named_as="AWS"),
    dict(s="org:cloudflare-inc", p="subprocessor_of", o="org:x-ai", vf="2026-12-01",
         attrs={"specificity": 0.9, "spec_note": "the page names no publishing entity and carries no date", "purpose": "Content delivery", "jurs": "US", "named_as": "Cloudflare"},
         support=[("xai_subprocessors", ['Cloudflare | Content delivery | US'])]),
    # Grafana Labs
    _runs_on("org:grafana-labs", "org:alphabet-inc", "grafana_subprocessors", ['Alphabet Inc., Google (GCP) | USA (Default)* | Infrastructure and cloud hosting'], "2026-12-01", "US", 0.85,
             "default region is the United States and the customer may choose others; the fetch summary counts nine entries and shows eight", named_as="Alphabet Inc., Google (GCP)", coverage="partial", selectable="customer"),
    _runs_on("org:grafana-labs", "org:amazon.com-inc", "grafana_subprocessors", ['Amazon.com Inc. (AWS) | USA (Default)* | Infrastructure and cloud hosting'], "2026-12-01", "US", 0.85,
             "default region is the United States and the customer may choose others; the fetch summary counts nine entries and shows eight", named_as="Amazon.com Inc. (AWS)", coverage="partial", selectable="customer"),
    _runs_on("org:grafana-labs", MSFT, "grafana_subprocessors", ['Microsoft Corporation (Azure) | USA (Default)* | Infrastructure and cloud hosting'], "2026-12-01", "US", 0.85,
             "default region is the United States and the customer may choose others; the fetch summary counts nine entries and shows eight", named_as="Microsoft Corporation (Azure)", coverage="partial", selectable="customer"),
    dict(s="org:anthropic", p="subprocessor_of", o="org:grafana-labs", vf="2026-12-01",
         attrs={"specificity": 0.85, "spec_note": "optional feature only", "purpose": OPT, "jurs": "US", "named_as": "Anthropic", "optional": "true"},
         support=[("grafana_subprocessors", ['Anthropic | USA (Default) | Optional AI feature'])]),
    dict(s="org:openai-group-pbc", p="subprocessor_of", o="org:grafana-labs", vf="2026-12-01",
         attrs={"specificity": 0.85, "spec_note": "optional feature only", "purpose": OPT, "jurs": "US", "named_as": "OpenAI", "optional": "true"},
         support=[("grafana_subprocessors", ['OpenAI | USA (Default) | Optional AI feature'])]),
    dict(s="org:twilio-inc", p="subprocessor_of", o="org:grafana-labs", vf="2026-12-01",
         attrs={"specificity": 0.85, "spec_note": "listed as Twilio Inc. (Sendgrid)", "purpose": "Email and SaaS alerting", "jurs": "US", "named_as": "Twilio Inc. (Sendgrid)"},
         support=[("grafana_subprocessors", ['Twilio Inc. (Sendgrid) | USA (Default) | Email and SaaS alerting'])]),
    # Upstash
    _runs_on("org:upstash-inc", AWS, "upstash_subprocessors", ['Amazon Web Services | Seattle, WA, US | Cloud provider'], "2026-12-01", "", 0.85,
             "the page names no Upstash entity, gives no date and lists the provider as a cloud provider without saying which data is hosted", named_as="Amazon Web Services", coverage="partial"),
    _runs_on("org:upstash-inc", GOOG, "upstash_subprocessors", ['Google | Mountain View, CA, US | G-Suite (email, calendar, office documents); web site analytics; cloud provider'], "2026-12-01", "", 0.75,
             "listed only as Google, among several purposes; no date and no Upstash entity named", named_as="Google", coverage="partial"),
    _runs_on("org:upstash-inc", CF, "upstash_subprocessors", ['Cloudflare, Inc. | San Francisco, CA, US | Generative AI services; cloud provider'], "2026-12-01", "", 0.85,
             "the page names no Upstash entity, gives no date", named_as="Cloudflare, Inc.", coverage="partial"),
    _runs_on("org:upstash-inc", "org:vercel-inc", "upstash_subprocessors", ['Vercel, Inc | Covina, CA, US | Website hosting'], "2026-12-01", "", 0.85,
             "listed for website hosting; the page names no Upstash entity and no date", named_as="Vercel, Inc", coverage="partial"),
    dict(s="org:auth0-llc", p="subprocessor_of", o="org:upstash-inc", vf="2026-12-01",
         attrs={"specificity": 0.85, "spec_note": "the page names no Upstash entity and no date", "purpose": "Authentication/identity provider", "named_as": "Auth0"},
         support=[("upstash_subprocessors", ['Auth0 | Bellevue, WA, US | Authentication/identity provider'])]),
    dict(s="org:stripe", p="subprocessor_of", o="org:upstash-inc", vf="2026-12-01",
         attrs={"specificity": 0.85, "spec_note": "the page names no Upstash entity and no date", "purpose": "Credit card payment", "named_as": "Stripe"},
         support=[("upstash_subprocessors", ['Stripe | San Francisco (address garbled) | Credit card payment'])]),
    dict(s="org:posthog-inc", p="subprocessor_of", o="org:upstash-inc", vf="2026-12-01",
         attrs={"specificity": 0.85, "spec_note": "the page names no Upstash entity and no date", "purpose": "Customer analytics", "named_as": "Posthog, Inc."},
         support=[("upstash_subprocessors", ['Posthog, Inc. | San Francisco, CA, US | Customer analytics'])]),
    dict(s="org:clerk", p="subprocessor_of", o="org:upstash-inc", vf="2026-12-01",
         attrs={"specificity": 0.85, "spec_note": "the page names no Upstash entity and no date", "purpose": "Authentication/identity provider", "named_as": "Clerk, Inc."},
         support=[("upstash_subprocessors", ['Clerk, Inc. | San Francisco, CA, US | Authentication/identity provider'])]),
    dict(s="org:anthropic", p="subprocessor_of", o="org:upstash-inc", vf="2026-12-01",
         attrs={"specificity": 0.85, "spec_note": "the page names no Upstash entity and no date", "purpose": "Generative AI services", "named_as": "Anthropic"},
         support=[("upstash_subprocessors", ['Anthropic | San Francisco, CA, US | Generative AI services'])]),
    dict(s="org:openai-group-pbc", p="subprocessor_of", o="org:upstash-inc", vf="2026-12-01",
         attrs={"specificity": 0.85, "spec_note": "the page names no Upstash entity and no date", "purpose": "Generative AI services", "named_as": "OpenAI"},
         support=[("upstash_subprocessors", ['OpenAI | San Francisco, CA, US (address truncated) | Generative AI services'])]),
]


CLAIMS += [
    _domicile("org:coreweave-inc", "coreweave_10k", ['"CoreWeave, Inc."', '"Delaware"', '"For the fiscal year ended December 31, 2025"'], "2025-12-31"),
    dict(s="org:alibaba-group", p="domiciled_in", o="jur:KY", vf="2026-03-31",
         attrs={"state": "Cayman Islands", "basis": "the annual report states that the company is incorporated in the Cayman Islands and calls it a Cayman Islands holding company; the fetch summary did not show a cover page jurisdiction line",
                "specificity": 0.9, "spec_note": "read from the introduction and Item 3, not the cover page"},
         support=[("alibaba_20f", ['a company incorporated in the Cayman Islands with limited liability on June 28, 1999', 'Alibaba Group Holding Limited is a Cayman Islands holding company'])]),
]


CLAIMS += [
    # DeepSeek: where the company says it stores data
    dict(s="org:deepseek", p="operates", o="region:cn", vf="2026-02-10",
         attrs={"named_as": "Hangzhou DeepSeek Artificial Intelligence Co., Ltd.", "basis": "the privacy policy says the service collects, processes and stores personal data in the People's Republic of China"},
         support=[("deepseek_privacy", ["The Services are provided and controlled by Hangzhou DeepSeek Artificial Intelligence Co., Ltd.", "we directly collect, process and store your Personal Data in People's Republic of China."])]),
    dict(s="region:cn", p="sits_in", o="jur:CN", vf="2026-02-10", attrs={"basis": "the region is named in the same policy sentence"},
         support=[("deepseek_privacy", ["People's Republic of China"])]),
    # Mistral
    dict(s="org:mistral-ai", p="domiciled_in", o="jur:FR", vf="2026-07-27",
         attrs={"state": "France (Paris)", "basis": "the data processing addendum names Mistral AI as a French limited joint-stock corporation incorporated in Paris, registration 952 418 325"},
         support=[("mistral_dpa", ["Mistral AI, a French limited joint-stock corporation, incorporated in Paris, under number 952 418 325"])]),
    # Hugging Face
    dict(s="org:hugging-face-sas", p="domiciled_in", o="jur:FR", vf="2023-03-28",
         attrs={"state": "France (Paris)", "basis": "the privacy policy names Hugging Face, SAS as registered in the Paris Trade and Companies Register",
                "specificity": 0.85, "spec_note": "an EU establishment; the policy does not state where Hugging Face, Inc. is incorporated"},
         support=[("huggingface_privacy", ["registered in the Paris Trade and Companies Register"])]),
    _runs_on("org:hugging-face-inc", AWS, "huggingface_privacy", ["Amazon Web Services, Inc. | Hosting/Infrastructure | United States"], "2023-03-28", "US", 0.85,
             "from a privacy policy effective March 2023", named_as="Amazon Web Services, Inc."),
    _runs_on("org:hugging-face-inc", GOOG, "huggingface_privacy", ["Google Cloud Platform | Hosting/Infrastructure | United States/EMEA"], "2023-03-28", "US", 0.85,
             "from a privacy policy effective March 2023; EMEA is not a country", named_as="Google Cloud Platform", coverage="partial",
             alias_basis="Google LLC (Google Cloud Platform) on sentry.io/legal/subprocessors"),
    _runs_on("org:hugging-face-inc", "org:ovhcloud", "huggingface_privacy", ["OVHCloud | Hosting/Infrastructure | France"], "2023-03-28", "FR", 0.85,
             "from a privacy policy effective March 2023", named_as="OVHCloud"),
    # Vercel
    dict(s="org:vercel-inc", p="domiciled_in", o="jur:US", vf="2026-03-17",
         attrs={"state": "Delaware", "basis": "the data processing addendum names Vercel Inc. as a Delaware corporation"},
         support=[("vercel_dpa", ["Vercel Inc., a Delaware corporation."])]),
    _runs_on("org:vercel-inc", AWS, "vercel_dpa", ["Amazon Web Services (AWS):** Operates the Services and hosts Customer Data and backups"], "2026-03-17", "", 0.85,
             "named as infrastructure in the DPA, which says it is not a formal sub-processor list; no locations", named_as="Amazon Web Services (AWS)", coverage="partial"),
    _runs_on("org:vercel-inc", MSFT, "vercel_dpa", ["Microsoft Azure:** Hosts the Services and backups"], "2026-03-17", "", 0.85,
             "named as infrastructure in the DPA, which says it is not a formal sub-processor list; no locations", named_as="Microsoft Azure", coverage="partial"),
    _runs_on("org:vercel-inc", GOOG, "vercel_dpa", ["Google Cloud Platform (GCP):** Hosts the Services and backups"], "2026-03-17", "", 0.85,
             "named as infrastructure in the DPA, which says it is not a formal sub-processor list; no locations", named_as="Google Cloud Platform (GCP)", coverage="partial",
             alias_basis="Google LLC (Google Cloud Platform) on sentry.io/legal/subprocessors"),
    # Qdrant
    dict(s="org:qdrant-solutions", p="domiciled_in", o="jur:DE", vf="2026-12-01",
         attrs={"state": "Germany (Berlin)", "basis": "the data processing agreement names Qdrant Solutions GmbH with a Berlin address; the commercial register entry was not read",
                "specificity": 0.8, "spec_note": "company form and address, not a register entry; the page carries no date"},
         support=[("qdrant_dpa", ["Qdrant Solutions GmbH, Chausseestraße 86, 10115 Berlin, Germany"])]),
    # Plaid
    _runs_on("org:plaid-inc", AWS, "plaid_eusa", ["store data in AWS regions located in the United States"], "2025-12-08", "US", 0.9,
             "stated in a privacy policy, not a sub-processor list", named_as="Amazon Web Services"),
    # Adyen
    dict(s="org:adyen-nv", p="domiciled_in", o="jur:NL", vf="2026-02-12",
         attrs={"state": "Netherlands (Amsterdam)", "basis": "the Dutch regulator's register shows Adyen N.V. with place of residence Amsterdam",
                "specificity": 0.85, "spec_note": "the register field is place of residence; incorporation is not stated on it"},
         support=[("afm_adyen", ["Issuing institution Adyen N.V.", "Place of residence Amsterdam"])]),
    dict(s="org:t-rowe-price-group-inc", p="owns", o="org:adyen-nv", vf="2026-02-12",
         attrs={"share": 0.0481, "voting": 0.0463, "basis": "substantial holding notification to the Dutch regulator; date is the transaction date"},
         support=[("afm_adyen", ["Person obliged to notify T. Rowe Price Group, Inc.", "Total holding4,81 %", "Date of transaction 12 feb 2026"])]),
]


def _norm(t: str) -> str:
    for a, b in (("“", '"'), ("”", '"'), ("’", "'"), ("‘", "'")):
        t = t.replace(a, b)
    return " ".join(t.split())


def load_sources() -> dict:
    prov = json.load(open(os.path.join(SRC, "PROVENANCE.json"), encoding="utf-8"))
    out = {}
    for fname, meta in prov.items():
        raw = open(os.path.join(SRC, fname), "rb").read()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != meta["sha256"]:
            raise SystemExit(f"{fname}: saved extract no longer matches its recorded hash")
        out[fname[:-4]] = (meta, _norm(raw.decode("utf-8")))
    return out


def host(url: str) -> str:
    h = urlparse(url).hostname or ""
    return h[4:] if h.startswith("www.") else h


def build() -> Atlas:
    sources = load_sources()
    atlas = Atlas()
    for c in CLAIMS:
        srcs = []
        for name, quotes in c["support"]:
            meta, text = sources[name]
            for q in quotes:
                if _norm(q) not in text:
                    raise SystemExit(f"{c['s']} {c['p']} {c['o']}: quoted words not found in {name}: {q}")
            srcs.append(Source(meta["url"], meta["retrieved_at"], meta["sha256"], meta["hash_of"],
                               meta.get("tier", ""), meta.get("origin", ""), meta.get("published", "")))
        draft = Claim(subject=c["s"], predicate=c["p"], object=c["o"], valid_from=c["vf"], recorded_at=c.get("recorded", RECORDED_AT),
                      sources=tuple(srcs), status="reported", attrs=tuple(c["attrs"].items()))
        status = assess(draft, TODAY).status
        atlas.add(Claim(subject=c["s"], predicate=c["p"], object=c["o"], valid_from=c["vf"],
                        recorded_at=c.get("recorded", RECORDED_AT), sources=tuple(srcs), status=status,
                        attrs=tuple(c["attrs"].items())))
    return atlas


if __name__ == "__main__":
    atlas = build()
    atlas.save(OUT)
    counts: dict = {}
    for c in atlas.all_claims():
        counts[c.status] = counts.get(c.status, 0) + 1
    print(f"{len(atlas)} claims written to {os.path.relpath(OUT, ROOT)}", counts)
