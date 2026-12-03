import random
import shutil
import time
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import msgspec
import numpy as np
import pytest

from retrospeedlab.search.speedrun import archives as archives_module
from retrospeedlab.search.speedrun import exploration as exploration_module
from retrospeedlab.search.speedrun import explore
from retrospeedlab.search.speedrun.archive_store import save_archive
from retrospeedlab.search.speedrun.archives import KEPT_CELLS, Archive, Archives, fresh_archive, pruned
from retrospeedlab.search.speedrun.exploration import Exploration, Step, step_of
from retrospeedlab.search.speedrun.movie import Segment
from retrospeedlab.search.speedrun.novelty import RamNovelty
from retrospeedlab.search.speedrun.prior import ActionPrior, learned_table
from retrospeedlab.search.speedrun.routes import Leg, Part, Routes
from retrospeedlab.search.speedrun.runner import CellKey, SegmentRunner, Start
from retrospeedlab.search.speedrun.search import UNBOUNDED, Cell, Trail
from retrospeedlab.search.speedrun.strategies import frontier
from retrospeedlab.search.speedrun.tree import tree
from retrospeedlab.search.states.state import State
from tests.search.fakes import FAKE_VERSION, FakeRam, FakeWrapper, SavingEmulator, fake_routes, saving_environment
from tests.search.test_tas import NO_PREFERENCES, START, LineRunner


def test_ram_novelty_counts_the_byte_values_never_seen_before() -> None:
    novelty = RamNovelty(np.asarray([1, 2], dtype=np.uint8))

    assert novelty.see(np.asarray([1, 2], dtype=np.uint8)) == 0
    assert novelty.see(np.asarray([3, 2], dtype=np.uint8)) == 1
    assert novelty.see(np.asarray([3, 4], dtype=np.uint8)) == 1


def test_the_prior_prefers_what_worked_at_this_place_then_in_this_state(tmp_path: Path) -> None:
    path = tmp_path / "prior.msgpack"
    path.write_bytes(msgspec.msgpack.encode({"Walk|3": {2: 5}, "Walk": {1: 3, 7: 9}}))
    prior, rng = ActionPrior(path), random.Random(1)

    assert prior.choose(("Walk|3", "Walk"), 3, rng) == 2
    assert prior.choose(("Walk|9", "Walk"), 3, rng) == 1
    assert prior.choose(("Jump|1", "Jump"), 3, rng) is None
    assert ActionPrior(tmp_path / "none.msgpack").choose(("Walk|3", "Walk"), 3, rng) is None


def test_the_prior_learns_the_actions_of_the_stored_pieces(tmp_path: Path) -> None:
    runner = SegmentRunner(saving_environment(tmp_path))
    routes = Routes(
        tmp_path / "levels.msgpack", tmp_path / "progress.msgpack", [Part("Survive", "Survive", None)], FAKE_VERSION
    )
    routes.save(
        Leg("Survive", Start("Survive", bytes([0]), None), None),
        [Segment("Boss", [[1, 0], [0, 1], [1, 1]], b"", False)],
    )

    assert learned_table(runner, routes) == {"Survive": {0: 1, 1: 1}}


def exploration(runner: LineRunner) -> Exploration:
    archive = fresh_archive(runner, START)
    return Exploration(runner, START, UNBOUNDED, time.monotonic() + 5.0, None, NO_PREFERENCES, archive)


class HeightRam(FakeRam):
    def dynamics(self) -> tuple[int, ...]:
        return (self.score,)


class Climb(State[HeightRam]):
    goal = "Climb"

    def _on_reset(self) -> None:
        self._best = self.ram.score

    def _reward(self) -> float:
        gained, self._best = max(0, self.ram.score - self._best), max(self._best, self.ram.score)
        return float(gained)


class ClimbWrapper(FakeWrapper):
    start_state_cls = Climb
    state_classes = (Climb,)
    ram_info_cls = HeightRam


def climbed_into_a_dip(tmp_path: Path) -> tuple[SegmentRunner, Exploration, Step]:
    emulator = SavingEmulator([(3, 0), (3, 4), (3, 1), (3, 4), (3, 4)])
    runner = SegmentRunner(ClimbWrapper(emulator, fake_routes(tmp_path)))
    start = runner.power_on()
    explored = Exploration(
        runner, start, UNBOUNDED, time.monotonic() + 5.0, None, NO_PREFERENCES, fresh_archive(runner, start)
    )
    step = explored.act(explored.act(Step(None, 0, 0.0, False), 0), 0)
    explored.remember(step)
    return runner, explored, step


def test_a_place_below_the_best_height_earns_nothing_for_climbing_back_after_the_search_goes_on_from_it(
    tmp_path: Path,
) -> None:
    runner, explored, step = climbed_into_a_dip(tmp_path)
    dip = explored.archive[runner.key(step.frames)]

    runner.restore(dip.start)

    assert explored.act(step_of(dip), 0).score == 4.0


def test_a_place_loaded_from_disk_still_earns_nothing_for_climbing_back(tmp_path: Path) -> None:
    runner, explored, step = climbed_into_a_dip(tmp_path)
    key = runner.key(step.frames)
    Archives(tmp_path / "archives", 2).keep(explored.start, UNBOUNDED, explored.kept())
    dip = Archives(tmp_path / "archives", 2).resumed(runner, explored.start, UNBOUNDED).cells[key]

    runner.restore(dip.start)

    assert explored.act(step_of(dip), 0).score == 4.0


def test_the_frontier_tries_every_short_input_from_a_place_and_finds_the_shortest_crossing() -> None:
    explored = exploration(LineRunner())

    frontier(explored, random.Random(1))

    assert explored.crossings[0].frames == 6
    assert len(explored.archive) > 1


def test_the_tree_search_finds_the_way_out_by_expanding_its_most_promising_moves() -> None:
    explored = exploration(LineRunner())

    tree(explored, random.Random(1))

    assert explored.crossings and explored.crossings[0].frames <= 8


def test_the_modes_take_turns_by_their_share_of_the_time(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    clock = [0.0]
    spent: dict[str, float] = {"quick": 0.0, "slow": 0.0}

    def mode(name: str, seconds: float) -> Callable[[Exploration, random.Random], None]:
        def run(explored: Exploration, rng: random.Random) -> None:
            clock[0] += seconds
            spent[name] += seconds

        return run

    monkeypatch.setattr(time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(explore, "STRATEGIES", (mode("quick", 0.001), mode("slow", 0.02)))
    monkeypatch.setattr(explore, "SHARES", (0.5, 0.5))

    explore.search_segment(LineRunner(), START, UNBOUNDED, 1, 0.4, None, NO_PREFERENCES, Archives(tmp_path, 2))

    assert abs(spent["quick"] - spent["slow"]) <= 0.02


def test_a_search_from_the_same_start_goes_on_from_the_places_the_last_one_found(tmp_path: Path) -> None:
    archives = Archives(tmp_path, 2)
    explore.search_segment(LineRunner(), START, UNBOUNDED, 1, 0.2, None, NO_PREFERENCES, archives)
    explored = archives.resumed(LineRunner(), START, UNBOUNDED)

    assert len(explored.cells) > 1
    assert len(archives.resumed(LineRunner(), START, UNBOUNDED - 1).cells) == 1


def test_the_places_a_search_found_survive_a_restart(tmp_path: Path) -> None:
    archives = Archives(tmp_path, 2)
    explore.search_segment(LineRunner(), START, UNBOUNDED, 1, 0.2, None, NO_PREFERENCES, archives)
    kept = archives.resumed(LineRunner(), START, UNBOUNDED)
    restarted = Archives(tmp_path, 2).resumed(LineRunner(), START, UNBOUNDED)

    assert {key: cell.frames for key, cell in restarted.cells.items()} == {
        key: cell.frames for key, cell in kept.cells.items()
    }
    assert (restarted.novelty.seen == kept.novelty.seen).all()
    assert all((cell.trail is None) == (restarted.cells[key].trail is None) for key, cell in kept.cells.items())


def test_an_archive_another_search_prunes_while_this_one_saves_it_stays_in_memory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    archives = Archives(tmp_path, 2)
    archive = fresh_archive(LineRunner(), START)

    def pruned_first(path: Path, state: str, cells: dict[CellKey, Cell], novelty: RamNovelty) -> None:
        shutil.rmtree(path.parent)
        save_archive(path, state, cells, novelty)

    monkeypatch.setattr(archives_module, "save_archive", pruned_first)
    archives.keep(START, UNBOUNDED, archive)

    assert archives.resumed(LineRunner(), START, UNBOUNDED).cells.keys() == archive.cells.keys()


def test_only_the_newest_archives_stay_on_disk(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(archives_module, "KEPT_ARCHIVES", 2)
    archives = Archives(tmp_path, 2)
    for bound in range(3):
        archives.keep(START, bound, fresh_archive(LineRunner(), START))

    assert len([folder for folder in tmp_path.iterdir() if folder.is_dir()]) == 2


def test_each_search_process_keeps_its_own_file_and_a_restart_merges_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    explored = exploration(LineRunner())
    root = explored.archive[next(iter(explored.archive))]
    near, far = replace(root, frames=3), replace(root, frames=9)
    processes: list[tuple[int, dict[CellKey, Cell]]] = [(1, {("spot",): far, ("only",): near}), (2, {("spot",): near})]
    for pid, cells in processes:
        monkeypatch.setattr(archives_module.os, "getpid", lambda pid=pid: pid)
        Archives(tmp_path, 2).keep(START, UNBOUNDED, Archive(cells, explored.novelty))

    restarted = Archives(tmp_path, 2).resumed(LineRunner(), START, UNBOUNDED)

    assert {key: cell.frames for key, cell in restarted.cells.items()} == {("Walk", 0): 0, ("spot",): 3, ("only",): 3}


def test_a_kept_archive_holds_the_best_scored_and_the_rarest_places() -> None:
    explored = exploration(LineRunner())
    root = explored.archive[next(iter(explored.archive))]
    place = replace(root, trail=Trail(None, np.zeros((1, 1), dtype=np.int8)))
    scored: dict[CellKey, Cell] = {
        (index,): replace(place, score=float(index), novelty=0) for index in range(KEPT_CELLS)
    }
    rare: dict[CellKey, Cell] = {(f"rare{index}",): replace(place, score=-1.0, novelty=100) for index in range(5)}

    kept = pruned(Archive({**scored, **rare}, explored.novelty)).cells

    assert len(kept) == KEPT_CELLS
    assert rare.keys() <= kept.keys()
    assert (KEPT_CELLS - 1,) in kept


def test_a_kept_archive_keeps_its_start_however_many_places_score_higher() -> None:
    explored = exploration(LineRunner())
    key, root = next(iter(explored.archive.items()))
    place = replace(root, trail=Trail(None, np.zeros((1, 1), dtype=np.int8)), visits=0)
    better: dict[CellKey, Cell] = {
        (index,): replace(place, score=float(index + 1), novelty=index) for index in range(2 * KEPT_CELLS)
    }

    kept = pruned(Archive({key: replace(root, visits=50), **better}, explored.novelty)).cells

    assert len(kept) == KEPT_CELLS
    assert kept[key].trail is None


def test_a_resumed_archive_saved_without_its_start_gets_its_start_back(tmp_path: Path) -> None:
    explored = exploration(LineRunner())
    key, root = next(iter(explored.archive.items()))
    place = replace(
        root, start=replace(START, state_memory={}), trail=Trail(None, np.zeros((1, 1), dtype=np.int8)), frames=4
    )
    Archives(tmp_path, 2).keep(START, UNBOUNDED, Archive({("spot",): place}, explored.novelty))

    resumed = Archives(tmp_path, 2).resumed(LineRunner(), START, UNBOUNDED).cells

    assert resumed[key].trail is None
    assert resumed[key].frames == 0
    assert ("spot",) in resumed


def test_a_full_search_never_drops_its_start_for_a_new_place(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(exploration_module, "MAX_CELLS", 2)
    runner = LineRunner()
    explored = exploration(runner)
    key = next(iter(explored.archive))
    explored.archive[key].visits = 50
    trail = Trail(None, np.zeros((1, 1), dtype=np.int8))
    for x in range(1, 5):
        runner.x = x
        explored.remember(Step(trail, x, float(x), False))

    assert explored.archive[key].trail is None
    assert len(explored.archive) == 2


def test_a_map_saved_as_one_file_by_the_last_release_is_still_read_and_then_moved(tmp_path: Path) -> None:
    explored = exploration(LineRunner())
    root = explored.archive[next(iter(explored.archive))]
    single = tmp_path / f"{archives_module.archive_key(START, UNBOUNDED)}.msgpack"
    archives_module.save_archive(single, START.state, {("spot",): replace(root, frames=4)}, explored.novelty)
    archives = Archives(tmp_path, 2)

    resumed = archives.resumed(LineRunner(), START, UNBOUNDED)
    archives.keep(START, UNBOUNDED, resumed)

    assert {key: cell.frames for key, cell in resumed.cells.items()} == {("Walk", 0): 0, ("spot",): 4}
    assert not single.exists()
    assert Archives(tmp_path, 2).resumed(LineRunner(), START, UNBOUNDED).cells.keys() == {("Walk", 0), ("spot",)}
