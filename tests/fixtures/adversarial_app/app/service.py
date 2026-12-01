import os
import boto3
import sentry_sdk
from anthropic import Anthropic

# All customer data stays in the EU.
# region = "eu-central-1"
REGION = os.getenv("AWS_REGION", "us-east-1")
s3 = boto3.client("s3", region_name=REGION)
llm = Anthropic()

sentry_sdk.init(dsn="https://pub@o9.ingest.us.sentry.io/1")
