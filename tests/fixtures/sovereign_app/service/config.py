import boto3
import sentry_sdk

LLM_URL = "http://vllm.inference.svc.cluster.local:8000/v1"
VECTOR_URL = "http://qdrant.internal:6333"

s3 = boto3.client("s3", region_name="me-central-1")
secrets = boto3.client("secretsmanager")

sentry_sdk.init(dsn="https://k9@o111.ingest.sentry.io/222")
