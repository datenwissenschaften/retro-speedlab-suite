from dataclasses import dataclass
from pathlib import Path

import msgspec
import numpy as np
import pytest

from retrospeedlab.engine.cartridge import BUTTONS
from retrospeedlab.engine.movie import Movie, decode
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import RamInfo, Shown, ram
from retrospeedlab.search.route.position import Position
from retrospeedlab.search.speedrun import run, workers
from retrospeedlab.search.speedrun.live import WorkerLive
from retrospeedlab.search.speedrun.routes import FULL_RUN, Leg
from retrospeedlab.search.speedrun.runner import SegmentRunner, Start
from retrospeedlab.search.speedrun.search import Searched
from retrospeedlab.search.states.state import State
from tests.search.fakes import IdlePool, SyncPool, write_config

HOLD_FRAMES = 8
GOAL_X = 200
DOT_Y = 120


def held(name: str | None) -> np.ndarray:
    return np.array([[name is not None and button == name for button in BUTTONS]] * HOLD_FRAMES, dtype=np.int8)


@dataclass
class WalkRam(RamInfo):
    shown = {"x": Shown("X", False)}
    x: int = ram(0)
    won: int = ram(1)

    def describe(self) -> dict[str, int]:
        return {"x": self.x}

    def position(self) -> Position:
        return Position(0, self.x, DOT_Y, 0, False)

    def progress(self) -> int:
        return self.x


class Walk(State[WalkRam]):
    goal = "Reach the goal"

    def _on_reset(self) -> None:
        self.walked = self.ram.x

    def _reward(self) -> float:
        gained, self.walked = self.ram.x - self.walked, self.ram.x
        return float(max(0, gained))

    def _won(self) -> bool:
        return self.ram.won == 1


class WalkWrapper(StateMachineGymWrapper[WalkRam]):
    start_state_cls = Walk
    state_classes = (Walk,)
    ram_info_cls = WalkRam
    action_table = np.stack([held("RIGHT"), held("LEFT"), held(None)])
    levels = ()


def test_the_tas_search_beats_the_demo_cartridge_and_its_movies_render(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PYTHONPATH", str(Path(__file__).parents[2]))
    tas = run.tas_run(WalkWrapper, write_config(tmp_path), SyncPool(), IdlePool())
    power_on = tas.runner.power_on()

    segments = tas.extend(Leg(FULL_RUN, power_on, None), [], None, run.never_rest)
    for screen in (tas.movie, tas.compare, tas.run):
        screen.settle()

    assert segments[-1].won and segments[-1].emulator_state[0] == GOAL_X
    assert run.frames(segments) >= GOAL_X - power_on.emulator_state[0]
    shown = msgspec.msgpack.decode((tas.output / "screen.movie").read_bytes(), type=Movie)
    assert (shown.cartridge, shown.version) == ("retrospeedlab.engine.demo.walk.cartridge", "1.0.0")
    assert len(decode(shown.frames)) == run.frames(segments)
    assert (tas.output / "screen.mp4").stat().st_size > 0
    assert (tas.output / "run.mp4").stat().st_size > 0
    screened = tas.feed.screened["run"]
    assert screened is not None and screened["part"] == FULL_RUN
    assert tas.feed.learned.sprites[0]["name"] == "dot"


def test_the_beam_scout_walks_the_demo_dot_to_its_goal(tmp_path: Path) -> None:
    config = write_config(tmp_path)
    start = workers.worker_runner(WalkWrapper, config).power_on()

    searched = workers.beam(WalkWrapper, config, start, 1, 30.0, tmp_path / "live").searched

    assert searched.crossings and searched.crossings[0].won
    assert (tmp_path / "live" / "1.jpg").is_file()


def test_the_vision_scout_is_told_the_goal_and_what_the_lab_knows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = write_config(tmp_path)
    mechanics = "[{title: Walk, text: Right walks.}]"
    (tmp_path / "knowledge.yaml").write_text(
        f"{{mechanics: {mechanics}, player: null, enemies: [], powerups: [], levels: [], ram: []}}"
    )
    asked: list[tuple[str, str]] = []

    def vision_search(runner: SegmentRunner, start: Start, goal: str, notes: str, live: WorkerLive | None) -> Searched:
        asked.append((goal, notes))
        return Searched([], None)

    monkeypatch.setattr(workers, "vision_search", vision_search)
    start = workers.worker_runner(WalkWrapper, config).power_on()

    workers.vision(WalkWrapper, config, start, 1, None)

    assert asked == [("Reach the goal", "- Walk: Right walks.")]
