from pathlib import Path

import numpy as np
import pytest

from retrospeedlab.search.speedrun import polish
from retrospeedlab.search.speedrun.attempt import Origin
from retrospeedlab.search.speedrun.feed import SpeedrunFeed
from retrospeedlab.search.speedrun.movie import Segment
from retrospeedlab.search.speedrun.routes import Leg, Part, Route, Routes
from retrospeedlab.search.speedrun.run import Tas
from retrospeedlab.search.speedrun.runner import SegmentRunner, Start
from tests.search.fakes import FAKE_VERSION
from tests.search.test_tas import NamedMachine, TableWrapper

LEVEL_1 = Part("Level 1", "Level1", "Level2")
LEVEL_2 = Part("Level 2", "Level2", "Level3")
LEVEL_3 = Part("Level 3", "Level3", "Level4")


def piece(state: str, end: int) -> Segment:
    return Segment(state, [[0]], bytes([end]), False)


def saved_routes(tmp_path: Path) -> Routes:
    routes = Routes(
        tmp_path / "levels.msgpack", tmp_path / "progress.msgpack", [LEVEL_1, LEVEL_2, LEVEL_3], FAKE_VERSION
    )
    routes.save(Leg("Level 2", Start("Level2", bytes([1]), None), "Level3"), [piece("Level2", 2), piece("Level3", 3)])
    routes.save(Leg("Level 3", Start("Level3", bytes([3]), None), "Level4"), [piece("Level3", 4), piece("Level3", 5)])
    return routes


class Walker(SegmentRunner):
    def __init__(self) -> None:
        self.x = 0
        self.wrapper = TableWrapper(np.zeros((1, 1, 1), dtype=np.int8), NamedMachine(lambda: "Level1"))

    def restore(self, start: Start) -> None:
        self.x = start.emulator_state[0]

    def press(self, buttons: np.ndarray) -> tuple[bool, bool, float]:
        self.x += int(buttons[0])
        return True, False, 0.0

    def snapshot(self) -> bytes:
        return bytes([self.x])


class EventFeed(SpeedrunFeed):
    def __init__(self, events: list[object]) -> None:
        self.events_seen = events

    def event(self, kind: str, state: str | None, frames: int | None, saved: int | None, origin: Origin | None) -> None:
        self.events_seen.append((kind, state, frames, saved, origin))


class PolishTas(Tas):
    def __init__(self, routes: Routes, feed: SpeedrunFeed) -> None:
        self.routes, self.runner, self.feed = routes, Walker(), feed


def test_cut_points_run_back_from_the_exit_every_20_seconds() -> None:
    assert polish.cut_points(3000) == [1800, 600]
    assert polish.cut_points(500) == [0]


def test_the_route_up_to_a_cut_is_its_head_and_the_cut_is_the_new_start() -> None:
    whole, last = Segment("Level1", [[1]] * 3, bytes([3]), False), Segment("Level2", [[1]] * 4, bytes([7]), False)

    head, start = polish.played_until(Walker(), Start("Level1", bytes([0]), None), [whole, last], 5)

    assert head == [whole, Segment("Level1", [[1]] * 2, bytes([5]), False)]
    assert start == Start("Level1", bytes([5]), None)


def test_a_beaten_level_is_polished_only_every_third_rest_of_the_searched_one(tmp_path: Path) -> None:
    routes = saved_routes(tmp_path)
    polisher = polish.Polisher(PolishTas(routes, EventFeed([])), 0)

    assert [polisher.rest(LEVEL_2) for _ in range(3)] == [False, False, False]
    assert polisher.searches == 3


def test_a_won_game_polishes_a_level_and_keeps_the_levels_after_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    routes = saved_routes(tmp_path)
    faster = [piece("Level3", 9)]
    events: list[object] = []

    def frames(segments: list[Segment]) -> int:
        return 100 * len(segments)

    def tail(self: polish.Polisher, leg: Leg, segments: list[Segment], cut: int) -> tuple[list[Segment], None]:
        return faster, None

    def still_replaying(runner: SegmentRunner, entry: Start, segments: list[Segment]) -> list[Segment]:
        return segments

    def rebased(runner: SegmentRunner, kept: Routes, name: str, current: str | None, end: bytes) -> dict[str, Route]:
        events.append(current)
        return {}

    monkeypatch.setattr(polish, "frames", frames)
    monkeypatch.setattr(polish.Polisher, "tail", tail)
    monkeypatch.setattr(polish, "still_replaying", still_replaying)
    monkeypatch.setattr(polish, "rebased", rebased)
    polisher = polish.Polisher(PolishTas(routes, EventFeed(events)), 0)

    assert polisher.polish(LEVEL_2, None)
    assert routes.segments("Level 2") == faster
    assert events == [None, ("improved", "Level3", 100, 100, None)]
