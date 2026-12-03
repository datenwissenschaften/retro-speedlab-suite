import asyncio
from datetime import datetime

import httpx
from loguru import logger
from sqlalchemy.orm import Session

from ..database import engine, utc_now
from ..discord.post import post
from ..discord.settings import DiscordSettings
from ..discord.writer import one_line, written
from ..games.runs import latest_report
from ..live.speedrun import Speedrun
from ..live.store import SNAPSHOT, LiveStore
from ..narration.line import writing_limit
from .alarms import EVENTS, PROGRESSED, Alarm, alarms, silence_alarms

CHECK_SECONDS = 60
SPEEDRUN = "speedrun"
EVENTS_FIELD = "events"
PROGRESSED_FIELD = "progressed"
EXPECTED = (httpx.HTTPError, KeyError, ValueError, LookupError)
ALERT_LIMIT = 300
SYSTEM = f"""You write an alert for the lab channel of the RetroSpeedLab Discord server, where viewers follow an AI \
that speedruns 8-bit games designed by an AI. Read the facts and write one or two short, clear sentences on one \
line, at most {writing_limit(ALERT_LIMIT)} characters, that tell viewers what is wrong with the search right now.
Rules:
- Use only the facts. Never invent anything; copy every number exactly as the facts write it.
- Plain, calm words. No hype, no jokes, no exclamation marks.
- Plain text only: no markdown, quotes, hashtags, links or emojis.
- Reply with the alert only."""


class StallWatch:
    def __init__(
        self, store: LiveStore, discord: DiscordSettings | None, openrouter: dict[str, str] | None, started: datetime
    ) -> None:
        self.store = store
        self.discord = discord
        self.openrouter = openrouter
        self.started = started
        self.raised: set[str] = set()
        self.on_stream: tuple[str, datetime] | None = None

    def on_stream_since(self, game: str, now: datetime) -> datetime:
        if self.on_stream is None:
            self.on_stream = (game, self.started)
        elif self.on_stream[0] != game:
            self.on_stream = (game, now)
        return self.on_stream[1]

    def active(self, now: datetime) -> dict[str, Alarm]:
        if SNAPSHOT not in self.store.documents:
            return silence_alarms(now - self.started)
        snapshot = self.store.metadata()
        if SPEEDRUN not in snapshot:
            return {}
        metadata = snapshot[SPEEDRUN]
        published = PROGRESSED.validate_python(metadata[PROGRESSED_FIELD]) if PROGRESSED_FIELD in metadata else None
        events = EVENTS.validate_python(metadata[EVENTS_FIELD])
        run = Speedrun.model_validate(metadata)
        with Session(engine) as session:
            reported = latest_report(session, run.updated_at)
        return alarms(run, reported, published, events, self.on_stream_since(run.game.id, now), now)

    async def check(self, now: datetime) -> None:
        active = await asyncio.to_thread(self.active, now)
        fresh = [alarm for name, alarm in active.items() if name not in self.raised]
        self.raised = set(active)
        for alarm in fresh:
            logger.error(alarm.text)
            if self.discord is not None:
                check = one_line(alarm.facts, ALERT_LIMIT)
                text = await written(self.openrouter, SYSTEM, alarm.facts, check, alarm.text)
                body = {"content": f"⚠️ {text}", "allowed_mentions": {"parse": []}}
                await post(self.discord.token, self.discord.lab_channel, body)


async def watch_stalls(watch: StallWatch) -> None:
    while True:
        await asyncio.sleep(CHECK_SECONDS)
        try:
            await watch.check(utc_now())
        except EXPECTED as error:
            logger.error(f"The stall watch failed: {error!r}")
