from dataclasses import dataclass
from string import capwords
from typing import ClassVar

from retrospeedlab.games.sluicewell.codes import INTRO, JAM, PLAY, STORY, TITLE, WON
from retrospeedlab.games.sluicewell.layout import BUMPS, ENDLESS, HOLES, LOCK, MODE, ROWS_CLEARED, STACK, TIMER, WATER
from retrospeedlab.games.sluicewell.locks import LOCKS
from retrospeedlab.games.sluicewell.tuning import NOTCHES_PER_ROW
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

TAP_FRAMES = 2
MOST_TAPS = 5
FRAMES_PER_PLACEMENT = TAP_FRAMES * MOST_TAPS
TURN_TAPS: dict[int, tuple[str, ...]] = {0: (), 1: ("A",), 2: ("A", "A"), 3: ("B",)}
SHIFTS = range(-MOST_TAPS, MOST_TAPS + 1)
ROW_PROGRESS = 1024
QUALITY = ROW_PROGRESS - 1
HOLE_COST = 40
BUMP_COST = 6
HEIGHT_COST = 10
CELL_PIXELS = 16
HOLE_PIXELS = 8
HOLE_CAP = 15
LOCK_MODES = frozenset({INTRO, PLAY})


def tap(turns: tuple[str, ...], shift: int, index: int, last: bool) -> str:
    side = "LEFT" if shift < 0 else "RIGHT"
    names = [*turns[index : index + 1], *([side] if index < abs(shift) else []), *(["UP"] if last else [])]
    return "+".join(names)


def placement(turn: int, shift: int) -> Press:
    turns = TURN_TAPS[turn]
    taps = max(len(turns), abs(shift), 1)
    frames = [press for index in range(taps) for press in (tap(turns, shift, index, index == taps - 1), "")]
    return tuple(frames) + held("", FRAMES_PER_PLACEMENT - len(frames))


def placement_name(turn: int, shift: int) -> str:
    return f"turn {turn} shift {shift:+d}"


ACTIONS: dict[str, Press] = {
    "start": ("START",) + held("", FRAMES_PER_PLACEMENT - 1),
    **{placement_name(turn, shift): placement(turn, shift) for turn in TURN_TAPS for shift in SHIFTS},
}
ACTION_TABLE = action_table(ACTIONS)


@dataclass(frozen=True)
class SluicewellRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "lock": Shown("Lock", True),
        "rows": Shown("Rows", False),
        "quota": Shown("Quota", False),
        "water": Shown("Water", False),
        "stack": Shown("Stack", False),
        "holes": Shown("Holes", False),
    }
    mode: int = ram(MODE)
    lock: int = ram(LOCK)
    endless: int = ram(ENDLESS)
    rows: int = ram(ROWS_CLEARED)
    water: int = ram(WATER)
    stack: int = ram(STACK)
    holes: int = ram(HOLES)
    bumps: int = ram(BUMPS)
    timer: list[int] = ram_array(TIMER, 3)

    def quota(self) -> int:
        return LOCKS[self.lock].quota if self.lock < len(LOCKS) else 0

    def water_rows(self) -> int:
        return (self.water + NOTCHES_PER_ROW - 1) // NOTCHES_PER_ROW

    def describe(self) -> dict[str, int]:
        return {
            "lock": self.lock,
            "rows": self.rows,
            "quota": self.quota(),
            "water": self.water_rows(),
            "stack": self.stack,
            "holes": self.holes,
        }

    def in_lock(self) -> bool:
        return not self.endless and self.lock < len(LOCKS) and self.mode in LOCK_MODES

    def position(self) -> Position | None:
        if not self.in_lock():
            return None
        rows = min(self.rows, self.quota()) * CELL_PIXELS
        return Position(self.lock, rows, self.stack * CELL_PIXELS, min(self.holes, HOLE_CAP) * HOLE_PIXELS, False)

    def level(self) -> int:
        return self.lock

    def quality(self) -> int:
        cost = self.holes * HOLE_COST + self.bumps * BUMP_COST + self.stack * HEIGHT_COST
        return QUALITY - min(QUALITY, cost)

    def progress(self) -> int:
        if not self.in_lock() or self.mode != PLAY:
            return 0
        return min(self.rows, self.quota()) * ROW_PROGRESS + self.quality()

    def dynamics(self) -> tuple[int, ...]:
        return (self.water_rows(),)

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode == JAM

    def finished(self) -> bool:
        return self.mode in WON


class FloodGateLock(Stage[SluicewellRam]):
    goal = "Break through the Flood Gate"
    number = 5
    following = None


class HeronCutLock(Stage[SluicewellRam]):
    goal = "Clear the Heron Cut"
    number = 4
    following = FloodGateLock


class OldWeirLock(Stage[SluicewellRam]):
    goal = "Clear the Old Weir"
    number = 3
    following = HeronCutLock


class TanneryLock(Stage[SluicewellRam]):
    goal = "Clear the Tannery lock"
    number = 2
    following = OldWeirLock


class ReedgateLock(Stage[SluicewellRam]):
    goal = "Clear the Reedgate"
    number = 1
    following = TanneryLock


class MillraceLock(Stage[SluicewellRam]):
    goal = "Clear the Millrace"
    number = 0
    following = ReedgateLock


class SluicewellMenu(Menu[SluicewellRam]):
    first_stage = MillraceLock


STAGE_CLASSES = (MillraceLock, ReedgateLock, TanneryLock, OldWeirLock, HeronCutLock, FloodGateLock)


class Wrapper(StateMachineGymWrapper[SluicewellRam]):
    start_state_cls = SluicewellMenu
    state_classes = (SluicewellMenu, *STAGE_CLASSES)
    ram_info_cls = SluicewellRam
    action_table = ACTION_TABLE
    levels = tuple((capwords(lock.name), (stage,)) for lock, stage in zip(LOCKS, STAGE_CLASSES, strict=True))
