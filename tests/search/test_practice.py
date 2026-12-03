import json
from dataclasses import dataclass
from pathlib import Path

from retrospeedlab.search.route.position import Position
from retrospeedlab.search.speedrun.movie import Segment
from retrospeedlab.search.speedrun.practice import practised, write_practice_route
from retrospeedlab.search.speedrun.routes import Leg, Part, PartProgress, Routes
from retrospeedlab.search.speedrun.runner import SegmentRunner, Start
from tests.search.fakes import FAKE_VERSION, FakeRam, FakeWrapper, SavingEmulator, fake_routes

SCRIPT = [(3, 0), (3, 1), (3, 5), (3, 6), (3, 6)]


@dataclass
class LevelRam(FakeRam):
    def position(self) -> Position | None:
        return Position(0, self.score, 0, 0, False)

    def level(self) -> int | None:
        return self.score // 5


class LevelWrapper(FakeWrapper):
    ram_info_cls = LevelRam


def level_runner(tmp_path: Path) -> SegmentRunner:
    return SegmentRunner(LevelWrapper(SavingEmulator(SCRIPT), fake_routes(tmp_path)))


def test_a_beaten_part_tells_the_route_map_how_many_frames_each_place_is_from_its_end(tmp_path: Path):
    runner = level_runner(tmp_path)
    routes = Routes(
        tmp_path / "levels.msgpack", tmp_path / "progress.msgpack", [Part("Survive", "Survive", "Boss")], FAKE_VERSION
    )
    routes.save(
        Leg("Survive", Start("Survive", bytes([0]), None), "Boss"), [Segment("Boss", [[1, 0]] * 3, bytes([3]), False)]
    )
    path = tmp_path / "reference" / "route.json"

    write_practice_route(runner, routes, path, practised(runner, routes))

    assert practised(runner, routes) == {"Survive": PartProgress("Boss", 1, 3, True, False, {"Lives": 3, "Score": 6})}
    assert json.loads(path.read_text(encoding="utf-8")) == [[0, 0, 0, 0, 0]]


def test_an_unbeaten_part_reports_how_far_it_got_and_leaves_the_route_map_as_it_was(tmp_path: Path):
    runner = level_runner(tmp_path)
    routes = Routes(
        tmp_path / "levels.msgpack", tmp_path / "progress.msgpack", [Part("Survive", "Survive", "Boss")], FAKE_VERSION
    )
    routes.save(
        Leg("Survive", Start("Survive", bytes([0]), None), "Boss"),
        [Segment("Survive", [[1, 0]] * 2, bytes([2]), False)],
    )
    path = tmp_path / "route.json"
    path.write_text("[[0, 0, 0, 2, 0]]", encoding="utf-8")

    write_practice_route(runner, routes, path, practised(runner, routes))

    assert practised(runner, routes) == {
        "Survive": PartProgress("Survive", 1, 2, False, False, {"Lives": 3, "Score": 5})
    }
    assert json.loads(path.read_text(encoding="utf-8")) == [[0, 0, 0, 2, 0]]


def test_a_beaten_part_without_places_replaces_a_route_map_that_no_beaten_part_backs(tmp_path: Path):
    runner = level_runner(tmp_path)
    routes = Routes(
        tmp_path / "levels.msgpack", tmp_path / "progress.msgpack", [Part("Menu", "Survive", "Boss")], FAKE_VERSION
    )
    routes.save(Leg("Menu", Start("Survive", bytes([1]), None), "Boss"), [Segment("Boss", [[1, 0]], bytes([2]), False)])
    path = tmp_path / "route.json"
    path.write_text("[[0, 29, 14, 4538, 0]]", encoding="utf-8")

    write_practice_route(runner, routes, path, practised(runner, routes))

    assert json.loads(path.read_text(encoding="utf-8")) == []


def test_a_part_whose_start_is_not_where_the_part_before_ends_was_loaded(tmp_path: Path):
    runner = level_runner(tmp_path)
    parts = [Part("Menu", "Survive", "Boss"), Part("Level 2", "Boss", None)]
    routes = Routes(tmp_path / "levels.msgpack", tmp_path / "progress.msgpack", parts, FAKE_VERSION)
    routes.save(Leg("Menu", Start("Survive", bytes([0]), None), "Boss"), [Segment("Boss", [[1, 0]], bytes([3]), False)])
    routes.save(Leg("Level 2", Start("Boss", bytes([1]), None), None), [Segment("Boss", [[1, 0]], bytes([4]), False)])

    assert [progress.loaded for progress in practised(runner, routes).values()] == [False, True]
    routes.save(Leg("Level 2", Start("Boss", bytes([3]), None), None), [Segment("Boss", [[1, 0]], bytes([4]), False)])
    assert practised(runner, routes)["Level 2"].loaded is False
