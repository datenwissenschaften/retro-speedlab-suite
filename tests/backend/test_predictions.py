import asyncio
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
import respx

from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.live.speedrun import Speedrun
from retrospeedlab.backend.oauth.session import OAuthSession
from retrospeedlab.backend.oauth.store import seed_refresh_token
from retrospeedlab.backend.predictions import desk as desk_module
from retrospeedlab.backend.predictions.desk import NO_SCOPE, PredictionDesk
from retrospeedlab.backend.twitch.grant import PROVIDER, TOKEN_URL, twitch_client
from retrospeedlab.backend.twitch.helix import HELIX_BASE
from retrospeedlab.backend.twitch.predictions import PREDICTION_SCOPE, VALIDATE_URL
from retrospeedlab.backend.twitch.settings import TwitchSettings

from .moments import IDLE, speedrun_metadata
from .test_questions import GRANT

NOW = datetime(2026, 11, 25, 20, 0, tzinfo=UTC)
OPENED = {"id": "p1", "outcomes": [{"id": "yes", "title": "Yes"}, {"id": "no", "title": "No"}]}


def _run(levels_cleared: int) -> Speedrun:
    reported = speedrun_metadata(4, 70.0, None, IDLE)["speedrun"]
    level_two = {"level": "Level 2", "seconds": 70.0, "level_seconds": 5.31, "first_seconds": 70.0}
    reported["splits"] = [*reported["splits"], level_two][: 1 + levels_cleared]
    return Speedrun.model_validate(reported)


def _desk(tmp_path: Path, scopes: list[str]) -> tuple[PredictionDesk, respx.Route, respx.Route]:
    Base.metadata.create_all(engine)
    seed_refresh_token(PROVIDER, "first")
    respx.post(TOKEN_URL).mock(return_value=httpx.Response(200, json=GRANT))
    respx.get(VALIDATE_URL).mock(return_value=httpx.Response(200, json={"scopes": scopes}))
    respx.get(f"{HELIX_BASE}/users").mock(return_value=httpx.Response(200, json={"data": [{"id": "42"}]}))
    opened = respx.post(f"{HELIX_BASE}/predictions").mock(return_value=httpx.Response(200, json={"data": [OPENED]}))
    resolved = respx.patch(f"{HELIX_BASE}/predictions").mock(return_value=httpx.Response(200, json={"data": []}))
    session = OAuthSession(twitch_client(TwitchSettings(client_id="client", client_secret="secret")))
    return PredictionDesk(session, tmp_path / "bet.json"), opened, resolved


@respx.mock
def test_a_prediction_refuses_to_start_without_the_twitch_scope(tmp_path: Path) -> None:
    desk, opened, _ = _desk(tmp_path, ["channel:manage:redemptions"])
    assert asyncio.run(desk.start(NOW)) == NO_SCOPE
    assert not opened.called


@respx.mock
def test_a_prediction_on_the_next_level_resolves_yes_once_the_ai_clears_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    desk, opened, resolved = _desk(tmp_path, [PREDICTION_SCOPE])
    runs = [_run(1)]
    monkeypatch.setattr(desk_module, "live_game", lambda: "pixel-pilgrim")
    monkeypatch.setattr(desk_module, "ai_run", lambda game: runs[-1])

    reply = asyncio.run(desk.start(NOW))
    asyncio.run(desk.settle(NOW + timedelta(minutes=10)))
    assert not resolved.called
    runs.append(_run(2))
    asyncio.run(desk.settle(NOW + timedelta(minutes=20)))

    assert (
        reply
        == "Prediction open for 5 minutes: Does the AI clear Level 2 within the hour? Vote with your channel points!"
    )
    assert json.loads(opened.calls.last.request.content)["title"] == "Does the AI clear Level 2 within the hour?"
    assert json.loads(resolved.calls.last.request.content)["winning_outcome_id"] == "yes"
    assert desk.bet is None
    assert not (tmp_path / "bet.json").exists()
