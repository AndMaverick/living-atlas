"""Read a repository and list what it says about where things run, with file and line.

Read only. Nothing is executed and nothing leaves the machine. Every item is a
fact about the text of the repository, never a guess about where a vendor hosts.
"""
from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass
from typing import Optional

from .catalog import AWS_CODE, azure_codes, lookup

SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "env", "dist", "build", "target", "vendor",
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

# SDK clients. The names say which vendor a client talks to, not where.
CLIENTS = {
    "OpenAI": "OpenAI", "AsyncOpenAI": "OpenAI", "AzureOpenAI": "Azure OpenAI", "Anthropic": "Anthropic",
    "AsyncAnthropic": "Anthropic", "Mistral": "Mistral", "Groq": "Groq", "Together": "Together", "Cohere": "Cohere",
    "Pinecone": "Pinecone", "QdrantClient": "Qdrant",
}
AWS_CLIENT_CALLS = {"client", "resource", "Session"}
LOCATION_KEYS = re.compile(
    r"\b(base_url|baseURL|baseUrl|api_base|endpoint|endpoint_url|azure_endpoint|region|region_name|host|url|location)\s*[:=]"
)
PY_CLIENT = re.compile(r"(?<![\w.])(?:\w+\.)?(" + "|".join(sorted(CLIENTS, key=len, reverse=True)) + r")\(")
JS_CLIENT = re.compile(r"\bnew\s+(" + "|".join(sorted(CLIENTS, key=len, reverse=True)) + r")\(")
BOTO = re.compile(r"\bboto3\.(client|resource|Session)\(\s*(?:[\"']([\w-]+)[\"'])?")
URL = re.compile(r"https?://(?:[^\s/@'\"]+@)?([A-Za-z0-9][A-Za-z0-9.-]*\.[A-Za-z]{2,})")
QUOTED_HOST = re.compile(r"""["']([A-Za-z0-9][A-Za-z0-9.-]*\.[A-Za-z]{2,})["']""")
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


SECRET_PATTERNS = (
    (re.compile(r"(https?://)[^\s/@'\"]+@"), r"\1[redacted]@"),
    (re.compile(r"(?i)\b(?:sk|pk|rk)[-_](?:live|test|proj|ant)?[-_]?[A-Za-z0-9_-]{16,}"), "[redacted]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[redacted]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"), "[redacted]"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"), "[redacted]"),
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]{16,}"), r"\1[redacted]"),
    (re.compile(r"(?i)((?:api[_-]?key|secret|token|password|passwd|pwd|authorization)[\"']?\s*[:=]\s*[\"'])[^\"'\s]{6,}([\"'])"),
     r"\1[redacted]\2"),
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
    return "external", ".".join(parts[-2:])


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


def scan_text(rel: str, text: str) -> list:
    out: list = []
    lines = text.splitlines()
    azure = azure_codes()
    for i, line in enumerate(lines):
        n = i + 1
        if _is_comment(line):
            continue
        regions = []
        for m in AWS_CODE.finditer(line):
            info = lookup(m.group(0), "aws")
            if info:
                regions.append(info)
        if REGION_CONTEXT.search(line):
            low = line.lower()
            for code in azure:
                if re.search(r"(?<![a-z0-9])" + code + r"(?![a-z0-9])", low):
                    info = lookup(code, "azure")
                    if info and info not in regions:
                        regions.append(info)
                    break
        window = " ".join(lines[max(0, i - 2): i + 3])
        hint = REPLICA.search(window)
        for info in regions:
            out.append(_ev("region", rel, n, line, provider=info.provider, code=info.code, jur=info.jur or "",
                           replica=bool(hint), hint=hint.group(0).lower() if hint else ""))
        hosts = [m.group(1).lower() for m in URL.finditer(line)]
        for m in QUOTED_HOST.finditer(line):
            h = m.group(1).lower()
            if h not in hosts and _known_vendor_host(h):
                hosts.append(h)
        for h in hosts:
            if h.endswith(INTERNAL_SUFFIXES):
                out.append(_ev("internal", rel, n, line, host=h))
                continue
            cls = classify_host(h)
            if cls and cls[0] == "external" and not CALL_CONTEXT.search(line):
                continue
            if cls:
                out.append(_ev("endpoint", rel, n, line, host=h, category=cls[0], vendor=cls[1]))
        client, service = None, ""
        m = PY_CLIENT.search(line) or JS_CLIENT.search(line)
        b = BOTO.search(line)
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


def _files(root: str):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".git"))
        for name in sorted(filenames):
            if name in SKIP_FILES:
                continue
            ext = os.path.splitext(name)[1].lower()
            if ext in CODE_EXT or name in CODE_NAMES or name.startswith("docker-compose") or name.startswith(".env"):
                yield os.path.join(dirpath, name)


def scan(root: str) -> ScanResult:
    t0 = time.perf_counter()
    root = os.path.abspath(root)
    evidence, count = [], 0
    for path in _files(root):
        try:
            if os.path.getsize(path) > MAX_BYTES:
                continue
            raw = open(path, "rb").read()
            if b"\x00" in raw:
                continue
            text = raw.decode("utf-8", errors="replace")
        except OSError:
            continue
        count += 1
        evidence.extend(scan_text(os.path.relpath(path, root), text))
    evidence.sort(key=lambda e: (e.file, e.line, e.kind, e.data))
    return ScanResult(tuple(evidence), count, round(time.perf_counter() - t0, 3))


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
