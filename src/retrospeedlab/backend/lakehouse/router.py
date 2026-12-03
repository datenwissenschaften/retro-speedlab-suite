from datetime import datetime
from typing import Annotated, Any

from cachetools import TTLCache
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_session, utc_now
from ..engagement.settings import ENGAGEMENT
from ..games.collection import KnownGame
from ..games.runs import GameRun
from ..highscores.model import Highscore
from ..kofi.payment import Donation
from ..lab_runs.model import LabRun
from ..reports.model import Report
from ..upload_key import require_upload_key
from .allocation import BanditComparison, SearchAllocation, bandit_comparison, search_allocation
from .dropoff import HumanDropoff, human_dropoff
from .engagement import EngagementOverview, engagement_overview
from .experiments import LabExperiment, lab_experiments
from .insights import GameInsightDetail, Insights, game_insight, insights
from .lab_traces import (
    LabTraces,
    PromotionDimension,
    PromotionVariant,
    lab_traces,
    promotion_dimensions,
    promotion_variants,
)
from .live import LivePulse, live_pulse
from .mining import HumansVsAi, Mining, Verification, humans_vs_ai, mining, verification
from .outbox import DONATIONS, HIGHSCORES, LAB_REPORTS, LAB_RUNS, RUNS_SNAPSHOTS, events_after, publish, relay_polls
from .payloads import donation_payload, highscore_payload, lab_run_key, lab_run_payload, report_key, report_payload
from .platform import Platform, platform
from .supporters import Supporters, supporters
from .training import SearchTurns, Training, search_turns, training

MAX_EVENTS = 1000
PLATFORM_SECONDS = 30
PLATFORM = "platform"
platform_cache: TTLCache[str, Platform] = TTLCache(maxsize=1, ttl=PLATFORM_SECONDS)

router = APIRouter(prefix="/lakehouse", tags=["lakehouse"])
SessionDependency = Annotated[Session, Depends(get_session)]
UploadKey = [Depends(require_upload_key)]


class OutboxEvent(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    topic: str
    key: str
    at: datetime
    payload: dict[str, Any]


class OutboxPage(BaseModel):
    events: list[OutboxEvent]


class Backfill(BaseModel):
    events: int


@router.get("/events", dependencies=UploadKey)
def read_events(
    after: Annotated[int, Query(ge=0)], limit: Annotated[int, Query(ge=1, le=MAX_EVENTS)], session: SessionDependency
) -> OutboxPage:
    events = events_after(session, after, limit)
    relay_polls.polled(after, utc_now())
    return OutboxPage(
        events=[
            OutboxEvent(id=event.id, topic=event.topic, key=event.key, at=event.created, payload=event.payload)
            for event in events
        ]
    )


@router.post("/backfill", status_code=status.HTTP_202_ACCEPTED, dependencies=UploadKey)
def backfill(session: SessionDependency) -> Backfill:
    games = list(session.scalars(select(GameRun)))
    lab_runs = list(session.scalars(select(LabRun)))
    reports = list(session.scalars(select(Report)))
    highscores = list(session.scalars(select(Highscore)))
    donations = list(session.scalars(select(Donation)))
    for run in games:
        publish(session, RUNS_SNAPSHOTS, run.game, run.reported)
    for lab_run in lab_runs:
        publish(session, LAB_RUNS, lab_run_key(lab_run), lab_run_payload(lab_run))
    for report in reports:
        publish(session, LAB_REPORTS, report_key(report), report_payload(report))
    for highscore in highscores:
        publish(session, HIGHSCORES, str(highscore.id), highscore_payload(highscore))
    for donation in donations:
        publish(session, DONATIONS, donation.message_id, donation_payload(donation))
    session.commit()
    return Backfill(events=len(games) + len(lab_runs) + len(reports) + len(highscores) + len(donations))


@router.get("/platform")
def read_platform() -> Platform:
    if (cached := platform_cache.get(PLATFORM)) is not None:
        return cached
    found = platform()
    platform_cache[PLATFORM] = found
    return found


@router.get("/insights")
def read_insights() -> Insights:
    return insights()


@router.get("/insights/{slug}")
def read_game_insight(slug: str) -> GameInsightDetail:
    return game_insight(slug)


@router.get("/live")
def read_live_pulse() -> LivePulse:
    return live_pulse()


@router.get("/experiments")
def read_lab_experiments() -> list[LabExperiment]:
    return lab_experiments(None)


@router.get("/experiments/{slug}")
def read_game_experiments(slug: str) -> list[LabExperiment]:
    return lab_experiments(slug)


@router.get("/lab-traces")
def read_lab_traces() -> LabTraces:
    return lab_traces()


@router.get("/promotion")
def read_promotion_variants() -> list[PromotionVariant]:
    return promotion_variants()


@router.get("/promotion/dimensions")
def read_promotion_dimensions() -> list[PromotionDimension]:
    return promotion_dimensions()


@router.get("/allocation/{slug}")
def read_search_allocation(game: KnownGame) -> SearchAllocation:
    return search_allocation(game.slug)


@router.get("/bandit")
def read_bandit_comparison() -> BanditComparison | None:
    return bandit_comparison()


@router.get("/turns/{slug}")
def read_search_turns(game: KnownGame) -> SearchTurns:
    return search_turns(game.slug)


@router.get("/training/{slug}")
def read_training(game: KnownGame) -> Training:
    return training(game.slug)


@router.get("/engagement")
def read_engagement() -> EngagementOverview:
    return engagement_overview(ENGAGEMENT)


@router.get("/mining/{slug}")
def read_mining(game: KnownGame) -> Mining:
    return mining(game.slug)


@router.get("/humans/{slug}")
def read_humans(game: KnownGame) -> HumansVsAi:
    return humans_vs_ai(game.slug)


@router.get("/dropoff/{slug}")
def read_human_dropoff(game: KnownGame) -> HumanDropoff:
    return human_dropoff(game.slug)


@router.get("/verification")
def read_verification() -> list[Verification]:
    return verification()


@router.get("/supporters")
def read_supporters() -> Supporters:
    return supporters()
