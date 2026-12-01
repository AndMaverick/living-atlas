"""saffron-checkout: Checkout and receipts for a small retailer. An invented app that ships with sovereign.map."""
import os
import requests
import sentry_sdk

def call_1(payload):
    return requests.post("https://api.stripe.com/v1/charges", json=payload, timeout=10)

def call_2(payload):
    return requests.post("https://api.twilio.com/2010-04-01/Accounts", json=payload, timeout=10)

def call_3(payload):
    return requests.post("https://tenant.auth0.com/oauth/token", json=payload, timeout=10)

sentry_sdk.init(dsn=os.environ["SENTRY_DSN"])
