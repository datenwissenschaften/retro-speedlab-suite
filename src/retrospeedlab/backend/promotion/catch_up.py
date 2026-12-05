from datetime import datetime, timedelta
from pathlib import Path

from loguru import logger
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ..database import engine
from .drafts import FAILED, OWED, WAITING, PromotionDraft, PromotionRedraft, has_room
from .event import RECORD, PromotionEvent
from .facts import record_footage
from .settings import YOUTUBE
from .shorts import shows_record

CATCH_UP_SECONDS = 600
OWED_FOR = timedelta(days=3)
NEVER_SHOWN = "The level video never showed the record"


def give_up(session: Session, now: datetime) -> None:
    session.execute(
        update(PromotionDraft)
        .where(PromotionDraft.status == WAITING, PromotionDraft.created <= now - OWED_FOR)
        .values(status=FAILED, error=NEVER_SHOWN)
    )


def owed(session: Session, now: datetime) -> list[PromotionDraft]:
    redrafted = select(PromotionRedraft.event)
    return list(
        session.scalars(
            select(PromotionDraft)
            .where(
                PromotionDraft.channel == YOUTUBE,
                PromotionDraft.kind == RECORD,
                PromotionDraft.status.in_(OWED),
                PromotionDraft.created > now - OWED_FOR,
                PromotionDraft.event.not_in(redrafted),
            )
            .order_by(PromotionDraft.id.desc())
        )
    )


def owed_event(games: Path, versions: dict[str, str], draft: PromotionDraft) -> PromotionEvent | None:
    if draft.game not in versions:
        return None
    footage = record_footage(games, versions[draft.game], draft.event, draft.facts)
    if not shows_record(footage):
        return None
    return PromotionEvent(draft.event, draft.kind, draft.game, draft.facts, draft.link, footage)


def owed_short(games: Path, versions: dict[str, str], now: datetime) -> PromotionEvent | None:
    with Session(engine) as session:
        give_up(session, now)
        session.commit()
        if not has_room(session, YOUTUBE, RECORD, now):
            return None
        for draft in owed(session, now):
            event = owed_event(games, versions, draft)
            if event is None:
                continue
            session.add(PromotionRedraft(event=event.key))
            session.commit()
            logger.info(f"Promotion: draft {draft.id} of {event.key} gets its Short drafted again")
            return event
    return None
