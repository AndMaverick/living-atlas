"""northwind-ops: Warehouse alerts and shift paging. An invented app that ships with sovereign.map."""
import os
import requests
from ddtrace import tracer
import boto3

s3 = boto3.client("s3", region_name="us-east-1")
span = tracer.trace("request")
def call_1(payload):
    return requests.post("https://slack.com/api/chat.postMessage", json=payload, timeout=10)

def call_2(payload):
    return requests.post("https://api.twilio.com/2010-04-01/Accounts", json=payload, timeout=10)

