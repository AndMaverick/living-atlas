"""kestrel-analytics: Dashboards over product usage. An invented app that ships with sovereign.map."""
import os
import requests
import sentry_sdk

def call_1(payload):
    return requests.post("https://generativelanguage.googleapis.com/v1/models/gemini-pro:generateContent", json=payload, timeout=10)

def call_2(payload):
    return requests.post("https://mobile-default-rtdb.firebaseio.com/jobs.json", json=payload, timeout=10)

sentry_sdk.init(dsn=os.environ["SENTRY_DSN"])
