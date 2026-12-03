from datetime import datetime, timedelta
from pathlib import Path

from pydantic import AwareDatetime, BaseModel, ConfigDict

RAIN_KEPT = timedelta(minutes=1)
PARTIAL_SUFFIX = ".partial"


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class NamedWorker(Frozen):
    name: str
    viewer: str
    until: AwareDatetime


class Pick(Frozen):
    game: str
    title: str
    version: str
    viewer: str
    until: AwareDatetime


class Rain(Frozen):
    id: str
    at: AwareDatetime
    viewer: str
    emotes: list[str]


class Perks(Frozen):
    workers: list[NamedWorker]
    pick: Pick | None
    rains: list[Rain]


class PerkBoard:
    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self.perks = (
            Perks.model_validate_json(path.read_bytes()) if path.is_file() else Perks(workers=[], pick=None, rains=[])
        )

    def shown(self, now: datetime) -> Perks:
        return Perks(
            workers=[worker for worker in self.perks.workers if worker.until > now],
            pick=self.perks.pick if self.perks.pick is not None and self.perks.pick.until > now else None,
            rains=[rain for rain in self.perks.rains if now - rain.at < RAIN_KEPT],
        )

    def keep(self, perks: Perks) -> None:
        partial = self.path.with_name(self.path.name + PARTIAL_SUFFIX)
        partial.write_text(perks.model_dump_json(), encoding="utf-8")
        partial.replace(self.path)
        self.perks = perks
