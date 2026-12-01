import sentry_sdk
import requests

sentry_sdk.init(dsn="https://abc123@o4500000.ingest.sentry.io/4500001")


def track(event: str, props: dict) -> None:
    requests.post("https://us.i.posthog.com/capture/", json={"event": event, "properties": props})
