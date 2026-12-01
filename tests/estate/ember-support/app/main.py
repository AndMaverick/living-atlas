"""ember-support: A helpdesk copilot that posts to chat. An invented app that ships with sovereign.map."""
import os
import requests
from ddtrace import tracer
from openai import OpenAI
from pinecone import Pinecone

llm = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
def call_1(payload):
    return requests.post("https://slack.com/api/chat.postMessage", json=payload, timeout=10)

span = tracer.trace("request")
index = Pinecone(api_key=os.environ["PINECONE_KEY"]).Index("docs")
