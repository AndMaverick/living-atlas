"""orbit-billing: Invoicing and collections for a regional logistics firm. An invented app that ships with sovereign.map."""
import os
import requests
from ddtrace import tracer
import sentry_sdk

def call_1(payload):
    return requests.post("https://api.stripe.com/v1/charges", json=payload, timeout=10)

sentry_sdk.init(dsn=os.environ["SENTRY_DSN"])
span = tracer.trace("request")
def call_2(payload):
    return requests.post("https://tenant.auth0.com/oauth/token", json=payload, timeout=10)

