from datetime import datetime

from pydantic import BaseModel

from .lake import HUMAN_DROPOFF, rows

ENOUGH_RUNS = 20


class DropoffLevel(BaseModel):
    level_index: int
    level: str | None
    reached: int
    ended: int
    ended_share: float
    human_median_frames: int | None
    ai_frames: int | None
    humans: int


class HumanDropoff(BaseModel):
    game: str
    runs: int
    won: int
    enough: bool
    since: datetime | None
    levels: list[DropoffLevel]


def human_dropoff(game: str) -> HumanDropoff:
    found = sorted((row for row in rows(HUMAN_DROPOFF) if row["game"] == game), key=lambda row: row["level_index"])
    if not found:
        return HumanDropoff(game=game, runs=0, won=0, enough=False, since=None, levels=[])
    fields = DropoffLevel.model_fields
    runs = found[0]["runs"]
    return HumanDropoff(
        game=game,
        runs=runs,
        won=found[0]["won"],
        enough=runs >= ENOUGH_RUNS,
        since=found[0]["since"],
        levels=[DropoffLevel(**{name: row[name] for name in fields}) for row in found],
    )
