from datetime import datetime

from pydantic import BaseModel

from ..live.speedrun import Speedrun
from ..tech_stack.model import CollectionGame


class RunSummary(BaseModel):
    won: bool
    seconds: float
    levels_cleared: int
    levels: int
    updated_at: datetime


class GameSpeedrun(Speedrun):
    run_video: str | None
    movie_video: str | None
    story_video: str | None


class GameEntry(CollectionGame):
    searching: bool
    live: bool
    run: RunSummary | None


def run_summary(speedrun: Speedrun) -> RunSummary:
    levels = {level.name for level in speedrun.levels}
    return RunSummary(
        won=speedrun.won,
        seconds=speedrun.seconds,
        levels_cleared=sum(split.level in levels for split in speedrun.splits),
        levels=len(speedrun.levels),
        updated_at=speedrun.updated_at,
    )
