from dataclasses import dataclass
from functools import lru_cache
from string import capwords
from typing import ClassVar

from retrospeedlab.games.floeporter.board import DIRECTIONS, distance, push_end, solved, stuck
from retrospeedlab.games.floeporter.codes import CLEAR, CRATE, DOCK, INTRO, KIND_MASK, PLAY, STORY, TITLE, WATER, WON
from retrospeedlab.games.floeporter.floes import FLOE_NAMES, FLOES
from retrospeedlab.games.floeporter.layout import ENDLESS, FLOE, GRID, MODE, MOVES, PAR, PORTER, ROOM
from retrospeedlab.games.floeporter.tuning import CELLS, COLUMNS, STEP_FRAMES, TILE
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = STEP_FRAMES
ROOM_PROGRESS = 1 << 14
DOCK_PROGRESS = 1 << 10
NEAR = 24
CRATE_WEIGHT = 8
ROOM_STARTS = tuple(sum(len(floe.rooms) for floe in FLOES[:index]) for index in range(len(FLOES)))
PLAY_MODES = frozenset({INTRO, PLAY, CLEAR})
CACHED_BOARDS = 4096

ACTIONS: dict[str, Press] = {
    "up": held("UP", FRAMES_PER_DECISION),
    "down": held("DOWN", FRAMES_PER_DECISION),
    "left": held("LEFT", FRAMES_PER_DECISION),
    "right": held("RIGHT", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def nearest(spot: int, targets: list[int]) -> int:
    return min((distance(spot, target) for target in targets), default=NEAR)


@lru_cache(maxsize=CACHED_BOARDS)
def blocked(board: bytes) -> bool:
    return not solved(board) and stuck(board)


def closeness(board: bytearray, crate: int, docks: list[int]) -> int:
    if any(push_end(board, crate, direction) in docks for direction in DIRECTIONS):
        return NEAR
    return NEAR - min(NEAR, nearest(crate, docks))


@dataclass(frozen=True)
class FloeporterRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "floe": Shown("Floe", True),
        "room": Shown("Room", True),
        "moves": Shown("Moves", False),
        "par": Shown("Par", False),
        "home": Shown("Crates home", False),
        "cracked": Shown("Ice cracked", False),
    }
    mode: int = ram(MODE)
    floe: int = ram(FLOE)
    room: int = ram(ROOM)
    endless: int = ram(ENDLESS)
    porter: int = ram(PORTER)
    moves: int = ram(MOVES)
    par: int = ram(PAR)
    grid: list[int] = ram_array(GRID, CELLS)

    def campaign(self) -> bool:
        return not self.endless and self.floe < len(FLOES) and self.room < len(FLOES[self.floe].rooms)

    def room_number(self) -> int:
        return ROOM_STARTS[self.floe] + self.room if self.campaign() else 0

    def board(self) -> bytearray:
        board = bytearray(GRID + CELLS)
        board[GRID:] = bytes(self.grid)
        board[PORTER] = min(self.porter, CELLS - 1)
        return board

    def crates(self) -> list[int]:
        return [index for index, cell in enumerate(self.grid) if cell & CRATE]

    def free_docks(self) -> list[int]:
        return [index for index, cell in enumerate(self.grid) if cell & KIND_MASK == DOCK and not cell & CRATE]

    def loose(self) -> list[int]:
        return [index for index in self.crates() if self.grid[index] & KIND_MASK != DOCK]

    def home(self) -> int:
        return len(self.crates()) - len(self.loose())

    def cracked(self) -> int:
        return sum(1 for cell in self.grid if cell & KIND_MASK == WATER)

    def guide(self) -> int:
        board, docks, loose = self.board(), self.free_docks(), self.loose()
        crates = sum(closeness(board, crate, docks) for crate in loose) * CRATE_WEIGHT
        return crates + NEAR - min(NEAR, nearest(board[PORTER], loose))

    def in_play(self) -> bool:
        return self.campaign() and self.mode in PLAY_MODES

    def progress(self) -> int:
        if not self.in_play():
            return 0
        rooms = self.room_number() * ROOM_PROGRESS
        if self.mode == CLEAR:
            return rooms + ROOM_PROGRESS
        return rooms + self.home() * DOCK_PROGRESS + self.guide()

    def describe(self) -> dict[str, int]:
        return {
            "floe": self.floe,
            "room": self.room,
            "moves": self.moves,
            "par": self.par,
            "home": self.home(),
            "cracked": self.cracked(),
        }

    def position(self) -> Position | None:
        if not self.in_play() or self.porter >= CELLS:
            return None
        row, column = divmod(self.porter, COLUMNS)
        return Position(self.room_number(), column * TILE, row * TILE, self.home() * TILE, False)

    def level(self) -> int:
        return self.floe

    def dynamics(self) -> tuple[int, ...]:
        return *self.crates(), self.cracked()

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        if not self.campaign() or self.mode != PLAY:
            return False
        return blocked(bytes(self.board()))

    def finished(self) -> bool:
        return self.mode in WON


class TheThaw(Stage[FloeporterRam]):
    goal = "Deliver every crate in the Thaw"
    number = 6
    following = None


class LongDark(Stage[FloeporterRam]):
    goal = "Cross the Long Dark"
    number = 5
    following = TheThaw


class BrittleReach(Stage[FloeporterRam]):
    goal = "Cross Brittle Reach"
    number = 4
    following = LongDark


class CargoNarrows(Stage[FloeporterRam]):
    goal = "Cross Cargo Narrows"
    number = 3
    following = BrittleReach


class CrackwaterFloe(Stage[FloeporterRam]):
    goal = "Cross CrackwaterFloe"
    number = 2
    following = CargoNarrows


class SnowcombFloe(Stage[FloeporterRam]):
    goal = "Cross SnowcombFloe"
    number = 1
    following = CrackwaterFloe


class FirstFloe(Stage[FloeporterRam]):
    goal = "Cross the First Floe"
    number = 0
    following = SnowcombFloe


class FloeporterMenu(Menu[FloeporterRam]):
    first_stage = FirstFloe


STAGE_CLASSES = (FirstFloe, SnowcombFloe, CrackwaterFloe, CargoNarrows, BrittleReach, LongDark, TheThaw)


class Wrapper(StateMachineGymWrapper[FloeporterRam]):
    start_state_cls = FloeporterMenu
    state_classes = (FloeporterMenu, *STAGE_CLASSES)
    ram_info_cls = FloeporterRam
    action_table = ACTION_TABLE
    levels = tuple((capwords(name), (stage,)) for name, stage in zip(FLOE_NAMES, STAGE_CLASSES, strict=True))
