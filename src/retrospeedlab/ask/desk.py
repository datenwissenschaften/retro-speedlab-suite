from collections.abc import Callable
from datetime import date
from pathlib import Path

import anthropic
from agentic_data_analyst import Analyst, AnswerCache, DailyBudget, GuardedAnalyst, Models, RateLimit, connect

from retrospeedlab.ask.costs import (
    ANSWER_BUDGET_USD,
    CACHE_SECONDS,
    CACHE_SIZE,
    DAILY_BUDGET_USD,
    DISCORD_RATE,
    EFFORT,
    LIMITS,
    VISITOR_RATE,
)
from retrospeedlab.ask.domain import DOMAIN
from retrospeedlab.ask.snapshot import Snapshot

BUDGET_FILE = "budget.json"


class Desk:
    """Everything a question needs: the snapshot, the guarded analyst and one rate limit per front end."""

    def __init__(
        self, client: anthropic.AsyncAnthropic, model: str, snapshot: Snapshot, state: Path, today: Callable[[], date]
    ):
        self.client = client
        self.models = Models(analyst=model, analyst_effort=EFFORT, reviewer=model, reviewer_effort=EFFORT)
        self.snapshot = snapshot
        snapshot.fetch()
        budget = DailyBudget(state / BUDGET_FILE, DAILY_BUDGET_USD, ANSWER_BUDGET_USD, today)
        self.guarded = GuardedAnalyst(self.analyst(), budget, AnswerCache(CACHE_SIZE, CACHE_SECONDS))
        self.visitors = RateLimit(VISITOR_RATE)
        self.discord = RateLimit(DISCORD_RATE)

    def analyst(self) -> Analyst:
        return Analyst(self.client, connect(self.snapshot.path), self.models, LIMITS, DOMAIN)

    def renew(self) -> None:
        self.guarded.renew(self.analyst())
