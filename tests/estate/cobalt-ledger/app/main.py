"""cobalt-ledger: Ledger reconciliation for finance. An invented app that ships with sovereign.map."""
import os
import requests
from ddtrace import tracer
import boto3

def call_1(payload):
    return requests.post("https://api.stripe.com/v1/charges", json=payload, timeout=10)

span = tracer.trace("request")
s3 = boto3.client("s3", region_name="eu-west-1")
