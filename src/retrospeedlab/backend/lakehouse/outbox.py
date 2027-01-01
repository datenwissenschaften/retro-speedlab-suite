import asyncio
import json
from datetime import datetime, timedelta
from hashlib import sha256
from typing import Any

from loguru import logger
from sqlalchemy import JSON, String, delete, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Mapped, Session, mapped_column

from retrospeedlab import topics

from ..database import Base, as_utc, engine, utc_now

RUNS_LIVE = topics.RUNS_LIVE
RUNS_SNAPSHOTS = topics.RUNS_SNAPSHOTS
LAB_RUNS = topics.LAB_RUNS
LAB_REPORTS = topics.LAB_REPORTS
HIGHSCORES = topics.HIGHSCORES
LEVEL_RUNS = topics.LEVEL_RUNS
HOST_METRICS = topics.HOST_METRICS
DONATIONS = topics.DONATIONS
UNCHANGED_FOR = timedelta(minutes=1)
KEPT_FOR = timedelta(days=3)
# an id is taken at insert but seen at commit, so a younger event may still get a smaller id than one already read
SETTLED_FOR = timedelta(seconds=10)
PRUNE_EVERY_SECONDS = 60 * 60
VOLATILE = "updated_at"


class LakeEvent(Base):
    __tablename__ = "lake_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    topic: Mapped[str] = mapped_column(String(64))
    key: Mapped[str] = mapped_column(String(300))
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)


def publish(session: Session, topic: str, key: str, payload: dict[str, Any]) -> None:
    session.add(LakeEvent(topic=topic, key=key, payload=payload))


def digest(run: dict[str, Any]) -> str:
    steady = {field: value for field, value in run.items() if field != VOLATILE}
    return sha256(json.dumps(steady, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


class RunOutbox:
    def __init__(self) -> None:
        self.sent: dict[tuple[str, str], tuple[str, datetime]] = {}

    def publish(self, session: Session, topic: str, game: str, run: dict[str, Any]) -> None:
        now = utc_now()
        fingerprint = digest(run)
        if (topic, game) in self.sent:
            last, at = self.sent[(topic, game)]
            if last == fingerprint and now - at < UNCHANGED_FOR:
                return
        publish(session, topic, game, run)
        self.sent[(topic, game)] = (fingerprint, now)


class RelayPolls:
    def __init__(self, started: datetime) -> None:
        self.after: int | None = None
        self.at = started

    def polled(self, after: int, at: datetime) -> None:
        self.after, self.at = after, at

    def waiting(self, session: Session) -> tuple[int, datetime | None]:
        if self.after is None:
            return 0, None
        pending = select(func.count(LakeEvent.id), func.min(LakeEvent.created)).where(
            LakeEvent.id > self.after, LakeEvent.created >= utc_now() - KEPT_FOR
        )
        count, oldest = session.execute(pending).one()
        return count, oldest


def oldest_after(session: Session, topic: str, moment: datetime) -> datetime | None:
    oldest = session.scalar(
        select(func.min(LakeEvent.created)).where(
            LakeEvent.topic == topic, LakeEvent.created > moment, LakeEvent.created >= utc_now() - KEPT_FOR
        )
    )
    return None if oldest is None else as_utc(oldest)


def events_after(session: Session, after: int, limit: int) -> list[LakeEvent]:
    now = utc_now()
    page = (
        select(LakeEvent)
        .where(LakeEvent.id > after, LakeEvent.created >= now - KEPT_FOR, LakeEvent.created <= now - SETTLED_FOR)
        .order_by(LakeEvent.id)
        .limit(limit)
    )
    return list(session.scalars(page))


def prune_expired_events() -> None:
    with Session(engine) as session:
        session.execute(delete(LakeEvent).where(LakeEvent.created < utc_now() - KEPT_FOR))
        session.commit()


async def prune_events_regularly() -> None:
    while True:
        try:
            await asyncio.to_thread(prune_expired_events)
        except SQLAlchemyError as error:
            logger.error(f"Lakehouse: old events could not be deleted: {error!r}")
        await asyncio.sleep(PRUNE_EVERY_SECONDS)


runs = RunOutbox()
relay_polls = RelayPolls(utc_now())
