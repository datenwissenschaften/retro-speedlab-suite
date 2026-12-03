from datetime import date, datetime

from pydantic import BaseModel

from ..lakehouse.platform import SourceNumber


class GameListing(BaseModel):
    number: int
    slug: str
    title: str
    version: str
    genre: str
    pitch: str


class CollectionGame(GameListing):
    released: date


class LabAnalytics(BaseModel):
    games: int
    lab_runs: int
    lab_runs_this_week: int
    started_at: datetime | None
    latest_lab_run_at: datetime | None


class BackendAnalytics(BaseModel):
    up_since: datetime
    requests: int
    median_response_ms: float | None
    live_updates: int
    movie_parts: int


class MaintainerAnalytics(BaseModel):
    runs: int
    runs_this_week: int
    pull_requests: int
    resolved_issues: int
    latest_run_at: datetime | None


class TechStack(BaseModel):
    module: str
    numbers: list[SourceNumber]
    backend: BackendAnalytics
    lab: LabAnalytics
    maintainer: MaintainerAnalytics
