import asyncio
import gzip
import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

import httpx
import pytest
import respx
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine
from retrospeedlab.backend.discord.post import DISCORD_API
from retrospeedlab.backend.engagement.next_variant import NextVariant
from retrospeedlab.backend.highscores.model import Highscore
from retrospeedlab.backend.live.store import SNAPSHOT, LiveStore
from retrospeedlab.backend.narration.openrouter import COMPLETIONS_URL
from retrospeedlab.backend.recap import poster
from retrospeedlab.backend.recap.learner import BULLETS, EMOJI, PLAIN, STORY, Variant
from retrospeedlab.backend.recap.model import RecapPost
from retrospeedlab.backend.recap.poster import post_recap
from retrospeedlab.backend.recap.reactions import measure_due
from tests.backend.test_discord import SETTINGS

from .moments import IDLE, speedrun_metadata

AT = datetime(2026, 11, 5, 20, 0, tzinfo=UTC)
OPENROUTER = {"api_key": "key", "model": "anthropic/claude-haiku-5.5"}
LEVEL = {"at": "2026-11-05T09:00:00+00:00", "kind": "level", "text": "Level 2 beaten in 1:30.0"}
HISTORY = [{"at": "2026-11-04T18:00:00+00:00", "seconds": 100.0}, {"at": "2026-11-05T09:00:00+00:00", "seconds": 96.8}]
CHANNEL = f"{DISCORD_API}/channels/news/messages"
MESSAGE = "555"


@pytest.fixture(autouse=True)
def nothing_stored(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    with Session(engine) as session:
        session.execute(delete(RecapPost))
        session.execute(delete(Highscore))
        session.commit()
    said: list[str] = []

    async def say(line: str) -> None:
        said.append(line)

    monkeypatch.setattr(poster, "say", say)
    monkeypatch.setattr(poster, "summaries", lambda _: [])
    monkeypatch.setattr(poster, "chosen_variant", lambda _, kinds, __: Variant(tuple(kinds), BULLETS, PLAIN))
    monkeypatch.setattr(poster, "next_variant", answered(None))
    return said


def answered(content: str | None) -> Callable[..., NextVariant]:
    return lambda _, campaign, __: NextVariant(campaign=campaign, content=content, reason="scored")


def live_store(tmp_path: Path, milestones: list[dict], history: list[dict]) -> LiveStore:
    run = speedrun_metadata(4, 96.8, None, IDLE)["speedrun"]
    metadata = {"speedrun": {**run, "milestones": milestones, "history": history}}
    store = LiveStore(tmp_path)
    store.save_document(SNAPSHOT, gzip.compress(json.dumps({"metadata": metadata}).encode()))
    return store


def completed(text: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": text}}]})


def embed(route: respx.Route) -> dict:
    return json.loads(route.calls[0].request.content)["embeds"][0]


def stored() -> list[RecapPost]:
    with Session(engine) as session:
        return list(session.scalars(select(RecapPost)))


@respx.mock
def test_the_model_writes_the_recap_from_the_facts_and_the_post_is_kept_for_learning(
    tmp_path: Path, nothing_stored: list[str]
) -> None:
    written = "Pixel Pilgrim falls: Level 2 beaten in 1:30.0\nThe proven run got 3.20 s faster than yesterday"
    completion = respx.post(COMPLETIONS_URL).mock(return_value=completed(written))
    posted = respx.post(CHANNEL).mock(return_value=httpx.Response(200, json={"id": MESSAGE}))

    asyncio.run(post_recap(live_store(tmp_path, [LEVEL], HISTORY), SETTINGS, OPENROUTER, AT))

    assert "- Pixel Pilgrim: Level 2 beaten in 1:30.0" in completion.calls[0].request.content.decode()
    assert embed(posted) == {
        "title": "Today at RetroSpeedLab",
        "description": "\n".join(f"• {line}" for line in written.splitlines()),
        "url": "https://www.retrospeedlab.com/progress?utm_source=discord&utm_campaign=recap&utm_content=bullets-plain-level-run",
        "color": 0xE6B85C,
    }
    assert nothing_stored == [
        "📅 Today: Pixel Pilgrim: Level 2 beaten in 1:30.0 · Pixel Pilgrim: the proven run got 3.20 s faster "
        "than yesterday. More: https://www.retrospeedlab.com/progress"
        "?utm_source=twitch&utm_campaign=recap&utm_content=bullets-plain-level-run"
    ]
    [kept] = stored()
    assert (kept.message, kept.hour, kept.sections, kept.form, kept.emoji) == (
        MESSAGE,
        20,
        ["level", "run"],
        BULLETS,
        PLAIN,
    )
    assert kept.score is None


@respx.mock
def test_a_recap_the_model_gets_wrong_twice_goes_out_from_the_template(tmp_path: Path) -> None:
    respx.post(COMPLETIONS_URL).mock(return_value=completed("Level 2 fell in 1:29.0\nA great day"))
    posted = respx.post(CHANNEL).mock(return_value=httpx.Response(200, json={"id": MESSAGE}))

    asyncio.run(post_recap(live_store(tmp_path, [LEVEL], HISTORY), SETTINGS, OPENROUTER, AT))

    assert embed(posted)["description"] == (
        "• Pixel Pilgrim: Level 2 beaten in 1:30.0\n• Pixel Pilgrim: the proven run got 3.20 s faster than yesterday"
    )


@respx.mock
def test_the_recap_posts_the_variant_the_lake_scored_for_its_topic(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(poster, "next_variant", answered("story-emoji-level"))
    respx.post(COMPLETIONS_URL).mock(return_value=completed("Pixel Pilgrim: Level 2 beaten in 1:30.0"))
    posted = respx.post(CHANNEL).mock(return_value=httpx.Response(200, json={"id": MESSAGE}))

    asyncio.run(post_recap(live_store(tmp_path, [LEVEL], HISTORY), SETTINGS, OPENROUTER, AT))

    assert embed(posted)["url"].endswith("utm_campaign=recap&utm_content=story-emoji-level")
    [kept] = stored()
    assert (kept.sections, kept.form, kept.emoji) == (["level"], STORY, EMOJI)


@respx.mock
def test_a_scored_variant_with_a_section_today_lacks_leaves_the_pick_to_the_recap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(poster, "next_variant", answered("story-emoji-humans"))
    respx.post(COMPLETIONS_URL).mock(return_value=completed("Level 2 fell in 1:29.0"))
    posted = respx.post(CHANNEL).mock(return_value=httpx.Response(200, json={"id": MESSAGE}))

    asyncio.run(post_recap(live_store(tmp_path, [LEVEL], HISTORY), SETTINGS, OPENROUTER, AT))

    assert embed(posted)["url"].endswith("utm_content=bullets-plain-level-run")


@respx.mock
def test_a_day_with_nothing_new_is_skipped(tmp_path: Path, nothing_stored: list[str]) -> None:
    posted = respx.post(CHANNEL).mock(return_value=httpx.Response(200, json={"id": MESSAGE}))

    asyncio.run(post_recap(live_store(tmp_path, [], HISTORY[:1]), SETTINGS, None, AT))

    assert not posted.called and nothing_stored == [] and stored() == []


def recap(posted: datetime) -> RecapPost:
    return RecapPost(
        channel="news",
        message=MESSAGE,
        posted=posted,
        hour=posted.hour,
        sections=["level"],
        form=BULLETS,
        emoji=PLAIN,
        facts="Pixel Pilgrim: Level 2 beaten in 1:30.0",
        text="• Pixel Pilgrim: Level 2 beaten in 1:30.0",
    )


@respx.mock
def test_a_day_later_the_recap_is_scored_by_the_people_who_reacted_and_replied() -> None:
    with Session(engine) as session:
        session.add_all(
            [recap(AT - timedelta(hours=25)), recap(AT - timedelta(hours=2)), recap(AT - timedelta(days=8))]
        )
        session.commit()
    message = {
        "id": MESSAGE,
        "reactions": [
            {"count": 3, "emoji": {"id": None, "name": "🔥"}},
            {"count": 1, "emoji": {"id": "77", "name": "pog"}},
        ],
        "thread": {"id": MESSAGE, "message_count": 2},
    }
    respx.get(f"{CHANNEL}/{MESSAGE}").mock(return_value=httpx.Response(200, json=message))
    fire = [{"id": "1"}, {"id": "2"}, {"id": "9", "bot": True}]
    respx.get(f"{CHANNEL}/{MESSAGE}/reactions/{quote('🔥')}").mock(return_value=httpx.Response(200, json=fire))
    respx.get(f"{CHANNEL}/{MESSAGE}/reactions/{quote('pog:77')}").mock(
        return_value=httpx.Response(200, json=[{"id": "2"}])
    )
    later = [{"id": "600", "message_reference": {"message_id": MESSAGE}}, {"id": "601"}]
    respx.get(CHANNEL, params={"after": MESSAGE, "limit": "100"}).mock(return_value=httpx.Response(200, json=later))

    asyncio.run(measure_due("token", AT))

    scores = sorted(
        (post.score, post.reactors, post.replies, post.emojis) for post in stored() if post.score is not None
    )
    assert scores == [(5, 2, 3, {"🔥": 3, "pog:77": 1})]
    assert sum(post.measured is None for post in stored()) == 2
