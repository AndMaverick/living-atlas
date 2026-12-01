"""Read a repository and list what it says about where things run, with file and line.

Read only. Nothing is executed and nothing leaves the machine. Every item is a
fact about the text of the repository, never a guess about where a vendor hosts.
"""
from __future__ import annotations

import os
import re
import stat
import time
from dataclasses import dataclass
from typing import Optional

from .catalog import AWS_CODE, azure_codes, lookup

SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", "target", "vendor",
    ".next", ".tox", "site-packages", "coverage", ".mypy_cache", ".pytest_cache", "tests", "test", "__tests__",
}
SKIP_FILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "Cargo.lock", "go.sum", "Pipfile.lock", "uv.lock"}
CODE_EXT = {
    ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".go", ".java", ".rb", ".rs", ".kt", ".cs", ".php",
    ".tf", ".tfvars", ".hcl", ".yaml", ".yml", ".json", ".toml", ".ini", ".cfg", ".sh", ".env", ".conf",
}
CODE_NAMES = {"Dockerfile", ".env.example", ".env.sample", ".env.local"}
MAX_BYTES = 1_000_000

# Names and categories only. Nothing here says where a vendor hosts anything.
MODEL_HOSTS = {
    "api.openai.com": "OpenAI", "api.anthropic.com": "Anthropic", "generativelanguage.googleapis.com": "Google AI",
    "api.cohere.com": "Cohere", "api.cohere.ai": "Cohere", "api.mistral.ai": "Mistral", "api.groq.com": "Groq",
    "openrouter.ai": "OpenRouter", "api.together.xyz": "Together", "api.deepseek.com": "DeepSeek",
    "api.x.ai": "xAI", "api.perplexity.ai": "Perplexity", "api.fireworks.ai": "Fireworks",
    "api.replicate.com": "Replicate", "api-inference.huggingface.co": "Hugging Face",
    "api.moonshot.ai": "Moonshot", "api.moonshot.cn": "Moonshot", "open.bigmodel.cn": "Zhipu",
    "dashscope.aliyuncs.com": "Alibaba Qwen",
}
TELEMETRY_SUFFIX = {
    "sentry.io": "Sentry", "datadoghq.com": "Datadog", "posthog.com": "PostHog", "segment.io": "Segment",
    "segment.com": "Segment", "mixpanel.com": "Mixpanel", "amplitude.com": "Amplitude", "newrelic.com": "New Relic",
    "honeycomb.io": "Honeycomb", "logrocket.com": "LogRocket", "fullstory.com": "FullStory",
    "google-analytics.com": "Google Analytics", "googletagmanager.com": "Google Tag Manager", "hotjar.com": "Hotjar",
}
VECTOR_SUFFIX = {
    "pinecone.io": "Pinecone", "weaviate.cloud": "Weaviate", "weaviate.network": "Weaviate", "qdrant.io": "Qdrant",
    "zilliz.com": "Zilliz", "zillizcloud.com": "Zilliz", "upstash.io": "Upstash",
}
STORAGE_SUFFIX = {
    "amazonaws.com": "AWS", "blob.core.windows.net": "Azure Storage", "storage.googleapis.com": "Google Cloud Storage",
    "r2.cloudflarestorage.com": "Cloudflare R2",
}
IGNORED_DOMAINS = (
    "localhost", "example.com", "example.org", "example.net", "w3.org", "json-schema.org", "github.com",
    "githubusercontent.com", "npmjs.org", "npmjs.com", "pypi.org", "python.org", "mozilla.org", "wikipedia.org",
    "opensource.org", "creativecommons.org", "fonts.googleapis.com", "fonts.gstatic.com", "jsdelivr.net", "unpkg.com",
    "cdnjs.cloudflare.com", "apache.org", "gnu.org", "json.org", "yaml.org", "readthedocs.io", "readthedocs.org",
    "shields.io", "example.test", "localtest.me", "docker.io", "gcr.io", "ghcr.io", "quay.io", "pkg.go.dev",
    "golang.org", "schemastore.org", "rubygems.org", "crates.io", "maven.org", "nodejs.org", "kubernetes.io", "k8s.io",
)
IGNORED_SUFFIXES = (".internal", ".local", ".svc", ".cluster.local", ".lan", ".test", ".invalid", ".localhost", ".example")
IGNORED_PREFIXES = ("docs.", "schemas.", "schema.")
# Two letter country domains put the company one label further left (example.co.uk, example.com.au).
SECOND_LEVEL = {"co", "com", "org", "net", "gov", "ac", "edu"}
# Endings that name a file or a property, not a place on the internet: process.env, config.json.
CODE_TLDS = {"env", "json", "yml", "yaml", "toml", "lock", "cfg", "ini", "conf", "log", "sql", "html", "css", "tsx", "jsx", "xml", "txt"}

# SDK clients. The names say which vendor a client talks to, not where.
CLIENTS = {
    "OpenAI": "OpenAI", "AsyncOpenAI": "OpenAI", "AzureOpenAI": "Azure OpenAI", "Anthropic": "Anthropic",
    "AsyncAnthropic": "Anthropic", "Mistral": "Mistral", "Groq": "Groq", "Together": "Together", "Cohere": "Cohere",
    "Pinecone": "Pinecone", "QdrantClient": "Qdrant",
    "ChatOpenAI": "OpenAI", "OpenAIEmbeddings": "OpenAI", "AzureChatOpenAI": "Azure OpenAI", "ChatAnthropic": "Anthropic",
    "ChatMistralAI": "Mistral", "ChatGroq": "Groq", "ChatCohere": "Cohere",
}
LEGACY_MODULE_CALL = re.compile(r"\b(openai|anthropic)\.(?:chat\.completions|ChatCompletion|Completion|Embedding|embeddings|responses|messages)\b")
LOCAL_BASE = re.compile(r"(?:base_url|baseURL|baseUrl|api_base|endpoint|azure_endpoint)\s*[:=]\s*[\"']`?https?://(?:localhost|127\.|0\.0\.0\.0|\[::1\]|10\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.|host\.docker\.internal|[A-Za-z0-9-]+(?::\d+)?[/\"'`]|[A-Za-z0-9.-]+\.(?:internal|local|lan|svc|cluster\.local))")
AWS_CLIENT_CALLS = {"client", "resource", "Session"}
LOCATION_KEYS = re.compile(
    r"\b(base_url|baseURL|baseUrl|api_base|endpoint|endpoint_url|azure_endpoint|region|region_name|host|url|location)\s*[:=]"
)
PY_CLIENT = re.compile(r"(?<![\w.])(?:\w+\.)?(" + "|".join(sorted(CLIENTS, key=len, reverse=True)) + r")\(")
JS_CLIENT = re.compile(r"\bnew\s+(" + "|".join(sorted(CLIENTS, key=len, reverse=True)) + r")\(")
BOTO = re.compile(r"\bboto3\.(client|resource|Session)\(\s*(?:[\"']([\w-]+)[\"'])?")
URL = re.compile(r"https?://(?:[^\s/@'\"]+@)?([A-Za-z0-9][A-Za-z0-9.-]*\.[A-Za-z]{2,})")
QUOTED_HOST = re.compile(r"""["']([A-Za-z0-9][A-Za-z0-9.-]*\.[A-Za-z]{2,})["']""")
# A region or location is written down, but not one this product can place (for example a Google Cloud region).
UNPLACED_REGION = re.compile(
    r"""(?i)\b(region|region_name|location|zone)\b["']?\s*[:=]\s*["']?"""
    r"""((?:us|europe|asia|australia|southamerica|northamerica|me|africa|eu|ap|sa|ca)-[a-z]+\d{1,2}(?:-[a-f])?)(?![a-z0-9-])""")
REPLICA = re.compile(r"(?i)(replica|replicat|backup|disaster|failover|(?<![a-z0-9])dr(?![a-z0-9])|cross[_-]region|standby|secondary)")
INTERNAL_SUFFIXES = (".internal", ".svc", ".cluster.local", ".lan", ".local")
# Services people use without ever writing a vendor name in their own code.
NAMED_EXTERNAL = {
    "stripe.com": "Stripe", "login.microsoftonline.com": "Microsoft Entra", "twilio.com": "Twilio",
    "sendgrid.com": "SendGrid", "sendgrid.net": "SendGrid", "slack.com": "Slack", "auth0.com": "Auth0",
    "okta.com": "Okta", "resend.com": "Resend", "supabase.co": "Supabase", "firebaseio.com": "Firebase", "paypal.com": "PayPal",
    "mailgun.net": "Mailgun", "algolia.net": "Algolia", "shopify.com": "Shopify", "hubspot.com": "HubSpot",
    "salesforce.com": "Salesforce", "zendesk.com": "Zendesk", "intercom.io": "Intercom", "vercel.app": "Vercel",
}
# A bare link is not architecture. An outside service counts only where the line looks like a call or a setting.
CALL_CONTEXT = re.compile(
    r"(?i)(fetch\(|axios|requests\.|httpx|urllib|urlopen|\.get\(|\.post\(|curl\s|wget\s|webhook|endpoint|base_?url|api_?(?:url|host|base)|\bhost\b|(?:service|server|supabase|api)_?url\s*[:=])"
)
ENV_URL = re.compile(r"\b[A-Z][A-Z0-9_]*_(?:URL|URI|HOST|ENDPOINT|BASE)\b")
REGION_CONTEXT = re.compile(r"(?i)(location|region)")


@dataclass(frozen=True)
class Evidence:
    kind: str          # region, endpoint, client, replication
    file: str
    line: int
    text: str
    data: tuple = ()   # sorted (key, value) pairs

    def get(self, key: str, default=None):
        for k, v in self.data:
            if k == key:
                return v
        return default

    @property
    def where(self) -> str:
        return f"{self.file}:{self.line}"


@dataclass(frozen=True)
class ScanResult:
    evidence: tuple
    files_scanned: int
    seconds: float


_KEYWORDS = r"(?:secret|passw(?:or)?d|pwd|token|api[_-]?key|apikey|access[_-]?key|private[_-]?key|credential|signature|sig|auth|cred|key)"
_BORING = r"(?!\[redacted)(?!(?:none|null|true|false|undefined|nil|string|str|env|os)\b)"
SECRET_PATTERNS = (
    (re.compile(r"([A-Za-z][A-Za-z0-9+.-]*://)[^\s/'\"`]*@"), r"\1[redacted]@"),
    (re.compile(r"(?i)(authorization[\"']?\s*[:=]\s*[\"']?(?:basic|bearer|token|digest)\s+)[^\s\"']+"), r"\1[redacted]"),
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]{12,}"), r"\1[redacted]"),
    (re.compile(r"(?i)((?:^|\s)(?:-u|--user)\s+)[^\s\"']+"), r"\1[redacted]"),
    (re.compile(r"(?i)(hooks\.slack\.com/services/)[A-Za-z0-9/_-]+"), r"\1[redacted]"),
    (re.compile(r"(?i)(discord(?:app)?\.com/api/webhooks/)[0-9]+/[A-Za-z0-9_-]+"), r"\1[redacted]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{4,}"), "[redacted]"),
    (re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), "[redacted]"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{30,}"), "[redacted]"),
    (re.compile(r"(?i)\b(?:sk|pk|rk|gsk|pcsk|hf|xai|npm|glpat|whsec|github_pat|gh[pousr]|xox[abprs]|sk_live|sk_test)[-_][A-Za-z0-9_-]{16,}"), "[redacted]"),
    (re.compile(r"(?i)([?&;][A-Za-z0-9_.-]*" + _KEYWORDS + r"[A-Za-z0-9_.-]*=)[^&\s\"'`]+"), r"\1[redacted]"),
    (re.compile(r"(?i)(x-[a-z-]*(?:key|token|signature|auth)[a-z-]*|api-key)(\s*[:=]\s*[\"']?)[^\s\"',]+"), r"\1\2[redacted]"),
    (re.compile(r"(?i)([A-Za-z0-9_.-]*" + _KEYWORDS + r"[A-Za-z0-9_.-]*[\"']?\s*[:=]\s*[\"'`]?)" + _BORING + r"[^\s\"',;&#)}\]`]{4,}"), r"\1[redacted]"),
    (re.compile(r"([\"'])(?=[^\"']*[A-Za-z])(?=[^\"']*\d)[A-Za-z0-9_+=-]{32,}\1"), r"\1[redacted]\1"),
)


def redact(text: str) -> str:
    """Remove anything that looks like a credential before a line is kept or shown."""
    for pattern, repl in SECRET_PATTERNS:
        text = pattern.sub(repl, text)
    return text


def _ev(kind: str, file: str, line: int, text: str, **data) -> Evidence:
    return Evidence(kind, file, line, redact(text.strip())[:200], tuple(sorted(data.items())))


def classify_host(host: str) -> Optional[tuple]:
    """(category, vendor) for a hostname, or None for hosts that are not architecture."""
    h = host.lower().rstrip(".")
    if "." not in h or h.endswith(IGNORED_SUFFIXES) or h.startswith(IGNORED_PREFIXES):
        return None
    if h.rsplit(".", 1)[1] in CODE_TLDS or h.rsplit(".", 1)[0] in SECOND_LEVEL:
        return None
    if any(h == d or h.endswith("." + d) for d in IGNORED_DOMAINS):
        return None
    if h in MODEL_HOSTS:
        return "model_api", MODEL_HOSTS[h]
    for table, category in ((TELEMETRY_SUFFIX, "telemetry"), (VECTOR_SUFFIX, "vector_db"), (STORAGE_SUFFIX, "storage")):
        for suffix, vendor in table.items():
            if h == suffix or h.endswith("." + suffix):
                return category, vendor
    for suffix, vendor in NAMED_EXTERNAL.items():
        if h == suffix or h.endswith("." + suffix):
            return "external", vendor
    parts = h.split(".")
    if len(parts) >= 3 and len(parts[-1]) == 2 and parts[-2] in SECOND_LEVEL:
        return "external", ".".join(parts[-3:])
    return "external", ".".join(parts[-2:])


def _api_host(h: str) -> bool:
    """A named vendor's API or sign in host is architecture even without a call in sight. Its marketing and payment link hosts are not."""
    return any(h == k or h.endswith("." + k) for k in NAMED_EXTERNAL) and h.startswith(("api.", "login.", "auth.", "oauth.", "hooks."))


def _known_vendor_host(h: str) -> bool:
    """A bare hostname in quotes counts only when it is a vendor we can name, to keep strings like file names out."""
    if h in MODEL_HOSTS:
        return True
    tables = (TELEMETRY_SUFFIX, VECTOR_SUFFIX, STORAGE_SUFFIX)
    return any(h == k or h.endswith("." + k) for t in tables for k in t)


def _is_comment(line: str) -> bool:
    s = line.lstrip()
    return s.startswith(("#", "//", "/*", "*", "--", ";"))


def _statement(lines: list, start: int) -> str:
    """The call that begins on lines[start], through its closing parenthesis (at most 12 lines)."""
    depth, out = 0, []
    for chunk in lines[start:start + 12]:
        out.append(chunk)
        depth += chunk.count("(") - chunk.count(")")
        if depth <= 0:
            break
    return " ".join(out)


DEFAULT_BEFORE = re.compile(r"(\|\||\?\?|:-|\bdefault\b[^,=]{0,12}[:=]?\s*|(?:getenv|environ\.get|env|\.get)\([^)]*,\s*)\s*[\"'`]?$", re.I)
PLACEHOLDER = re.compile(r"(?i)(placeholder|your[-_ ]|<your|example|xxxx|changeme)")
TEST_FILE = re.compile(r"(?i)(\.|_|-)(test|spec|stories|story|mock|mocks)\.[a-z0-9]+$|^test_.*\.py$|\.d\.ts$|\.min\.|\.lock$")
EXAMPLE_FILE = re.compile(r"(?i)(example|sample|template|\.dist)")
DOC_EXT = {".md", ".mdx", ".rst", ".txt"}
CLIENT_KEYS = tuple(CLIENTS) + ("boto3",)
AZURE_ALT = None
DECLARE = re.compile(
    r"(?i)\b(?:data|everything|all[^.]{0,30}|customer[^.]{0,20}|records|documents|storage)\b[^.\n]{0,50}?"
    r"\b(?:stays?|remains?|resides?|is stored|are stored|is hosted|are hosted|hosted|stored|runs?|processed)\b[^.\n]{0,25}?"
    r"\b(?:in|within|inside|on)\s+(?:the\s+)?(EU|European Union|UAE|Germany|Ireland|France|Singapore|India|Japan|Canada|"
    r"United Kingdom|UK|Switzerland|Australia|Brazil|Saudi Arabia|Qatar|Bahrain|United States|US)\b"
)
DECLARE_JUR = {
    "eu": "EU", "european union": "EU", "uae": "AE", "germany": "DE", "ireland": "IE", "france": "FR", "singapore": "SG",
    "india": "IN", "japan": "JP", "canada": "CA", "united kingdom": "GB", "uk": "GB", "switzerland": "CH",
    "australia": "AU", "brazil": "BR", "saudi arabia": "SA", "qatar": "QA", "bahrain": "BH", "united states": "US", "us": "US",
}
# Hostnames that state a region in their own name. The repo says it, so it is evidence, not a guess.
REGIONAL_HOSTS = (
    (re.compile(r"(?:^|\.)(eu)(?:-assets)?\.i\.posthog\.com$|^eu\.posthog\.com$"), "EU"),
    (re.compile(r"(?:^|\.)us(?:-assets)?\.i\.posthog\.com$|^us\.posthog\.com$"), "US"),
    (re.compile(r"\.de\.sentry\.io$"), "EU"),
    (re.compile(r"\.us\.sentry\.io$"), "US"),
    (re.compile(r"datadoghq\.eu$"), "EU"),
    (re.compile(r"(?:^|\.)api\.eu\.mailgun\.net$|^api\.eu\.amplitude\.com$|^api-eu\.mixpanel\.com$"), "EU"),
)
AZURE_OPENAI = re.compile(r"\.openai\.azure\.com$")


def regional_host(h: str) -> str:
    for pattern, jur in REGIONAL_HOSTS:
        if pattern.search(h):
            return jur
    return ""


def _azure_regex():
    global AZURE_ALT
    if AZURE_ALT is None:
        AZURE_ALT = re.compile(r"(?<![a-z0-9])(" + "|".join(azure_codes()) + r")(?![a-z0-9])")
    return AZURE_ALT


def _declared(rel: str, n: int, line: str) -> list:
    m = DECLARE.search(line)
    jur = DECLARE_JUR.get(m.group(1).lower()) if m else None
    return [_ev("declared", rel, n, line, jur=jur, phrase=m.group(1))] if jur else []


def scan_doc(rel: str, text: str) -> list:
    """Prose and comments can only declare. They never count as infrastructure."""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        out.extend(_declared(rel, n, line))
    return out


def scan_text(rel: str, text: str) -> list:
    out: list = []
    lines = text.splitlines()
    azure_re = _azure_regex()
    for i, line in enumerate(lines):
        n = i + 1
        if len(line) > 2000:
            continue
        if _is_comment(line):
            out.extend(_declared(rel, n, line))
            continue
        regions = []
        if "-" in line:
            for m in AWS_CODE.finditer(line):
                code = m.group(0)
                info = lookup(code[:-1] if code[-1].isalpha() else code, "aws")
                if info:
                    regions.append((info, m.start()))
        if REGION_CONTEXT.search(line):
            m = azure_re.search(line.lower())
            if m:
                info = lookup(m.group(1), "azure")
                if info and all(info is not r for r, _ in regions):
                    regions.append((info, m.start()))
        if regions:
            window = " ".join(lines[max(0, i - 2): i + 3])
            hint = REPLICA.search(window)
            for info, pos in regions:
                if ".dkr.ecr." in line:
                    out.append(_ev("registry", rel, n, line, provider=info.provider, code=info.code, jur=info.jur or ""))
                    continue
                before = line[:pos].rstrip()
                is_default = bool(DEFAULT_BEFORE.search(before)) or bool(EXAMPLE_FILE.search(rel))
                out.append(_ev("region", rel, n, line, provider=info.provider, code=info.code, jur=info.jur or "",
                               replica=bool(hint), hint=hint.group(0).lower() if hint else "", default=is_default))
        if not regions:
            m = UNPLACED_REGION.search(line)
            if m:
                out.append(_ev("region_unplaced", rel, n, line, value=m.group(2).lower()))
        if "." in line and ("://" in line or "'" in line or '"' in line):
            hosts = [m.group(1).lower() for m in URL.finditer(line)] if "://" in line else []
            if "'" in line or '"' in line:
                for m in QUOTED_HOST.finditer(line):
                    h = m.group(1).lower()
                    if h not in hosts and _known_vendor_host(h):
                        hosts.append(h)
            for h in hosts:
                if h.endswith(INTERNAL_SUFFIXES):
                    out.append(_ev("internal", rel, n, line, host=h))
                    continue
                if PLACEHOLDER.search(line):
                    continue
                cls = ("model_api", "Azure OpenAI") if AZURE_OPENAI.search(h) else classify_host(h)
                if cls and cls[0] == "external" and not (CALL_CONTEXT.search(line) or ENV_URL.search(line) or _api_host(h)):
                    continue
                if cls:
                    out.append(_ev("endpoint", rel, n, line, host=h, category=cls[0], vendor=cls[1], region_jur=regional_host(h)))
        lm = LEGACY_MODULE_CALL.search(line)
        if lm and "(" in line and not re.match(r"\s*(from|import|#|//)", line):
            out.append(_ev("client", rel, n, line, vendor="OpenAI" if lm.group(1) == "openai" else "Anthropic", sdk=lm.group(1),
                           service="", explicit=False, explicit_key=""))
        if "(" in line and any(k in line for k in CLIENT_KEYS):
            client, service = None, ""
            m = PY_CLIENT.search(line) or JS_CLIENT.search(line)
            b = BOTO.search(line)
            if m and LOCAL_BASE.search(_statement(lines, i)):
                m = None  # a client pointed at this machine or a private address is not an outside service
            if m and not re.match(r"\s*(from|import)\b", line) and not re.match(r"\s*(class|def)\b", line):
                client = (CLIENTS[m.group(1)], m.group(1))
            elif b:
                client, service = ("AWS", "boto3"), b.group(2) or ""
            if client:
                stmt = _statement(lines, i)
                key = LOCATION_KEYS.search(stmt)
                out.append(_ev("client", rel, n, line, vendor=client[0], sdk=client[1], service=service,
                               explicit=bool(key), explicit_key=key.group(1) if key else ""))
    return out


PACKAGES = {
    "openai": "OpenAI", "anthropic": "Anthropic", "@anthropic-ai/sdk": "Anthropic", "pinecone": "Pinecone",
    "pinecone-client": "Pinecone", "@pinecone-database/pinecone": "Pinecone", "qdrant-client": "Qdrant",
    "@qdrant/js-client-rest": "Qdrant", "sentry-sdk": "Sentry", "@sentry/node": "Sentry", "@sentry/browser": "Sentry",
    "@sentry/react": "Sentry", "@sentry/nextjs": "Sentry", "posthog": "PostHog", "posthog-js": "PostHog",
    "posthog-node": "PostHog", "mistralai": "Mistral", "@mistralai/mistralai": "Mistral", "groq": "Groq",
    "groq-sdk": "Groq", "cohere": "Cohere", "cohere-ai": "Cohere", "ddtrace": "Datadog",
    "@datadog/browser-rum": "Datadog", "@segment/analytics-next": "Segment", "analytics-node": "Segment",
}
DEP_LINE = re.compile(r"^\s*[\"']?([@A-Za-z0-9_./-]+?)[\"']?\s*(?:[=<>~!^:]|$)")
SELF_HOSTED = ("postgres", "mysql", "mariadb", "mongo", "redis", "qdrant", "minio", "clickhouse", "kafka", "rabbitmq",
               "elasticsearch", "opensearch", "weaviate", "chroma", "ollama", "vllm")
IMAGE = re.compile(r"^\s*(?:-\s*)?image:\s*[\"']?([^\s\"'#]+)|^\s*FROM\s+(?:--platform=\S+\s+)?([^\s]+)", re.I)


def scan_dependencies(rel: str, text: str) -> list:
    name = os.path.basename(rel).lower()
    out = []
    if not (name.startswith("requirements") and name.endswith(".txt") or name in ("package.json", "pyproject.toml")):
        return out
    for n, line in enumerate(text.splitlines(), 1):
        m = DEP_LINE.match(line)
        if m and m.group(1).lower() in PACKAGES:
            out.append(_ev("dependency", rel, n, line, vendor=PACKAGES[m.group(1).lower()], package=m.group(1).lower()))
    return out


def scan_images(rel: str, text: str) -> list:
    name = os.path.basename(rel).lower()
    if not (name.startswith(("dockerfile", "docker-compose", "compose")) or name.endswith((".yml", ".yaml"))):
        return []
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        m = IMAGE.match(line)
        if not m:
            continue
        ref = (m.group(1) or m.group(2) or "").lower()
        base = ref.split("/")[-1].split(":")[0].split("@")[0]
        for key in SELF_HOSTED:
            if key in base:
                out.append(_ev("service", rel, n, line, name=key, image=ref))
                break
    return out


def _files(root: str):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and d != ".git"
                             and not os.path.exists(os.path.join(dirpath, d, "pyvenv.cfg")))
        for name in sorted(filenames):
            if name in SKIP_FILES or TEST_FILE.search(name) or os.path.islink(os.path.join(dirpath, name)):
                continue
            ext = os.path.splitext(name)[1].lower()
            if (ext in CODE_EXT or name in CODE_NAMES or name.startswith(".env") or (name.startswith("requirements") and ext == ".txt")
                    or (name.startswith("docker-compose") and ext in (".yml", ".yaml"))):
                yield os.path.join(dirpath, name), "code"
            elif ext in DOC_EXT and (name.lower().startswith(("readme", "security", "architecture", "sovereign")) or "docs" in dirpath.split(os.sep)):
                yield os.path.join(dirpath, name), "doc"


def scan(root: str) -> ScanResult:
    t0 = time.perf_counter()
    root = os.path.abspath(root)
    evidence, count = [], 0
    for path, mode in _files(root):
        try:
            if not stat.S_ISREG(os.stat(path).st_mode) or os.path.getsize(path) > MAX_BYTES:
                continue
            raw = open(path, "rb").read()
            if b"\x00" in raw:
                continue
            text = raw.decode("utf-8", errors="replace")
        except OSError:
            continue
        count += 1
        rel = os.path.relpath(path, root).replace(os.sep, "/")
        if mode == "doc":
            evidence.extend(scan_doc(rel, text))
        else:
            evidence.extend(scan_text(rel, text))
            evidence.extend(scan_dependencies(rel, text))
            evidence.extend(scan_images(rel, text))
    own = re.sub(r"[^a-z0-9]", "", os.path.basename(root).lower())
    kept = []
    for e in evidence:
        if e.kind == "endpoint" and e.get("category") == "external" and len(own) >= 5:
            if re.sub(r"[^a-z0-9]", "", e.get("vendor", "").split(".")[0].lower()) == own:
                continue  # the repository is named exactly for this domain: its own address, not an outside service
        kept.append(e)
    kept.sort(key=lambda e: (e.file, e.line, e.kind, e.data))
    return ScanResult(tuple(kept), count, round(time.perf_counter() - t0, 3))


def verify_evidence(root: str, items) -> list:
    """Re-read each cited line. Returns the items whose text no longer matches the file."""
    bad = []
    for e in items:
        try:
            lines = open(os.path.join(root, e.file), encoding="utf-8", errors="replace").read().splitlines()
            if e.text[:60] not in redact(lines[e.line - 1].strip()):
                bad.append(e)
        except (OSError, IndexError):
            bad.append(e)
    return bad
