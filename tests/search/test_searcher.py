from concurrent.futures import Future
from pathlib import Path

import numpy as np
import pytest

from retrospeedlab.search.settings import load_config
from retrospeedlab.search.speedrun import searcher as searcher_module
from retrospeedlab.search.speedrun.attempt import Attempt, Lead, Origin
from retrospeedlab.search.speedrun.feed import SpeedrunFeed
from retrospeedlab.search.speedrun.runner import Start
from retrospeedlab.search.speedrun.search import Crossing, Searched
from retrospeedlab.search.speedrun.search_events import SearchEvents
from retrospeedlab.search.speedrun.searcher import Job, Searcher
from retrospeedlab.search.workflow.wrapper import WrapperClass
from tests.search.fakes import FakeWrapper, SyncPool, write_config

SECONDS = 1.0


class AttemptEvents(SearchEvents):
    def __init__(self) -> None:
        self.recorded: list[Attempt] = []

    def attempt(self, attempt: Attempt, seconds: float) -> None:
        self.recorded.append(attempt)


class AttemptFeed(SpeedrunFeed):
    def __init__(self, events: SearchEvents) -> None:
        self.events = events


def searcher(tmp_path: Path, events: SearchEvents) -> Searcher:
    config = write_config(tmp_path)
    return Searcher(FakeWrapper, config, load_config(config), SyncPool(), AttemptFeed(events))


def crossing(frames: int) -> Crossing:
    return Crossing(
        Start("Stage", bytes([frames]), None), np.zeros((frames, 1), dtype=np.int8), False, ("Stage", frames)
    )


def finished_future(outcome: Attempt | Exception) -> Future[Attempt]:
    future: Future[Attempt] = Future()
    if isinstance(outcome, Exception):
        future.set_exception(outcome)
    else:
        future.set_result(outcome)
    return future


def job(index: int, outcome: Attempt | Exception) -> Job:
    return Job(index, finished_future(outcome))


def test_a_job_that_raises_in_the_game_leaves_the_round_to_the_other_jobs(tmp_path: Path) -> None:
    events = AttemptEvents()
    scouted = Attempt("Stage", 7, Origin("scout", 0.5), Searched([], None))

    attempts = searcher(tmp_path, events).attempts([job(0, IndexError("room 5")), job(1, scouted)], SECONDS)

    assert attempts == [(1, scouted)]
    assert events.recorded == [scouted]


def test_a_round_whose_every_job_raises_stops_the_search(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="All 2 search jobs"):
        searcher(tmp_path, AttemptEvents()).attempts(
            [job(0, IndexError("room 5")), job(1, IndexError("room 5"))], SECONDS
        )


def test_a_look_ahead_job_that_raises_in_the_game_counts_as_stuck_and_the_choice_goes_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    after = Attempt("Stage", 1, Origin("scout", 0.5), Searched([crossing(3)], None))
    ahead: list[Attempt | Exception] = [IndexError("room 5"), after]

    def explore(
        wrapper: WrapperClass,
        config: Path,
        start: Start,
        bound: int,
        seed: int,
        seconds: float,
        live: Path | None,
        role: str,
    ) -> Attempt:
        outcome = ahead.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    def polish(wrapper: WrapperClass, config: Path, start: Start, crossing: Crossing, seconds: float) -> Crossing:
        return crossing

    monkeypatch.setattr(searcher_module, "explore", explore)
    monkeypatch.setattr(searcher_module, "polish", polish)
    leads = [Lead(0, crossing(2), Origin("scout", 0.5)), Lead(0, crossing(4), Origin("scout", 0.5))]

    chosen = searcher(tmp_path, AttemptEvents()).chosen(Start("Stage", bytes([0]), None), leads)

    assert chosen.crossing.frames == 4
