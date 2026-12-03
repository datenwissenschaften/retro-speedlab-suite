from dataclasses import dataclass, field
from typing import Any

import pytest

from retrospeedlab.runner import bandit
from retrospeedlab.runner.allocation import allocated, in_holdout, static_workers
from retrospeedlab.runner.bandit import ALLOCATIONS, BANDIT, HOLDOUT, STATIC, Recommendation, SearchBandit, Turn
from retrospeedlab.runner.settings import CONFIG, BanditSettings, load_settings

STATIC_WORKERS = {"scouts": 2, "backtrackers": 2, "beam_scouts": 2, "vision_scouts": 0, "polishers": 2}
SHARES = {"scouts": 0.1, "backtrackers": 0.1, "beam_scouts": 0.1, "polishers": 0.7}
TURN = Turn(5, 7200.0)


@dataclass
class RecordedEvents:
    published: list[tuple[str, str, dict[str, Any]]] = field(default_factory=list[tuple[str, str, dict[str, Any]]])

    def publish(self, topic: str, key: str, payload: dict[str, Any]) -> None:
        self.published.append((topic, key, payload))


def recommending(url: str, slug: str) -> Recommendation:
    return Recommendation(SHARES, "2026-11-16T02:40:00Z")


def unrecommended(url: str, slug: str) -> None:
    return None


def never_asked(url: str, slug: str) -> None:
    pytest.fail("the backend is asked")


def held_out(turn: int, slug: str, holdout: float) -> bool:
    return True


def not_held_out(turn: int, slug: str, holdout: float) -> bool:
    return False


def switched(enabled: bool, events: RecordedEvents) -> SearchBandit:
    settings = load_settings(CONFIG)
    speedrun = settings.search.speedrun.model_copy(update=STATIC_WORKERS)
    search = settings.search.model_copy(update={"speedrun": speedrun})
    bandit_settings = BanditSettings(enabled=enabled, holdout=0.2)
    return SearchBandit(settings.model_copy(update={"search": search, "bandit": bandit_settings}), events)


@pytest.mark.parametrize(
    "shares",
    [
        SHARES,
        {"scouts": 0.97, "backtrackers": 0.01, "beam_scouts": 0.01, "polishers": 0.01},
        dict.fromkeys(SHARES, 1.0),
    ],
)
def test_the_allocation_keeps_the_total_budget_and_one_worker_of_every_kind(shares: dict[str, float]) -> None:
    workers = allocated(STATIC_WORKERS, shares)

    assert sum(workers.values()) == sum(STATIC_WORKERS.values())
    assert all(workers[kind] >= 1 for kind in SHARES)
    assert workers["vision_scouts"] == 0


def test_the_kind_with_the_largest_share_gets_the_spare_workers() -> None:
    assert allocated(STATIC_WORKERS, SHARES) == {
        "scouts": 2,
        "backtrackers": 1,
        "beam_scouts": 1,
        "vision_scouts": 0,
        "polishers": 4,
    }


def test_a_kind_the_lake_never_measured_keeps_its_static_workers() -> None:
    assert allocated(STATIC_WORKERS, {"scouts": 0.8, "backtrackers": 0.1, "beam_scouts": 0.1}) == {
        "scouts": 4,
        "backtrackers": 1,
        "beam_scouts": 1,
        "vision_scouts": 0,
        "polishers": 2,
    }


def test_the_switch_off_means_the_static_config_and_no_event(monkeypatch: pytest.MonkeyPatch) -> None:
    events = RecordedEvents()
    monkeypatch.setattr(bandit, "recommended", never_asked)

    assert switched(False, events).allocation("comet_courier", TURN).workers == STATIC_WORKERS
    assert events.published == []


def test_the_shipped_config_turns_the_bandit_on() -> None:
    assert load_settings(CONFIG).bandit.enabled


def test_the_static_workers_are_the_configured_worker_kinds() -> None:
    assert static_workers(switched(True, RecordedEvents()).settings.search.speedrun) == STATIC_WORKERS


def test_the_switch_on_applies_the_recommendation_and_publishes_it(monkeypatch: pytest.MonkeyPatch) -> None:
    events = RecordedEvents()
    monkeypatch.setattr(bandit, "recommended", recommending)
    monkeypatch.setattr(bandit, "in_holdout", not_held_out)

    allocation = switched(True, events).allocation("comet_courier", TURN)
    workers = allocation.workers

    [(topic, key, payload)] = events.published
    assert (topic, key, payload["arm"], payload["workers"]) == (ALLOCATIONS, "comet_courier", BANDIT, workers)
    assert (allocation.arm, workers["polishers"]) == (BANDIT, 4)
    assert payload["turn_started_at"] == "1970-01-01T10:00:00+00:00"
    assert payload["turn_ends_at"] == "1970-01-01T12:00:00+00:00"


def test_a_holdout_turn_or_a_game_without_a_recommendation_keeps_the_static_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events = RecordedEvents()
    monkeypatch.setattr(bandit, "in_holdout", held_out)
    monkeypatch.setattr(bandit, "recommended", recommending)
    assert switched(True, events).allocation("comet_courier", TURN).workers == STATIC_WORKERS
    monkeypatch.setattr(bandit, "recommended", unrecommended)
    assert switched(True, events).allocation("comet_courier", TURN).workers == STATIC_WORKERS

    assert [payload["arm"] for _, _, payload in events.published] == [HOLDOUT, STATIC]


def test_about_a_fifth_of_the_turns_are_held_out() -> None:
    held = sum(in_holdout(turn, "comet_courier", 0.2) for turn in range(5000))

    assert 900 < held < 1100
    assert in_holdout(7, "comet_courier", 0.2) == in_holdout(7, "comet_courier", 0.2)
