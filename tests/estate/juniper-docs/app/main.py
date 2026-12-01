"""juniper-docs: Document tagging with open models. An invented app that ships with sovereign.map."""
import os
import requests

def call_1(payload):
    return requests.post("https://api-inference.huggingface.co/models/bert", json=payload, timeout=10)

def call_2(payload):
    return requests.post("https://api.mistral.ai/v1/chat/completions", json=payload, timeout=10)

def call_3(payload):
    return requests.post("https://cluster.qdrant.io/collections", json=payload, timeout=10)

