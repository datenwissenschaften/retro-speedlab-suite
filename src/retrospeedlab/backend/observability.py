import json
import os
import re
from collections.abc import Mapping

import sentry_sdk
from sentry_sdk.integrations.loguru import LoguruIntegration
from sentry_sdk.scrubber import EventScrubber
from sentry_sdk.types import Event

from .config import APP_VERSION, BUGSINK_DSN, STAGE

EVENT_FORMAT = "{name}:{function} - {message}"
SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|DSN|JWT|DATABASE_URL", re.IGNORECASE)
SHORTEST_SECRET = 8
FILTERED = "[Filtered]"
NUMBERS = re.compile(r"\d+")
# discord.py retries the gateway on its own and logs each retry; the hosts check shows a lasting outage.
GATEWAY_RETRY = ("discord.client", "Attempting a reconnect in %.2fs")


def secret_values(environment: Mapping[str, str]) -> list[str]:
    return [value for name, value in environment.items() if SECRET_NAME.search(name) and len(value) >= SHORTEST_SECRET]


def scrubbed(event: Event, secrets: list[str]) -> Event:
    text = json.dumps(event)
    for secret in secrets:
        text = text.replace(json.dumps(secret)[1:-1], FILTERED)
    return json.loads(text)


def grouped(event: Event) -> Event:
    # Timings and counts change with every retry; without them, one outage stays one Bugsink issue.
    if "logentry" in event and "exception" not in event:
        event["fingerprint"] = [NUMBERS.sub("", event["logentry"]["message"] or "")]
    return event


def reported(event: Event, secrets: list[str]) -> Event | None:
    if (event.get("logger"), event.get("logentry", {}).get("message")) == GATEWAY_RETRY:
        return None
    return grouped(scrubbed(event, secrets))


def init_error_reporting() -> None:
    if BUGSINK_DSN is None:
        return

    secrets = secret_values(os.environ)
    sentry_sdk.init(
        dsn=BUGSINK_DSN,
        environment=STAGE,
        release=APP_VERSION,
        integrations=[LoguruIntegration(event_format=EVENT_FORMAT, breadcrumb_format=EVENT_FORMAT)],
        traces_sample_rate=0,
        send_client_reports=False,
        auto_session_tracking=False,
        include_local_variables=False,
        event_scrubber=EventScrubber(recursive=True),
        before_send=lambda event, hint: reported(event, secrets),
    )
