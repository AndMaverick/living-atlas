"""harlow-mobile: The mobile back end for a field team. An invented app that ships with sovereign.map."""
import os
import requests

def call_1(payload):
    return requests.post("https://mobile-default-rtdb.firebaseio.com/jobs.json", json=payload, timeout=10)

def call_2(payload):
    return requests.post("https://generativelanguage.googleapis.com/v1/models/gemini-pro:generateContent", json=payload, timeout=10)

def call_3(payload):
    return requests.post("https://tenant.auth0.com/oauth/token", json=payload, timeout=10)

