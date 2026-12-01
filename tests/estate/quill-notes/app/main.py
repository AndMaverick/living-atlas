"""quill-notes: A notes app with a writing assistant. An invented app that ships with sovereign.map."""
import os
import requests
from anthropic import Anthropic

assistant = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
def call_1(payload):
    return requests.post("https://abcdefgh.supabase.co/rest/v1/rows", json=payload, timeout=10)

def call_2(payload):
    return requests.post("https://api.github.com/repos/acme/notes/contents", json=payload, timeout=10)

