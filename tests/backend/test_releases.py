import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
import respx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine
from retrospeedlab.backend.discord.post import DISCORD_API
from retrospeedlab.backend.discord.settings import DiscordSettings
from retrospeedlab.backend.games import collection as collection_module
from retrospeedlab.backend.releases import changelog
from retrospeedlab.backend.releases import herald as release_watcher
from retrospeedlab.backend.releases.changelog import HEADLINE_CHARACTERS, headline, version_notes
from retrospeedlab.backend.releases.herald import ReleaseHerald, fresh_releases
from retrospeedlab.backend.releases.model import AnnouncedRelease, Release, release_announcement
from retrospeedlab.backend.releases.router import releases_router
from retrospeedlab.backend.tech_stack.collection import CollectionFile
from retrospeedlab.backend.tech_stack.model import CollectionGame

SETTINGS = DiscordSettings("token", "records", "lab", "clips", "news", "ideas", "111", "222")
NEWS_URL = f"{DISCORD_API}/channels/news/messages"
POST_CHARACTERS = 300
CHANGELOG = """# Changelog

## 2.0.1

- A new music take, Express Lane, is in the A/B test. Gameplay is unchanged, so every 2.0.0 run replays.

## 2.0.0

- A skilled run now takes about five minutes. Every heist gains a fourth room.
- Old recorded runs no longer replay, so the highscore board starts fresh.

## 1.0.0

- Juno the cat burglar steps one tile per beat.
"""


def game(slug: str, title: str, version: str) -> CollectionGame:
    return CollectionGame.model_validate(
        {
            "number": 1,
            "slug": slug,
            "title": title,
            "version": version,
            "released": "2026-11-14",
            "genre": "Rhythm heist",
            "pitch": f"{title} in a sentence.",
        }
    )


def shelf(*games: CollectionGame) -> None:
    collection_module.COLLECTION = CollectionFile(title="RetroSpeedLab24", games=list(games))


@pytest.fixture(autouse=True)
def changelogs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for slug in ("hushbeat", "windrung"):
        (tmp_path / slug).mkdir()
        (tmp_path / slug / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8")
    monkeypatch.setattr(changelog, "GAMES_COLLECTION", tmp_path)


def forget_releases() -> None:
    with Session(engine) as session:
        session.execute(delete(AnnouncedRelease))
        session.commit()


def test_the_notes_are_the_lines_of_that_version_only() -> None:
    assert version_notes(CHANGELOG, "1.0.0") == ["Juno the cat burglar steps one tile per beat."]
    assert version_notes(CHANGELOG, "2.0.0")[1].startswith("Old recorded runs")


def test_a_version_without_notes_is_refused() -> None:
    with pytest.raises(ValueError, match="## 3.0.0"):
        version_notes(CHANGELOG, "3.0.0")


def test_the_headline_is_the_first_whole_sentence_of_the_first_note() -> None:
    assert headline(version_notes(CHANGELOG, "2.0.0")) == "A skilled run now takes about five minutes."


def test_a_headline_too_long_to_post_whole_is_refused() -> None:
    with pytest.raises(ValueError, match="longer than"):
        headline(["word " * HEADLINE_CHARACTERS])


def test_a_patch_post_says_what_changed_and_that_the_times_still_count() -> None:
    release = Release(
        slug="comet_courier",
        title="Pip Express",
        version="2.0.5",
        pitch="Pip runs parcels.",
        notes=version_notes(CHANGELOG, "2.0.1"),
        new_game=False,
        at=datetime(2026, 12, 2, tzinfo=UTC),
    )
    post = release_announcement("news", release, "https://games.retrospeedlab.com/comet_courier/")

    assert post.title == "🆕 Pip Express 2.0.5"
    assert post.text == (
        "A new music take, Express Lane, is in the A/B test. Your times still count.\n"
        "Play: https://games.retrospeedlab.com/comet_courier/"
    )
    assert len(post.title) + len(post.text) <= POST_CHARACTERS


def test_the_release_watcher_lets_the_event_loop_return_a_pooled_connection(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    database = create_engine(f"sqlite:///{tmp_path / 'releases.db'}", pool_size=1, max_overflow=0, pool_timeout=1)
    AnnouncedRelease.__table__.create(database)
    monkeypatch.setattr(release_watcher, "engine", database)

    async def check() -> None:
        with database.connect() as held:

            async def listed() -> CollectionFile:
                asyncio.get_running_loop().call_soon(held.close)
                return CollectionFile(title="RetroSpeedLab24", games=[])

            monkeypatch.setattr(release_watcher, "collection", listed)
            await ReleaseHerald(None, "https://games.retrospeedlab.com").check()

    try:
        asyncio.run(check())
    finally:
        database.dispose()


HUSHBEAT_LINK = (
    "https://games.retrospeedlab.com/hushbeat/?utm_source=discord&utm_campaign=release&utm_content=hushbeat%3A2.0.0"
)
WINDRUNG_LINK = (
    "https://games.retrospeedlab.com/windrung/?utm_source=discord&utm_campaign=release&utm_content=windrung%3A1.0.0"
)


@respx.mock
def test_the_live_versions_are_remembered_silently_and_only_later_versions_post_once() -> None:
    forget_releases()
    posted = respx.post(NEWS_URL).mock(return_value=httpx.Response(200))
    herald = ReleaseHerald(SETTINGS, "https://games.retrospeedlab.com")

    shelf(game("hushbeat", "Hushbeat", "1.0.0"))
    asyncio.run(herald.check())
    assert posted.call_count == 0 and herald.recent == []

    shelf(game("hushbeat", "Hushbeat", "2.0.0"), game("windrung", "Windrung", "1.0.0"))
    asyncio.run(herald.check())
    asyncio.run(herald.check())

    assert posted.call_count == 2
    bump, new = (json.loads(call.request.content)["embeds"][0] for call in posted.calls)
    assert bump["title"] == "🆕 Hushbeat 2.0.0"
    assert bump["description"] == (
        f"A skilled run now takes about five minutes. The board starts fresh.\nPlay: {HUSHBEAT_LINK}"
    )
    assert bump["url"] == HUSHBEAT_LINK
    assert new["title"] == "🎮 New game: Windrung 1.0.0"
    assert new["description"] == (f"Windrung in a sentence.\nPlay it in the browser and race the AI: {WINDRUNG_LINK}")
    assert [(release.slug, release.new_game) for release in herald.recent] == [("windrung", True), ("hushbeat", False)]


@respx.mock
def test_a_failed_post_is_tried_again_on_the_next_check() -> None:
    forget_releases()
    herald = ReleaseHerald(SETTINGS, "https://games.retrospeedlab.com")
    shelf(game("hushbeat", "Hushbeat", "1.0.0"))
    asyncio.run(herald.check())
    shelf(game("hushbeat", "Hushbeat", "2.0.0"))
    posted = respx.post(NEWS_URL).mock(side_effect=[httpx.Response(403), httpx.Response(200)])

    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(herald.check())
    asyncio.run(herald.check())

    assert posted.call_count == 2 and [release.version for release in herald.recent] == ["2.0.0"]


@respx.mock
def test_a_version_another_backend_announced_meanwhile_posts_nothing() -> None:
    forget_releases()
    herald = ReleaseHerald(SETTINGS, "https://games.retrospeedlab.com")
    shelf(game("hushbeat", "Hushbeat", "1.0.0"))
    asyncio.run(herald.check())
    shelf(game("hushbeat", "Hushbeat", "2.0.0"))
    posted = respx.post(NEWS_URL).mock(return_value=httpx.Response(200))
    fresh = fresh_releases(read_games())
    with Session(engine) as session:
        session.add(AnnouncedRelease(slug="hushbeat", version="2.0.0"))
        session.commit()

    for found, new_game in fresh:
        asyncio.run(herald.announce(found, new_game))

    assert [found.version for found, _ in fresh] == ["2.0.0"]
    assert posted.call_count == 0 and herald.recent == []


def read_games() -> list[CollectionGame]:
    return collection_module.COLLECTION.games


def test_the_stream_reads_the_recent_releases() -> None:
    app = FastAPI()
    app.include_router(releases_router(ReleaseHerald(None, "https://games.retrospeedlab.com")))

    assert TestClient(app).get("/games/releases").json() == []
