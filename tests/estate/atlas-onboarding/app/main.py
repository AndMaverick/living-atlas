"""atlas-onboarding: Customer onboarding portal. An invented app that ships with sovereign.map."""
import os
import requests

def call_1(payload):
    return requests.post("https://login.microsoftonline.com/common/oauth2/v2.0/token", json=payload, timeout=10)

def call_2(payload):
    return requests.post("https://dev-123456.okta.com/oauth2/default/v1/token", json=payload, timeout=10)

def call_3(payload):
    return requests.post("https://api.stripe.com/v1/charges", json=payload, timeout=10)

