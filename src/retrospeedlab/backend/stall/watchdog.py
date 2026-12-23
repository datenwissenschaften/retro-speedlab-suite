import asyncio
from datetime import datetime

from loguru import logger
from sqlalchemy.orm import Session

from ..database import engine, utc_now
from ..games.runs import latest_report
from ..live.speedrun import Speedrun
from ..live.store import SNAPSHOT, LiveStore
from .alarms import EVENTS, PROGRESSED, alarms

CHECK_SECONDS = 60
SPEEDRUN = "speedrun"
EVENTS_FIELD = "events"
PROGRESSED_FIELD = "progressed"
EXPECTED = (KeyError, ValueError, LookupError)


class StallWatch:
    def __init__(self, store: LiveStore, started: datetime) -> None:
        self.store = store
        self.started = started
        self.raised: set[str] = set()
        self.on_stream: tuple[str, datetime] | None = None

    def on_stream_since(self, game: str, now: datetime) -> datetime:
        if self.on_stream is None:
            self.on_stream = (game, self.started)
        elif self.on_stream[0] != game:
            self.on_stream = (game, now)
        return self.on_stream[1]

    def active(self, now: datetime) -> dict[str, str]:
        if SNAPSHOT not in self.store.documents:
            return {}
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
        # an outage is never posted publicly; the logged error reaches the owner in Bugsink
        for alarm in fresh:
            logger.error(alarm)


async def watch_stalls(watch: StallWatch) -> None:
    while True:
        await asyncio.sleep(CHECK_SECONDS)
        try:
            await watch.check(utc_now())
        except EXPECTED as error:
            logger.error(f"The stall watch failed: {error!r}")
