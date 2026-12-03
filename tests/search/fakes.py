from collections.abc import Callable
from concurrent.futures import Executor, Future
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from retrospeedlab.engine.collection import DEMO_COLLECTION
from retrospeedlab.engine.console import Console
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.events import Unpublished
from retrospeedlab.search.ram import RamInfo, Shown, ram
from retrospeedlab.search.route.route_map import RouteMap
from retrospeedlab.search.settings import GameSettings
from retrospeedlab.search.speedrun.search_events import SearchEvents
from retrospeedlab.search.states.state import State

FRAME_RATE = 60.0
FAKE_VERSION = "1.0.0"
NO_EVENTS = SearchEvents(Unpublished(), "walk", "1.0.0", 60.0)
SAVING_SCRIPT = [(3, 0), (3, 1), (3, 2), (3, 5), (3, 6), (3, 6), (3, 6), (3, 6)]
FAKE_BUTTONS = ["A", "START"]
FAKE_GAME = GameSettings("walk", 1, "Walk", FAKE_VERSION, "DEMO", "games.fake.cartridge")


@dataclass
class RecordedEvents:
    published: list[tuple[str, str, dict[str, Any]]] = field(default_factory=list[tuple[str, str, dict[str, Any]]])

    def publish(self, topic: str, key: str, payload: dict[str, Any]) -> None:
        self.published.append((topic, key, payload))


class IdlePool(Executor):
    def submit[**P, T](self, fn: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs) -> Future[T]:
        return Future()


class SyncPool(Executor):
    def submit[**P, T](self, fn: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs) -> Future[T]:
        future: Future[T] = Future()
        try:
            future.set_result(fn(*args, **kwargs))
        except Exception as error:
            future.set_exception(error)
        return future


class RecordingPool(Executor):
    def __init__(self) -> None:
        self.jobs: list[tuple[object, ...]] = []
        self.futures: list[Future[Any]] = []

    def submit[**P, T](self, fn: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs) -> Future[T]:
        future: Future[T] = Future()
        self.jobs.append(args)
        self.futures.append(future)
        return future


@dataclass
class PublishedMetadata:
    sections: list[tuple[str, dict[str, Any]]] = field(default_factory=list[tuple[str, dict[str, Any]]])

    def publish(self, section: str, values: dict[str, Any]) -> None:
        self.sections.append((section, values))

    def values(self) -> list[dict[str, Any]]:
        return [values for _, values in self.sections]


@dataclass
class FakeRam(RamInfo):
    shown = {"lives": Shown("Lives", False), "score": Shown("Score", False)}
    lives: int = ram(0)
    score: int = ram(1)

    def describe(self) -> dict[str, int]:
        return {"lives": self.lives, "score": self.score}


class Survive(State[FakeRam]):
    goal = "Survive"

    def _reward(self) -> float:
        return float(self.ram.score)

    def _terminated(self) -> bool:
        return self.ram.lives == 0

    def _won(self) -> bool:
        return self.ram.score >= 9

    def _next(self) -> type[State[FakeRam]] | None:
        return Boss if self.ram.score == 5 else None


class Boss(State[FakeRam]):
    goal = "Beat the boss"

    def _won(self) -> bool:
        return self.ram.score >= 7


def saved_state(position: int) -> bytes:
    return bytes([position])


class FakeCartridge:
    TITLE = "Fake"
    VERSION = FAKE_VERSION
    RAM_SIZE = 2
    SPRITES: dict[str, tuple[int, int, int, int, int]] = {}

    def __init__(self, advance: Callable[[], None]) -> None:
        self.advance = advance

    def reset(self, ram: bytearray, unlocked: bool) -> None:
        return None

    def step(self, ram: bytearray, buttons: tuple[bool, ...]) -> None:
        self.advance()

    def draw(self, ram: bytes) -> None:
        return None

    def level(self, ram: bytes) -> int:
        return 0

    def won(self, ram: bytes) -> bool:
        return False

    def endless(self, ram: bytes) -> bool:
        return False

    def hero(self, ram: bytes) -> tuple[int, int, int] | None:
        return None

    def camera(self, ram: bytes) -> tuple[int, int]:
        return (0, 0)

    def dead(self, ram: bytes) -> bool:
        return False


class FakeEmulator(Console):
    def __init__(self, script: list[tuple[int, int]]) -> None:
        self.name = "games.fake.cartridge"
        self.version = FAKE_VERSION
        self.buttons = FAKE_BUTTONS
        self.ram = bytearray()
        self.cartridge = FakeCartridge(lambda: None)
        self.script = script
        self.position = 0
        self.pressed: list[NDArray[np.integer]] = []

    def reset(self) -> None:
        self.position = 0

    def step(self, buttons: NDArray[np.integer]) -> None:
        self.pressed.append(np.asarray(buttons))
        self.position = min(self.position + 1, len(self.script) - 1)

    def state(self) -> bytes:
        return b"emulator"

    def restore(self, state: bytes) -> None:
        return None

    def get_ram(self) -> NDArray[np.uint8]:
        return np.asarray(self.script[self.position], dtype=np.uint8)

    def get_screen(self) -> NDArray[np.uint8]:
        return np.zeros((4, 4, 3), np.uint8)


class SavingEmulator(FakeEmulator):
    def __init__(self, script: list[tuple[int, int]]) -> None:
        super().__init__(script)
        self.cartridge = FakeCartridge(self._advance)

    def state(self) -> bytes:
        return saved_state(self.position)

    def restore(self, state: bytes) -> None:
        self.position = state[0]

    def _advance(self) -> None:
        self.position = min(self.position + 1, len(self.script) - 1)


class FakeWrapper(StateMachineGymWrapper[FakeRam]):
    start_state_cls = Survive
    state_classes = (Survive, Boss)
    ram_info_cls = FakeRam
    action_table = np.array([[[1, 0]], [[0, 1]]], dtype=np.int8)
    levels = ()


def fake_environment(tmp_path: Path, script: list[tuple[int, int]]) -> FakeWrapper:
    return FakeWrapper(FakeEmulator(script), fake_routes(tmp_path))


def saving_environment(tmp_path: Path) -> FakeWrapper:
    return FakeWrapper(SavingEmulator(SAVING_SCRIPT), fake_routes(tmp_path))


def fake_routes(tmp_path: Path) -> RouteMap:
    return RouteMap(tmp_path / "route.json")


def write_config(tmp_path: Path) -> Path:
    config_path = tmp_path / "config.yaml"
    (tmp_path / "hints.json").write_text("[]")
    config_path.write_text(
        "\n".join(
            [
                f"paths: {{collection: '{DEMO_COLLECTION}', models: models, cache: cache, lab_run: lab-run}}",
                "training: {game: walk}",
                "ui: {enable: false, live: true, release: local}",
                "agent: {traces: null}",
                "events: {kafka: null}",
                "video: {encoder: libx264, max_encoders: 2}",
                "speedrun:",
                "  scouts: 1",
                "  backtrackers: 0",
                "  beam_scouts: 0",
                "  vision_scouts: 0",
                "  polishers: 1",
                "  segment_seconds: 0.05",
                "  policy: false",
                "  policy_emulators: 1",
                "  turn: null",
            ]
        ),
        encoding="utf-8",
    )
    return config_path
