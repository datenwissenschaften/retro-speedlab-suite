from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

import httpx

from retrospeedlab.lake.sources.http import get_json
from retrospeedlab.lake.sources.plays import per_game
from retrospeedlab.lake.sources.record import SourceRecord
from retrospeedlab.lake.sources.settings import UmamiSettings
from retrospeedlab.lake.sources.umami import GAMES_WEBSITE, milliseconds, signed_in

ENDED = "campaign-ended"
WON = "campaign-won"
LEVEL = "level"
CONTAINS = "c."


@dataclass(frozen=True, slots=True)
class GameDropoff:
    game: str
    ended: dict[str, int]
    won: int
    since: str

    @property
    def record(self) -> SourceRecord:
        return SourceRecord(self.game, asdict(self))


def ended_levels(session: httpx.Client, website: str, game: str, window: dict[str, Any]) -> dict[str, int]:
    query = {**window, "event": ENDED, "propertyName": LEVEL, "path": f"{CONTAINS}/{game}/"}
    values = get_json(session, f"/websites/{website}/event-data/values", query)
    return {value["value"]: int(value["total"]) for value in values}


def umami_dropoff(settings: UmamiSettings, now: datetime) -> list[GameDropoff]:
    window = {"startAt": milliseconds(settings.dropoff_since), "endAt": milliseconds(now)}
    since = settings.dropoff_since.isoformat()
    with signed_in(settings) as session:
        ended = per_game(session, GAMES_WEBSITE, ENDED, window)
        won = per_game(session, GAMES_WEBSITE, WON, window)
        levels = {game: ended_levels(session, GAMES_WEBSITE, game, window) for game in ended}
    return [
        GameDropoff(game, levels[game] if game in levels else {}, won[game] if game in won else 0, since)
        for game in sorted(set(ended) | set(won))
    ]
