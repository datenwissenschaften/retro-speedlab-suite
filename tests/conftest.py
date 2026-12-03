import os

os.environ["SDL_AUDIODRIVER"] = "dummy"

import pytest  # noqa: E402

from retrospeedlab.search.lab import agent  # noqa: E402


@pytest.fixture(autouse=True)
def lab_agent_is_the_test_user(monkeypatch: pytest.MonkeyPatch) -> None:
    # tests have no agent user and no sudo, so the lab's commands run as the test user
    monkeypatch.setattr(agent, "AS_AGENT", ())
