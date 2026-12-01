"""lantern-search: Semantic search over a help centre. An invented app that ships with sovereign.map."""
import os
import requests
from openai import OpenAI
from pinecone import Pinecone
import sentry_sdk

llm = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
index = Pinecone(api_key=os.environ["PINECONE_KEY"]).Index("docs")
sentry_sdk.init(dsn=os.environ["SENTRY_DSN"])
