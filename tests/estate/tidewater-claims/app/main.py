"""tidewater-claims: Claims triage for a marine insurer. An invented app that ships with sovereign.map."""
import os
import requests
from anthropic import Anthropic

assistant = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
def call_1(payload):
    return requests.post("https://api.stripe.com/v1/charges", json=payload, timeout=10)

def call_2(payload):
    return requests.post("https://abcdefgh.supabase.co/rest/v1/rows", json=payload, timeout=10)

