from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta

import httpx

from retrospeedlab.lake.sources.http import client, get_json, sent
from retrospeedlab.lake.sources.number import Number
from retrospeedlab.lake.sources.record import SourceRecord
from retrospeedlab.lake.sources.settings import UmamiSettings

WEEK = timedelta(days=7)
DAY = timedelta(days=1)
# today so far and yesterday, which the first run after midnight completes
DAYS = 2
WINDOW = "last 7 days"
GAMES_WINDOW = "games.retrospeedlab.com, last 7 days"
MILLISECONDS = 1000
STARTED = "-started"
WON = "campaign-won"
GAMES_WEBSITE = "5a373581-adde-48eb-a9d1-dd4955f108a7"
ITCH_WEBSITE = "9f79bbcd-8016-43c5-958a-589d149354b5"


def milliseconds(moment: datetime) -> int:
    return int(moment.timestamp() * MILLISECONDS)


@contextmanager
def signed_in(settings: UmamiSettings) -> Iterator[httpx.Client]:
    with client(settings.url, {}) as session:
        login = {"username": settings.username, "password": settings.password}
        token = sent(session, "POST", "/auth/login", {}, login).json()["token"]
        session.headers["Authorization"] = f"Bearer {token}"
        yield session


def week(now: datetime) -> dict[str, int]:
    return {"startAt": milliseconds(now - WEEK), "endAt": milliseconds(now)}


def event_counts(session: httpx.Client, website: str, window: dict[str, int]) -> dict[str, int]:
    events = get_json(session, f"/websites/{website}/metrics", {**window, "type": "event"})
    return {event["x"]: int(event["y"]) for event in events}


def human_games(counts: dict[str, int], window: str) -> list[Number]:
    started = sum(count for name, count in counts.items() if name.endswith(STARTED))
    return [
        Number("game_plays", "Games played by humans", started, "", window),
        Number("game_wins", "Campaigns won by humans", counts[WON] if WON in counts else 0, "", window),
    ]


def umami_numbers(settings: UmamiSettings, now: datetime) -> list[Number]:
    window = week(now)
    with signed_in(settings) as session:
        stats = get_json(session, f"/websites/{settings.website}/stats", window)
        active = get_json(session, f"/websites/{settings.website}/active", {})
        counts = event_counts(session, GAMES_WEBSITE, window)
    return [
        Number("visitors", "Visitors", stats["visitors"], "", WINDOW),
        Number("visits", "Visits", stats["visits"], "", WINDOW),
        Number("pageviews", "Page views", stats["pageviews"], "", WINDOW),
        Number("active", "Visitors now", active["visitors"], "", "at the last load"),
        *human_games(counts, GAMES_WINDOW),
    ]


@dataclass(frozen=True, slots=True)
class SiteDay:
    date: str
    visitors: int

    @property
    def record(self) -> SourceRecord:
        return SourceRecord(self.date, asdict(self))


def midnight(now: datetime) -> datetime:
    return datetime(now.year, now.month, now.day, tzinfo=UTC)


def day_window(start: datetime) -> dict[str, int]:
    return {"startAt": milliseconds(start), "endAt": milliseconds(start + DAY) - 1}


def site_day(session: httpx.Client, website: str, start: datetime) -> SiteDay:
    stats = get_json(session, f"/websites/{website}/stats", day_window(start))
    return SiteDay(start.date().isoformat(), stats["visitors"])


def umami_days(settings: UmamiSettings, now: datetime) -> list[SiteDay]:
    with signed_in(settings) as session:
        return [site_day(session, settings.website, midnight(now) - DAY * back) for back in range(DAYS)]
