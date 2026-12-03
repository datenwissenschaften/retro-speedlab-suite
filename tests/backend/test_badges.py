import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
import respx
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from retrospeedlab.backend.badges.herald import check_badges
from retrospeedlab.backend.badges.model import BeatAiBadge
from retrospeedlab.backend.badges.settings import BadgeSettings
from retrospeedlab.backend.database import engine
from retrospeedlab.backend.discord.post import DISCORD_API
from retrospeedlab.backend.discord.settings import DiscordSettings
from retrospeedlab.backend.highscores.model import Highscore
from retrospeedlab.backend.players.model import ANONYMOUS

from .test_highscores import ai_won, published

SETTINGS = DiscordSettings("token", "records", "lab", "clips", "news", "ideas", "111", "222")
BADGES = BadgeSettings(guild="900", beat_ai_role="901")
NEWS_URL = f"{DISCORD_API}/channels/news/messages"
SET_AT = datetime(2026, 11, 26, tzinfo=UTC)

__all__ = ["published"]


@pytest.fixture(autouse=True)
def no_badges() -> Iterator[None]:
    with Session(engine) as session:
        session.execute(delete(BeatAiBadge))
        session.commit()
    yield


def kept(discord_id: str, name: str, version: str, frames: int) -> None:
    with Session(engine) as session:
        highscore = Highscore(
            game="comet_courier", version=version, discord_id=discord_id, name=name, frames=frames, inputs=b""
        )
        highscore.set_at = SET_AT
        session.add(highscore)
        session.commit()


def role_url(discord_id: str) -> str:
    return f"{DISCORD_API}/guilds/900/members/{discord_id}/roles/901"


def test_players_faster_than_the_ai_on_the_current_board_line_get_the_role_once(published: respx.MockRouter) -> None:
    ai_won(3600)
    kept("7", "Speedy", "1.0.0", 3000)
    kept("8", ANONYMOUS, "1.0.0", 3500)
    kept("9", "Slow", "1.0.0", 3600)
    kept("10", "Old", "0.9.0", 2000)
    kept("detached-ab", ANONYMOUS, "1.0.0", 2500)
    kept("11", "Away", "1.0.0", 3100)
    roles = {
        discord_id: published.put(role_url(discord_id)).respond(204)
        for discord_id in ("7", "8", "9", "10", "detached-ab")
    }
    away = published.put(role_url("11")).respond(404, json={"code": 10007})
    posts = published.post(NEWS_URL).respond(200, json={"id": "1"})

    asyncio.run(check_badges(SETTINGS, BADGES))
    asyncio.run(check_badges(SETTINGS, BADGES))

    assert {discord_id: route.call_count for discord_id, route in roles.items()} == {
        "7": 1,
        "8": 1,
        "9": 0,
        "10": 0,
        "detached-ab": 0,
    }
    assert away.call_count == 2
    with Session(engine) as session:
        assert sorted(session.scalars(select(BeatAiBadge.discord_id))) == ["7", "8"]
    texts = [call.request.read().decode() for call in posts.calls]
    assert len(texts) == 2
    assert any("Speedy beat the AI on Comet Courier: 0:50.00 against the AI's 1:00.00" in text for text in texts)
    assert any("An anonymous player beat the AI" in text for text in texts)
    assert all("<@" not in text for text in texts)
