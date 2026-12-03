from dataclasses import dataclass
from datetime import UTC, datetime

import httpx
from loguru import logger

from retrospeedlab import topics
from retrospeedlab.runner.allocation import KINDS, Allocation, allocated, in_holdout, measured, static_workers
from retrospeedlab.runner.settings import RunnerSettings
from retrospeedlab.search.events import Events, Unpublished, load_events, now
from retrospeedlab.search.ui.relay import API_URL

ALLOCATIONS = topics.RUNS_ALLOCATIONS
BANDIT = "bandit"
HOLDOUT = "holdout"
STATIC = "static"
TIMEOUT_SECONDS = 10.0


@dataclass(frozen=True, slots=True)
class Recommendation:
    shares: dict[str, float]
    computed_at: str


@dataclass(frozen=True, slots=True)
class Turn:
    index: int
    seconds: float

    def moment(self, offset: int) -> str:
        return datetime.fromtimestamp((self.index + offset) * self.seconds, UTC).isoformat()


def recommended(url: str, slug: str) -> Recommendation | None:
    try:
        response = httpx.get(f"{url}/lakehouse/allocation/{slug}", timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
    except httpx.HTTPError as error:
        logger.warning(f"The backend has no search allocation for {slug}: {error}")
        return None
    body = response.json()
    unknown = [kind["role"] for kind in body["kinds"] if kind["role"] not in KINDS]
    if unknown:
        raise ValueError(f"The search allocation of {slug} names unknown worker kinds: {', '.join(unknown)}")
    if not body["kinds"]:
        return None
    return Recommendation({KINDS[kind["role"]]: kind["share"] for kind in body["kinds"]}, body["computed_at"])


@dataclass(frozen=True, slots=True)
class SearchBandit:
    settings: RunnerSettings
    events: Events

    def allocation(self, slug: str, turn: Turn) -> Allocation:
        static = static_workers(self.settings.search.speedrun)
        if not self.settings.bandit.enabled:
            logger.info(f"{slug} searches with the static workers {static}: the search bandit is off")
            return Allocation(STATIC, static)
        recommendation = recommended(API_URL, slug)
        arm, workers = self.chosen(slug, turn, static, recommendation)
        logger.info(f"{slug} searches with the {arm} workers {workers}")
        payload = {
            "game": slug,
            "turn": turn.index,
            "arm": arm,
            "workers": workers,
            "recommended_at": None if recommendation is None else recommendation.computed_at,
            "turn_started_at": turn.moment(0),
            "turn_ends_at": turn.moment(1),
            "at": now(),
        }
        self.events.publish(ALLOCATIONS, slug, payload)
        return Allocation(arm, workers)

    def chosen(
        self, slug: str, turn: Turn, static: dict[str, int], recommendation: Recommendation | None
    ) -> tuple[str, dict[str, int]]:
        if recommendation is None or not measured(static, recommendation.shares):
            return STATIC, static
        if in_holdout(turn.index, slug, self.settings.bandit.holdout):
            return HOLDOUT, static
        return BANDIT, allocated(static, recommendation.shares)


def search_bandit(settings: RunnerSettings) -> SearchBandit:
    if not settings.bandit.enabled:
        return SearchBandit(settings, Unpublished())
    return SearchBandit(settings, load_events(settings.search.events))
