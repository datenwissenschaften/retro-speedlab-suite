from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..alerts.checks import runner_silent
from ..alerts.gather import runner_reported_at
from ..alerts.rules import ALERTS
from ..config import VIDEO_DIR
from ..database import get_session, utc_now
from ..engagement.featured import STREAM_GAMES
from ..engagement.settings import ENGAGEMENT, EngagementSettings
from ..games.collection import collection
from ..games.runs import latest_report
from ..live.router import store as live_store
from ..upload_key import require_upload_key
from .model import PublishedSchedule, Schedule, ScheduledTurn, Show, StreamGame, StreamSchedule
from .store import ScheduleStore

SCHEDULE_FILE = "rotation/schedule.json"

router = APIRouter(prefix="/rotation", tags=["rotation"])
store = ScheduleStore(VIDEO_DIR / SCHEDULE_FILE)


def picked_on_stream(settings: EngagementSettings) -> bool:
    return settings.on(settings.surfaces[STREAM_GAMES].switch)


def show(turn: ScheduledTurn, titles: dict[str, str], picked: bool) -> Show:
    for slug in turn.games:
        if slug not in titles:
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE, f"The schedule names {slug}, no RetroSpeedLab24 game yet"
            )
    games = [StreamGame(slug=slug, title=titles[slug]) for slug in turn.games]
    planned = None if turn.best_runs or picked else games[0]
    return Show(starts_at=turn.starts_at, ends_at=turn.ends_at, best_runs=turn.best_runs, featured=planned, games=games)


def upcoming(schedule: Schedule, titles: dict[str, str], picked: bool, now: datetime) -> list[Show]:
    return [show(turn, titles, picked) for turn in schedule.turns if turn.ends_at > now]


def current_turns(now: datetime) -> list[ScheduledTurn]:
    if store.published is None:
        return []
    return [turn for turn in store.published.schedule.turns if turn.starts_at <= now < turn.ends_at]


def searched_games(now: datetime) -> list[str]:
    return [slug for turn in current_turns(now) for slug in turn.games]


@router.put("", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_upload_key)])
def publish_schedule(schedule: Schedule) -> None:
    store.keep(PublishedSchedule(published_at=utc_now(), schedule=schedule))


@router.get("")
async def read_schedule(session: Annotated[Session, Depends(get_session)]) -> StreamSchedule:
    if store.published is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "The runner has not published its schedule yet")
    now = utc_now()
    # Without a live report yet, publishing the schedule is the runner's last sign of life.
    reported_at = latest_report(session, runner_reported_at(live_store, store.published.published_at))
    paused = bool(runner_silent(ALERTS.rules.runner_silent, reported_at, now))
    if paused:
        return StreamSchedule(published_at=store.published.published_at, paused=True, shows=[])
    titles = {game.slug: game.title for game in (await collection()).games}
    shows = upcoming(store.published.schedule, titles, picked_on_stream(ENGAGEMENT), now)
    return StreamSchedule(published_at=store.published.published_at, paused=False, shows=shows)
