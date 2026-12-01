"""foxglove-chat: A support assistant that answers from internal docs. An invented app that ships with sovereign.map."""
import os
import requests
from anthropic import Anthropic
from openai import OpenAI

llm = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
assistant = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
def call_1(payload):
    return requests.post("https://docs-index.weaviate.cloud/v1/objects", json=payload, timeout=10)

