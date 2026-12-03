from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, PositiveInt, StringConstraints

from .readings import CrashLoop

GameSlug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_]{1,100}$")]


class CrashLoopReport(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    game: GameSlug
    stops: PositiveInt
    exit_code: int


class CrashLoops:
    def __init__(self) -> None:
        self.latest: dict[str, CrashLoop] = {}

    def report(self, report: CrashLoopReport, at: datetime) -> None:
        self.latest[report.game] = CrashLoop(report.game, report.stops, report.exit_code, at)

    def reported(self) -> list[CrashLoop]:
        return list(self.latest.values())


crash_loops = CrashLoops()
