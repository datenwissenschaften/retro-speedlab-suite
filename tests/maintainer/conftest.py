from datetime import timedelta

import pytest

from retrospeedlab.maintainer import issues


@pytest.fixture(autouse=True)
def bugsink(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BUGSINK_API_BASE", "https://bugs.example.com/api/canonical/0")
    monkeypatch.setenv("BUGSINK_TEAM_ID", "team")


@pytest.fixture(autouse=True)
def every_poll_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(issues, "CHECK_EVERY", timedelta(0))
