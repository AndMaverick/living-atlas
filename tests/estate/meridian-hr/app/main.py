"""meridian-hr: Leave and onboarding workflows for an HR team. An invented app that ships with sovereign.map."""
import os
import requests
from ddtrace import tracer

def call_1(payload):
    return requests.post("https://login.microsoftonline.com/common/oauth2/v2.0/token", json=payload, timeout=10)

def call_2(payload):
    return requests.post("https://dev-123456.okta.com/oauth2/default/v1/token", json=payload, timeout=10)

def call_3(payload):
    return requests.post("https://slack.com/api/chat.postMessage", json=payload, timeout=10)

span = tracer.trace("request")
