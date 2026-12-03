import subprocess
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest

from retrospeedlab.search.speedrun import vision, workers
from retrospeedlab.search.speedrun.attempt import Attempt, Origin
from retrospeedlab.search.speedrun.beam import beam_search
from retrospeedlab.search.speedrun.improver import CUT_FRAMES, SMALLEST_GAIN_FRAMES, Improver, Repair, cuts, shortenable
from retrospeedlab.search.speedrun.movie import Segment
from retrospeedlab.search.speedrun.routes import Leg
from retrospeedlab.search.speedrun.runner import SegmentRunner, Start
from retrospeedlab.search.speedrun.search import Crossing, Searched
from retrospeedlab.search.speedrun.search_events import SearchEvents
from retrospeedlab.search.workflow.wrapper import WrapperClass
from tests.search.fakes import (
    NO_EVENTS,
    SAVING_SCRIPT,
    FakeWrapper,
    RecordedEvents,
    RecordingPool,
    SavingEmulator,
    fake_routes,
    saving_environment,
)

BOSS_FRAMES = 3
SECONDS = 0.5
LONG = SMALLEST_GAIN_FRAMES * 3
POLISHED = Origin("polisher", 2.5)


def planned(answer: str, prompts: list[str]) -> Callable[[str, Path], str]:
    def asked(prompt: str, folder: Path) -> str:
        prompts.append(prompt)
        return answer

    return asked


def piece(state: str, frames: int, end: int) -> Segment:
    return Segment(state, [[0, 0]] * frames, bytes([end]), False)


def leg() -> Leg:
    return Leg("Level 1", Start("Survive", bytes([0]), None), "Exit")


def crossing(state: str, frames: int) -> Crossing:
    return Crossing(Start(state, bytes([9]), None), np.zeros((frames, 2), np.int8), False, ("cell",))


def polished(*crossings: Crossing) -> Attempt:
    return Attempt("Survive", 7, POLISHED, Searched(list(crossings), None))


def test_only_pieces_that_leave_a_state_and_are_long_enough_are_shortened() -> None:
    segments = [piece("Survive", LONG, 1), piece("Boss", LONG, 2), piece("Exit", SMALLEST_GAIN_FRAMES, 3)]

    assert shortenable(leg(), segments) == [1]


def test_polishers_keep_their_slots_busy_and_never_take_more() -> None:
    pool = RecordingPool()
    improver = Improver(FakeWrapper, Path("config.yaml"), pool, 2, SECONDS, None, NO_EVENTS)
    segments = [piece("Boss", LONG, 1), piece("Exit", LONG, 2)]

    improver.keep_busy(leg(), segments)
    improver.keep_busy(leg(), segments)

    assert len(pool.jobs) == 2
    assert all(job[3] == [] and job[4] == LONG - SMALLEST_GAIN_FRAMES for job in pool.jobs)


def test_a_faster_piece_is_handed_over_only_while_the_route_still_holds_it() -> None:
    pool = RecordingPool()
    improver = Improver(FakeWrapper, Path("config.yaml"), pool, 1, SECONDS, None, NO_EVENTS)
    segments = [piece("Boss", LONG, 1)]
    improver.keep_busy(leg(), segments)
    pool.futures[0].set_result(polished(crossing("Boss", LONG - SMALLEST_GAIN_FRAMES)))

    assert improver.found(leg(), [piece("Boss", LONG - 1, 1)]) == []
    improver.keep_busy(leg(), segments)
    pool.futures[1].set_result(polished(crossing("Boss", LONG - SMALLEST_GAIN_FRAMES)))

    assert [(lead.index, lead.crossing.frames, lead.origin) for lead in improver.found(leg(), segments)] == [
        (0, LONG - SMALLEST_GAIN_FRAMES, POLISHED)
    ]


def test_every_finished_polisher_job_is_published_as_an_attempt_with_its_worker_time() -> None:
    pool, events = RecordingPool(), RecordedEvents()
    improver = Improver(
        FakeWrapper,
        Path("config.yaml"),
        pool,
        1,
        SECONDS,
        None,
        SearchEvents(events, "walk", "1.0.0", 60.0),
    )
    improver.keep_busy(leg(), [piece("Boss", LONG, 1)])
    pool.futures[0].set_result(polished(crossing("Boss", LONG - SMALLEST_GAIN_FRAMES)))

    improver.found(leg(), [piece("Boss", LONG - 1, 1)])

    [(topic, key, payload)] = events.published
    assert (topic, key) == ("runs.attempts", "walk")
    assert (payload["role"], payload["worker_seconds"], payload["seconds"]) == ("polisher", 2.5, SECONDS)


def test_the_beam_scout_finds_the_way_out_with_button_patterns(tmp_path: Path) -> None:
    runner = SegmentRunner(saving_environment(tmp_path))

    searched = beam_search(runner, runner.power_on(), SECONDS, None)

    assert searched.crossings[0].end.state == "Boss"
    assert searched.crossings[0].frames == BOSS_FRAMES


def test_the_vision_scout_plays_the_plan_claude_writes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    emulator = SavingEmulator(SAVING_SCRIPT)
    runner = SegmentRunner(FakeWrapper(emulator, fake_routes(tmp_path)))
    prompts: list[str] = []
    monkeypatch.setattr(vision, "asked", planned('Plan: [[6, ["A", "START"]]]', prompts))

    searched = vision.vision_search(runner, runner.power_on(), "Survive", "- Hold A to jump", None)

    assert [found.end.state for found in searched.crossings] == ["Boss"]
    assert "Buttons: A." in prompts[0] and "- Hold A to jump" in prompts[0]
    assert not any(buttons[1] for buttons in emulator.pressed)


def test_a_failed_claude_call_leaves_the_search_running(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    runner = SegmentRunner(saving_environment(tmp_path))

    def timed_out(prompt: str, folder: Path) -> str:
        raise subprocess.TimeoutExpired("claude", vision.VISION_SECONDS)

    monkeypatch.setattr(vision, "asked", timed_out)

    assert vision.vision_search(runner, runner.power_on(), "Survive", "- Hold A to jump", None) == Searched([], None)


def test_a_vision_plan_that_is_no_json_list_is_skipped(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    runner = SegmentRunner(saving_environment(tmp_path))
    monkeypatch.setattr(vision, "asked", planned("Jump over the van.", []))

    assert vision.vision_search(runner, runner.power_on(), "Survive", "- Hold A to jump", None) == Searched([], None)


@pytest.mark.parametrize("answer", ["[]", '[[0, ["A"]]]'])
def test_a_vision_plan_without_frames_leaves_the_search_running(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, answer: str
) -> None:
    runner = SegmentRunner(saving_environment(tmp_path))
    monkeypatch.setattr(vision, "asked", planned(answer, []))

    assert vision.vision_search(runner, runner.power_on(), "Survive", "- Hold A to jump", None) == Searched([], None)


def test_a_repair_is_handed_over_only_while_the_route_still_starts_with_its_original_pieces() -> None:
    pool = RecordingPool()
    improver = Improver(FakeWrapper, Path("config.yaml"), pool, 1, SECONDS, None, NO_EVENTS)
    original = [piece("Boss", LONG, 1), piece("Exit", LONG, 2)]
    improver.repair(Repair("Level 1", original, [piece("Boss", LONG - SMALLEST_GAIN_FRAMES, 5)]), LONG)
    pool.futures[0].set_result(polished(crossing("Exit", LONG + 1), crossing("Exit", LONG - 1)))

    assert improver.repaired(leg(), [piece("Boss", LONG - 1, 1), *original[1:]]) == []
    improver.repair(Repair("Level 1", original, [piece("Boss", LONG - SMALLEST_GAIN_FRAMES, 5)]), LONG)
    pool.futures[1].set_result(polished(crossing("Exit", LONG + 1), crossing("Exit", LONG - 1)))

    repaired = improver.repaired(leg(), [*original, piece("Stage", LONG, 3)])
    assert [(lead.index, lead.crossing.frames, lead.origin) for _, lead in repaired] == [(1, LONG - 1, POLISHED)]


def test_a_long_piece_is_cut_every_ten_seconds_and_short_ones_only_at_their_start() -> None:
    assert cuts(piece("Boss", LONG, 1)) == [0]
    assert cuts(piece("Boss", 3 * CUT_FRAMES, 1)) == [0, CUT_FRAMES, 2 * CUT_FRAMES]


def test_polishers_pick_long_pieces_more_often(monkeypatch: pytest.MonkeyPatch) -> None:
    pool = RecordingPool()
    improver = Improver(FakeWrapper, Path("config.yaml"), pool, 1, SECONDS, None, NO_EVENTS)
    segments = [piece("Boss", LONG, 1), piece("Exit", 10 * LONG, 2)]
    picked: list[list[int]] = []

    def choices(candidates: list[int], weights: list[int]) -> list[int]:
        picked.append(weights)
        return [candidates[1]]

    monkeypatch.setattr("random.choices", choices)

    improver.keep_busy(leg(), segments)

    assert picked == [[LONG, 10 * LONG]]


def test_a_tail_search_plays_the_head_first_and_hands_back_whole_pieces(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = SegmentRunner(saving_environment(tmp_path))
    starts: list[Start] = []
    found = crossing("Boss", 2)

    def searched(
        wrapper: WrapperClass,
        config: Path,
        start: Start,
        bound: int,
        seed: int,
        seconds: float,
        live: Path | None,
        role: str,
    ) -> Searched:
        starts.append(start)
        return Searched([found], None)

    def worker_runner(wrapper: WrapperClass, config: Path) -> SegmentRunner:
        return runner

    monkeypatch.setattr(workers, "worker_runner", worker_runner)
    monkeypatch.setattr(workers, "segment_search", searched)

    attempt = workers.explore_tail(FakeWrapper, tmp_path, runner.power_on(), [[0, 0]], 5, 1, SECONDS, None, "polisher")

    assert attempt.searched.crossings[0].frames == 3
    assert (attempt.state, attempt.seed, attempt.origin.role) == ("Survive", 1, "polisher")
    assert attempt.origin.worker_seconds >= 0
    assert starts[0].state == "Survive"
