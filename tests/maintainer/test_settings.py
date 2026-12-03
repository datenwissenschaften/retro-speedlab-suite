import json
from datetime import UTC, datetime, time
from pathlib import Path

import pytest
import sentry_sdk
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport

from retrospeedlab.maintainer.settings import FILTERED, LabWindows, secret_values, setup_logging

SECRET = "upload-key-4f2b9c"


class Recorded(Transport):
    def __init__(self) -> None:
        super().__init__()
        self.events: list[str] = []

    def capture_envelope(self, envelope: Envelope) -> None:
        self.events.append(json.dumps(envelope.get_event()))


def leak(settings: str) -> None:
    raise RuntimeError(f"upload failed for {settings}")


def test_bugsink_events_carry_no_secret_and_no_frame_locals(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("BUGSINK_DSN", "https://public@bugs.invalid/1")
    monkeypatch.setenv("UPLOAD_API_KEY", SECRET)
    setup_logging("WARNING", tmp_path / "retrospeedlab.maintainer.log")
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


def test_a_lab_window_holds_back_merges_while_it_lasts() -> None:
    lab = LabWindows((time(1, 35), time(13, 35)), 45)
    inside, after = datetime(2026, 11, 18, 14, 19, tzinfo=UTC), datetime(2026, 11, 18, 14, 20, tzinfo=UTC)
    past_midnight = datetime(2026, 11, 19, 1, 40, tzinfo=UTC)

    assert lab.blocks(inside)
    assert lab.blocks(past_midnight)
    assert not lab.blocks(after)
