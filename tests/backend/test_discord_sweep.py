import asyncio
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
import respx
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine
from retrospeedlab.backend.discord.post import DISCORD_API
from retrospeedlab.backend.discord.settings import DiscordSettings
from retrospeedlab.backend.discord.sweep import sweep, tidies
from retrospeedlab.backend.live.store import LiveStore
from retrospeedlab.backend.recap.model import RecapPost
from retrospeedlab.backend.stall.watchdog import StallWatch

from .test_stall import FOUND, publish

scenarios("features/discord_sweep.feature")

NOW = datetime(2026, 12, 23, 12, tzinfo=UTC)
SETTINGS = DiscordSettings("token", "records", "lab", "clips", "news", "ideas", "111", "222")
TWITCH_CHAT = "chat"
OWNER_CHANNEL = "owner"
CHANNELS = {
    "records": "records",
    "clips": "clips",
    "announcements": "news",
    "twitch-chat": TWITCH_CHAT,
    "owner": OWNER_CHANNEL,
}
BOT, MEMBER, OTHER_BOT = "500", "501", "502"
AUTHORS = {"the bot": (BOT, True), "pinned": (BOT, True), "a member": (MEMBER, False), "another bot": (OTHER_BOT, True)}
EMBEDS = {
    "record": "⚡ New best: Level 2 in 0:41.0",
    "recap": "📅 Today at RetroSpeedLab",
    "challenge": "🎯 Weekly challenge: Saltskid",
    "winner": "🏅 Weekly challenge winner: Ada",
    "race": "🏁 Race hour winner: Ada",
    "release": "🎮 New game: Saltskid",
}
CONTENTS = {
    "clip": "🎬 A clean jump\nhttps://clips.twitch.tv/clip",
    "live": "**StreamElements**: retrospeedlab is now live! Streaming Saltskid",
    "chat": "**viewer**: nice run",
}
MESSAGES = re.compile(r"/channels/(?P<channel>\w+)/messages$")
MESSAGE = re.compile(r"/channels/(?P<channel>\w+)/messages/(?P<message>\d+)$")


@dataclass(slots=True)
class FakeDiscord:
    channels: dict[str, list[dict]] = field(default_factory=dict)
    labels: dict[str, str] = field(default_factory=dict)
    removed: list[str] = field(default_factory=list)
    gone: set[str] = field(default_factory=set)
    limited: list[httpx.Response] = field(default_factory=list)

    def add(self, channel: str, label: str, by: str, hours: float) -> str:
        author, bot = AUTHORS[by]
        posted = NOW - timedelta(hours=hours)
        message = f"{int(posted.timestamp())}{len(self.labels):04d}"
        kind = label.split()[0]
        found = {
            "id": message,
            "author": {"id": author, "bot": bot},
            "timestamp": posted.isoformat(),
            "pinned": by == "pinned",
            "content": CONTENTS[kind] if kind in CONTENTS else "",
            "embeds": [{"title": EMBEDS[kind]}] if kind in EMBEDS else [],
        }
        if kind == "alert":
            found["thread"] = {"id": message}
        self.channels.setdefault(channel, []).append(found)
        self.labels[label] = message
        return message

    def page(self, request: httpx.Request, channel: str) -> httpx.Response:
        params = request.url.params
        newest_first = sorted(self.channels.get(channel, []), key=lambda found: int(found["id"]), reverse=True)
        older = [found for found in newest_first if "before" not in params or int(found["id"]) < int(params["before"])]
        return httpx.Response(200, json=older[: int(params["limit"])])

    def remove(self, request: httpx.Request, channel: str, message: str) -> httpx.Response:
        if self.limited:
            return self.limited.pop()
        if message in self.gone:
            return httpx.Response(404, json={"message": "Unknown Message", "code": 10008})
        self.removed.append(message)
        return httpx.Response(204)


@pytest.fixture(autouse=True)
def no_recaps() -> None:
    with Session(engine) as session:
        session.execute(delete(RecapPost))
        session.commit()


@pytest.fixture
def discord() -> Iterator[FakeDiscord]:
    fake = FakeDiscord()
    with respx.mock:
        respx.get(f"{DISCORD_API}/users/@me").mock(return_value=httpx.Response(200, json={"id": BOT}))
        respx.get(url__startswith=DISCORD_API, path__regex=MESSAGES).mock(side_effect=fake.page)
        respx.delete(url__startswith=DISCORD_API, path__regex=MESSAGE).mock(side_effect=fake.remove)
        respx.post(url__startswith=DISCORD_API).mock(return_value=httpx.Response(200))
        yield fake


@pytest.fixture
def waits(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    waited: list[float] = []

    async def sleep(seconds: float) -> None:
        waited.append(seconds)

    monkeypatch.setattr(asyncio, "sleep", sleep)
    return waited


def named(posts: str) -> list[str]:
    return [post.strip() for post in re.split(r",| and ", posts)]


@given(parsers.parse("these posts in #{channel}"))
def posts_in(discord: FakeDiscord, channel: str, datatable: list[list[str]]) -> None:
    for label, by, hours in datatable[1:]:
        discord.add(CHANNELS[channel], label, by, float(hours))


@given(parsers.parse("the bot relayed {lines:d} chat lines {hours:d} hours ago"))
def relayed(discord: FakeDiscord, lines: int, hours: int) -> None:
    for line in range(lines):
        discord.add(TWITCH_CHAT, f"chat {line}", "the bot", hours - line / lines)


def recorded(discord: FakeDiscord, recaps: list[str], measured: datetime | None) -> None:
    with Session(engine) as session:
        for recap in recaps:
            posted = next(m for m in discord.channels[CHANNELS["announcements"]] if m["id"] == discord.labels[recap])
            session.add(
                RecapPost(
                    channel=CHANNELS["announcements"],
                    message=discord.labels[recap],
                    posted=datetime.fromisoformat(posted["timestamp"]),
                    hour=0,
                    sections=[],
                    form="plain",
                    emoji="none",
                    facts="",
                    text="",
                    measured=measured,
                )
            )
        session.commit()


@given(parsers.parse("the reactions to {recaps} were counted"))
def counted(discord: FakeDiscord, recaps: str) -> None:
    recorded(discord, named(recaps), NOW)


@given(parsers.parse("the reactions to {recaps} are not counted yet"))
def not_counted(discord: FakeDiscord, recaps: str) -> None:
    recorded(discord, named(recaps), None)


@given(parsers.parse("{post} is gone from Discord already"))
def gone(discord: FakeDiscord, post: str) -> None:
    discord.gone.add(discord.labels[post])


@given(parsers.parse("Discord asks the bot to wait {seconds:d} seconds before its first removal"))
def rate_limited(discord: FakeDiscord, seconds: int) -> None:
    body = {"message": "You are being rate limited.", "retry_after": seconds, "global": False}
    discord.limited.append(httpx.Response(429, headers={"Retry-After": str(seconds)}, json=body))


@when("the sweep runs")
def sweep_runs(discord: FakeDiscord, waits: list[float]) -> None:
    asyncio.run(sweep(SETTINGS.token, tidies(SETTINGS, TWITCH_CHAT, OWNER_CHANNEL), NOW))


@then(parsers.parse("the bot removed {posts}"))
def removed(discord: FakeDiscord, posts: str) -> None:
    expected = [] if posts == "nothing" else [discord.labels[post] for post in named(posts)]
    assert sorted(discord.removed) == sorted(expected)


@then(parsers.parse("it waited {seconds:d} seconds"))
def waited(waits: list[float], seconds: int) -> None:
    assert waits == [seconds]


@given(parsers.parse("the search has found nothing new for {hours:d} hours"), target_fixture="stalled")
def stalled(tmp_path: Path, hours: int) -> tuple[LiveStore, datetime]:
    store, now = LiveStore(tmp_path), FOUND + timedelta(hours=hours)
    publish(store, FOUND, now)
    return store, now


@when("the stall watch checks")
def stall_watch_checks(discord: FakeDiscord, stalled: tuple[LiveStore, datetime], errors: list[str]) -> None:
    store, now = stalled
    asyncio.run(StallWatch(store, FOUND).check(now))


@then(parsers.parse('Bugsink gets "{text}"'))
def bugsink_gets(errors: list[str], text: str) -> None:
    # the backend's loguru integration sends every logged error to Bugsink
    assert errors == [text]


@then("nothing is posted on Discord")
def nothing_posted(discord: FakeDiscord) -> None:
    assert not respx.calls
