import signal
from collections.abc import Iterator

import pytest
import sentry_sdk
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport

from retrospeedlab.runner.cli import stopped

sent: list[Envelope] = []


class Recorded(Transport):
    def capture_envelope(self, envelope: Envelope) -> None:
        sent.append(envelope)


@pytest.fixture
def bugsink() -> Iterator[None]:
    sent.clear()
    sentry_sdk.init(dsn="https://key@bugsink.invalid/10", transport=Recorded)
    yield
    sentry_sdk.get_client().close()


@pytest.mark.usefixtures("bugsink")
def test_the_search_pool_breaking_after_a_planned_stop_reaches_no_bugsink_issue() -> None:
    sentry_sdk.capture_exception(RuntimeError("A search job raised before the stop"))
    assert len(sent) == 1

    with pytest.raises(SystemExit):
        stopped(signal.SIGTERM, None)
    sentry_sdk.capture_exception(RuntimeError("All 2 search jobs of the round raised in the game"))

    assert len(sent) == 1
