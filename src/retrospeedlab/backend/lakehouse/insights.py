from datetime import datetime

from fastapi import HTTPException, status
from pydantic import BaseModel

from .lake import GAME_SUMMARY, IMPROVEMENT, Row, rows

INSIGHT_FIELDS = (
    "game",
    "title",
    "won",
    "run_seconds",
    "record_seconds",
    "levels_cleared",
    "levels",
    "saved_since_first_clear_seconds",
    "costliest_level",
    "costliest_frames",
    "costliest_share",
    "hours_searched",
    "history_points",
    "last_change_at",
    "lab_runs",
    "lab_deployed",
    "lab_minutes",
    "saved_since_yesterday_seconds",
    "computed_at",
)


class GameInsight(BaseModel):
    game: str
    title: str
    won: bool
    run_seconds: float
    record_seconds: float | None
    levels_cleared: int
    levels: int
    saved_since_first_clear_seconds: float | None
    costliest_level: str | None
    costliest_frames: int | None
    costliest_share: float | None
    hours_searched: float | None
    history_points: int | None
    last_change_at: datetime | None
    lab_runs: int
    lab_deployed: int
    lab_minutes: float
    saved_since_yesterday_seconds: float | None
    computed_at: datetime


class ImprovementPoint(BaseModel):
    hour: datetime
    seconds: float


class GameInsightDetail(GameInsight):
    improvement: list[ImprovementPoint]


class Insights(BaseModel):
    games: list[GameInsight]
    computed_at: datetime | None


def insight(row: Row) -> GameInsight:
    return GameInsight(**{field: row[field] for field in INSIGHT_FIELDS})


def insights() -> Insights:
    games = sorted((insight(row) for row in rows(GAME_SUMMARY)), key=lambda game: game.game)
    computed = max((game.computed_at for game in games), default=None)
    return Insights(games=games, computed_at=computed)


def game_insight(slug: str) -> GameInsightDetail:
    found = [row for row in rows(GAME_SUMMARY) if row["game"] == slug]
    if not found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"The gold tables hold no {slug} yet")
    curve = sorted((row for row in rows(IMPROVEMENT) if row["game"] == slug), key=lambda row: row["hour"])
    improvement = [ImprovementPoint(hour=row["hour"], seconds=row["seconds"]) for row in curve]
    return GameInsightDetail(**insight(found[0]).model_dump(), improvement=improvement)
