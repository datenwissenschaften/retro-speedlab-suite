from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from loguru import logger
from sqlalchemy import String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from ..database import Base, engine
from ..engagement.assignment import period_of
from ..engagement.featured import STREAM_GAMES, featured
from ..engagement.settings import EngagementSettings
from ..live.speedrun import Speedrun
from .drafts import DAY, PromotionDraft, taken_today
from .event import PromotionEvent
from .facts import spotlight_event
from .settings import YOUTUBE
from .shorts import shows_record

KEY_SEPARATOR = ":"


class SpotlitLevel(Base):
    __tablename__ = "promotion_spotlights"

    id: Mapped[int] = mapped_column(primary_key=True)
    event: Mapped[str] = mapped_column(String(200), unique=True)


def level_of(key: str) -> str:
    return key.split(KEY_SEPARATOR, 1)[1]


def quiet(session: Session, now: datetime) -> bool:
    spotlit = select(SpotlitLevel.id).where(SpotlitLevel.created > now - DAY)
    return taken_today(session, YOUTUBE, now) == 0 and session.scalars(spotlit).first() is None


def unshown(session: Session, events: list[PromotionEvent]) -> list[PromotionEvent]:
    drafted = select(PromotionDraft.event).where(PromotionDraft.channel == YOUTUBE)
    seen = {level_of(key) for key in [*session.scalars(drafted), *session.scalars(select(SpotlitLevel.event))]}
    return [event for event in events if level_of(event.key) not in seen]


def level_events(runs: dict[str, Speedrun], games: Path, page: Callable[[str], str]) -> list[PromotionEvent]:
    return [
        spotlight_event(run, number, games, page(slug))
        for slug, run in sorted(runs.items())
        for number, level in enumerate(run.levels, start=1)
        if level.name in {split.level for split in run.splits}
    ]


def featured_first(events: list[PromotionEvent], engagement: EngagementSettings, now: datetime) -> list[PromotionEvent]:
    games = sorted({str(event.game) for event in events})
    picked = featured(engagement, STREAM_GAMES, games, period_of(now), now).featured
    return sorted(events, key=lambda event: event.game != picked)


def spotlight_short(
    runs: dict[str, Speedrun],
    games: Path,
    page: Callable[[str], str],
    engagement: EngagementSettings,
    now: datetime,
) -> PromotionEvent | None:
    with Session(engine) as session:
        if not quiet(session, now):
            return None
        events = [
            event
            for event in unshown(session, level_events(runs, games, page))
            if event.footage is not None and event.footage.video.is_file()
        ]
        if not events:
            return None
        for event in featured_first(events, engagement, now):
            # Tried once, so a Short that fails is never paid for again on every look.
            session.add(SpotlitLevel(event=event.key))
            session.commit()
            if event.footage is not None and shows_record(event.footage):
                logger.info(f"Promotion: {event.key} gets a spotlight Short on a day without records")
                return event
    return None
