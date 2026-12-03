import json

import pytest
import sentry_sdk
from loguru import logger
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport

from retrospeedlab.search.logger import FILTERED, release, secret_values, setup_logging

SECRET = "upload-key-4f2b9c"


def test_setup_logging_filters_below_the_configured_level(capsys: pytest.CaptureFixture[str]):
    setup_logging("WARNING")

    logger.info("hidden")
    logger.warning("visible")

    output = capsys.readouterr().err
    assert "visible" in output
    assert "hidden" not in output


class Recorded(Transport):
    def __init__(self) -> None:
        super().__init__()
        self.events: list[str] = []

    def capture_envelope(self, envelope: Envelope) -> None:
        self.events.append(json.dumps(envelope.get_event()))


def leak(settings: str) -> None:
    raise RuntimeError(f"upload failed for {settings}")


def test_bugsink_events_carry_no_secret_and_no_frame_locals(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("BUGSINK_DSN", "https://public@bugs.invalid/1")
    monkeypatch.setenv("SOURCE_REVISIONS", "retro-speedlab-suite=4be8dcc")
    monkeypatch.setenv("UPLOAD_API_KEY", SECRET)
    setup_logging("WARNING")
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


def test_the_bugsink_release_is_the_deployed_suite_commit():
    assert release({"SOURCE_REVISIONS": "retro-speedlab-suite=4be8dcc"}) == "retro-speedlab-suite@4be8dcc"
    with pytest.raises(RuntimeError, match="SOURCE_REVISIONS"):
        release({})
    with pytest.raises(RuntimeError, match="retro-speedlab-suite=<commit>"):
        release({"SOURCE_REVISIONS": "retro-speedlab-core=4be8dcc"})


def test_a_bugsink_dsn_without_the_deployed_revision_fails_before_logging_starts(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("BUGSINK_DSN", "https://public@bugs.invalid/1")
    monkeypatch.delenv("SOURCE_REVISIONS", raising=False)

    with pytest.raises(RuntimeError, match="SOURCE_REVISIONS"):
        setup_logging("WARNING")


def test_secret_values_are_the_long_values_of_secret_names():
    environment = {"UPLOAD_API_KEY": SECRET, "GITHUB_TOKEN": "short", "FRONTEND_URL": "https://retrospeedlab.com"}

    assert secret_values(environment) == [SECRET]
