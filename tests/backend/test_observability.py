import json
import logging

import pytest
import sentry_sdk
from loguru import logger
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport

from retrospeedlab.backend import observability
from retrospeedlab.backend.observability import FILTERED, init_error_reporting, secret_values

SECRET = "upload-key-4f2b9c"


class Recorded(Transport):
    def __init__(self) -> None:
        super().__init__()
        self.events: list[str] = []

    def capture_envelope(self, envelope: Envelope) -> None:
        self.events.append(json.dumps(envelope.get_event()))


def leak(settings: str) -> None:
    raise RuntimeError(f"upload failed for {settings}")


def test_bugsink_events_carry_no_secret_and_no_frame_locals(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(observability, "BUGSINK_DSN", "https://public@bugs.invalid/1")
    monkeypatch.setenv("UPLOAD_API_KEY", SECRET)
    init_error_reporting()
    recorded = Recorded()
    sentry_sdk.get_client().transport = recorded
    try:
        leak(f"Upload(api_key='{SECRET}')")
    except RuntimeError:
        sentry_sdk.capture_exception()
    sentry_sdk.get_client().close()

    assert len(recorded.events) == 1
    assert SECRET not in recorded.events[0]
    assert FILTERED in recorded.events[0]
    assert '"vars"' not in recorded.events[0]


def test_secret_values_are_the_long_values_of_secret_names() -> None:
    environment = {"UPLOAD_API_KEY": SECRET, "GITHUB_TOKEN": "short", "FRONTEND_URL": "https://retrospeedlab.com"}

    assert secret_values(environment) == [SECRET]


def lake_down(seconds: str) -> str:
    return f"Promotion: the new games were not read: OSError('Error performing GET silver/games in {seconds}s')"


def test_a_logged_error_that_differs_only_in_numbers_is_one_bugsink_issue(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(observability, "BUGSINK_DSN", "https://public@bugs.invalid/1")
    init_error_reporting()
    recorded = Recorded()
    sentry_sdk.get_client().transport = recorded
    logger.error(lake_down("6.387155151"))
    logger.error(lake_down("2.133634782"))
    logger.error("Promotion: the owed Shorts were not looked up")
    sentry_sdk.get_client().close()

    first, second, other = (json.loads(event)["fingerprint"] for event in recorded.events)
    assert first == second
    assert first != other


def test_a_discord_gateway_retry_is_no_bugsink_issue_but_other_discord_errors_are(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(observability, "BUGSINK_DSN", "https://public@bugs.invalid/1")
    init_error_reporting()
    recorded = Recorded()
    sentry_sdk.get_client().transport = recorded
    discord_log = logging.getLogger("discord.client")
    try:
        raise TimeoutError
    except TimeoutError:
        discord_log.exception("Attempting a reconnect in %.2fs", 1.23)
        discord_log.exception("Ignoring exception in %s", "on_message")
    sentry_sdk.get_client().close()

    assert [json.loads(event)["logentry"]["message"] for event in recorded.events] == ["Ignoring exception in %s"]
