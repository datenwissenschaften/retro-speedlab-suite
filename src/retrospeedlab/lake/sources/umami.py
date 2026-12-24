import re
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from retrospeedlab.lake.engagement.plan import ARMS
from retrospeedlab.lake.sources.http import client, get_json, sent
from retrospeedlab.lake.sources.number import Number
from retrospeedlab.lake.sources.settings import UmamiSettings

WEEK = timedelta(days=7)
DAY = timedelta(days=1)
# today so far and yesterday, which the first run after midnight completes
DAYS = 2
WINDOW = "last 7 days"
BEFORE_WINDOW = "the 7 days before"
PERCENT = 100
GAMES_WINDOW = "games.retrospeedlab.com, last 7 days"
MILLISECONDS = 1000
STARTED = "-started"
WON = "campaign-won"
GAMES_WEBSITE = "5a373581-adde-48eb-a9d1-dd4955f108a7"
ITCH_WEBSITE = "9f79bbcd-8016-43c5-958a-589d149354b5"
UTM_LIMIT = 10
UTM_SLUG = re.compile(r"[a-z0-9_-]{1,24}")
REFERRER_LIMIT = 100
SEARCH_ENGINE = re.compile(r"(.+\.)?(google|bing|duckduckgo|yahoo|ecosia|yandex|baidu|qwant|startpage)\.[a-z.]+")
LANDING_LIMIT = 10
# anyone can send a path, so only the site's own kind of path shows
SITE_PATH = re.compile(r"/[a-z0-9/_.-]{0,80}")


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


def utm_sources(session: httpx.Client, website: str, window: dict[str, int]) -> list[Number]:
    # Umami 3.1+ counts the visitors per utm_source; anyone can type a source, so only short slugs show
    sources = get_json(session, f"/websites/{website}/metrics", {**window, "type": "utmSource", "limit": UTM_LIMIT})
    return [
        Number(f"visitors/{source['x']}", f"Visitors from {source['x']}", source["y"], "", WINDOW)
        for source in sources
        if UTM_SLUG.fullmatch(source["x"])
    ]


def search_visitors(session: httpx.Client, website: str, window: dict[str, int]) -> list[Number]:
    query = {**window, "type": "referrer", "limit": REFERRER_LIMIT}
    referrers = get_json(session, f"/websites/{website}/metrics", query)
    engines = [referrer for referrer in referrers if SEARCH_ENGINE.fullmatch(referrer["x"])]
    found = sum(engine["y"] for engine in engines)
    return [
        Number("search_visitors", "Visitors from search engines", found, "", WINDOW),
        *search_landings(session, website, window, [engine["x"] for engine in engines]),
    ]


def search_landings(session: httpx.Client, website: str, window: dict[str, int], engines: list[str]) -> list[Number]:
    # a view inside the site has the previous page as its referrer, so a view from a search engine is a landing
    views: Counter[str] = Counter()
    for engine in engines:
        query = {**window, "type": "path", "referrer": engine, "limit": LANDING_LIMIT}
        for page in get_json(session, f"/websites/{website}/metrics", query):
            if SITE_PATH.fullmatch(page["x"]):
                views[page["x"]] += int(page["y"])
    return [
        Number(f"search_page{path}", f"Views from search landing on {path}", count, "", WINDOW)
        for path, count in views.most_common(LANDING_LIMIT)
    ]


def visit_quality(stats: dict[str, Any]) -> list[Number]:
    visits, before = stats["visits"], stats["comparison"]
    week_before = [
        Number("visitors_before", "Visitors", before["visitors"], "", BEFORE_WINDOW),
        Number("visits_before", "Visits", before["visits"], "", BEFORE_WINDOW),
    ]
    if not visits:
        return week_before
    return [
        Number("bounce_rate", "Bounce rate", round(PERCENT * stats["bounces"] / visits, 1), "%", WINDOW),
        Number("visit_duration", "Visit duration", round(stats["totaltime"] / visits), "s", WINDOW),
        *week_before,
    ]


def site_test_weeks(visits: int, min_exposures: int) -> list[Number]:
    # phase 3 starts once a two-arm site test reaches the lake's minimum per arm within about two weeks
    if not visits:
        return []
    weeks = round(ARMS * min_exposures / visits, 1)
    return [Number("site_test_weeks", "Weeks a site test needs", weeks, "weeks", f"at least, at the {WINDOW}' visits")]


def umami_numbers(settings: UmamiSettings, min_exposures: int, now: datetime) -> list[Number]:
    window = week(now)
    with signed_in(settings) as session:
        stats = get_json(session, f"/websites/{settings.website}/stats", window)
        active = get_json(session, f"/websites/{settings.website}/active", {})
        counts = event_counts(session, GAMES_WEBSITE, window)
        sources = utm_sources(session, settings.website, window)
        search = search_visitors(session, settings.website, window)
    return [
        Number("visitors", "Visitors", stats["visitors"], "", WINDOW),
        Number("visits", "Visits", stats["visits"], "", WINDOW),
        Number("pageviews", "Page views", stats["pageviews"], "", WINDOW),
        *visit_quality(stats),
        *site_test_weeks(stats["visits"], min_exposures),
        Number("active", "Visitors now", active["visitors"], "", "at the last load"),
        *human_games(counts, GAMES_WINDOW),
        *sources,
        *search,
    ]


def midnight(now: datetime) -> datetime:
    return datetime(now.year, now.month, now.day, tzinfo=UTC)


def day_window(start: datetime) -> dict[str, int]:
    return {"startAt": milliseconds(start), "endAt": milliseconds(start + DAY) - 1}
