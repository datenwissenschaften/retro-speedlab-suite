from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import anthropic
from agentic_data_analyst import Analyst, AnswerCache, DailyBudget, GuardedAnalyst, Models, RateLimit, connect

from retrospeedlab.ask.costs import (
    ANSWER_BUDGET_USD,
    BURST_RATE,
    CACHE_SECONDS,
    CACHE_SIZE,
    DAILY_BUDGET_USD,
    EFFORT,
    LIMITS,
    NETWORK_RATE,
    VISITOR_RATE,
)
from retrospeedlab.ask.domain import DOMAIN
from retrospeedlab.ask.games import records
from retrospeedlab.ask.snapshot import Snapshot

BUDGET_FILE = "budget.json"


class Desk:
    """Everything a question needs: the snapshot, the guarded analyst, my records and the visitors' rate limit."""

    def __init__(
        self, client: anthropic.AsyncAnthropic, model: str, snapshot: Snapshot, state: Path, now: Callable[[], datetime]
    ):
        self.client = client
        self.models = Models(analyst=model, analyst_effort=EFFORT, reviewer=model, reviewer_effort=EFFORT)
        self.snapshot = snapshot
        self.now = now
        snapshot.fetch()
        self.records = records(snapshot.path)
        budget = DailyBudget(state / BUDGET_FILE, DAILY_BUDGET_USD, ANSWER_BUDGET_USD, now)
        cache = AnswerCache(CACHE_SIZE, CACHE_SECONDS)
        self.guarded = GuardedAnalyst(self.analyst(), budget, cache, RateLimit(BURST_RATE), RateLimit(NETWORK_RATE))
        self.visitors = RateLimit(VISITOR_RATE)

    def analyst(self) -> Analyst:
        return Analyst(self.client, connect(self.snapshot.path), self.models, LIMITS, DOMAIN)

    def renew(self) -> None:
        self.records = records(self.snapshot.path)
        self.guarded.renew(self.analyst())
