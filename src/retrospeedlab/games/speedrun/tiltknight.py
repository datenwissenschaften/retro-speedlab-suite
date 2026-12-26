from dataclasses import dataclass
from string import capwords
from typing import ClassVar

from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.games.tiltknight.board import Box
from retrospeedlab.games.tiltknight.codes import DROP, INTRO, LIFT, OVER, PLAY, PLUNGE, STORY, TITLE, WON
from retrospeedlab.games.tiltknight.layout import (
    BALL_VY,
    BALL_X,
    BALL_Y,
    BELL_HP,
    BELL_X,
    ENDLESS,
    FLOOR,
    LIFT_CALLED,
    LIT,
    MODE,
    PLUNGER,
    TILT,
    TOP_FLOOR,
)
from retrospeedlab.games.tiltknight.stage import campaign_playfield
from retrospeedlab.games.tiltknight.tables import BELFRY_FLOOR, FLOOR_NAMES, TABLES
from retrospeedlab.games.tiltknight.targets import next_shield
from retrospeedlab.games.tiltknight.tuning import BELL_MAX_HP, BELL_Y, FIELD_MIDDLE, SUB
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 4
SHIELD_PROGRESS = 512
FLOOR_PROGRESS = 16 * SHIELD_PROGRESS
FAR_AWAY = 320
SPREAD = 2
HEIGHT_SPREAD = 4
LIT_PIXELS = 8
LANE_PIXELS = 24
LANES = 4
FIELD_HEIGHT = 240
SIGN_BIT = 0x80
CHARGE_STEP = 8
CLIMBING = frozenset({INTRO, PLUNGE, PLAY})
PLAYFIELDS = tuple(campaign_playfield(index) for index in range(len(TABLES)))
TARGET_SPOTS = tuple(tuple(shield.middle() for shield in playfield.table.shields()) for playfield in PLAYFIELDS)

ACTIONS: dict[str, Press] = {
    "wait": held("", FRAMES_PER_DECISION),
    "left flipper": held("LEFT", FRAMES_PER_DECISION),
    "right flipper": held("A", FRAMES_PER_DECISION),
    "both flippers": held("LEFT+A", FRAMES_PER_DECISION),
    "nudge": tapped("B", "", FRAMES_PER_DECISION),
    "pull plunger": held("DOWN", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def pair(values: list[int]) -> int:
    return values[0] | values[1] << 8


def center(box: Box) -> tuple[int, int]:
    return (box[0] + box[2]) // 2, (box[1] + box[3]) // 2


def nearness(spot: tuple[int, int], goals: list[tuple[int, int]]) -> int:
    if not goals:
        return 0
    return max(0, FAR_AWAY - min(abs(x - spot[0]) + abs(y - spot[1]) for x, y in goals))


def goals(storey: int, lit_mask: int, bell_x: int) -> list[tuple[int, int]]:
    playfield = PLAYFIELDS[storey]
    spots = TARGET_SPOTS[storey]
    aimed = next_shield(lit_mask & playfield.full)
    if aimed < len(spots):
        return [spots[aimed]]
    ramp = playfield.table.ramp
    return [(bell_x, BELL_Y)] if ramp is None else [center(ramp.sensor)]


@dataclass(frozen=True)
class TiltknightRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "floor": Shown("Floor", True),
        "lit": Shown("Shields lit", False),
        "needed": Shown("Shields needed", False),
        "bell": Shown("Bell Tyrant", False),
        "tilt": Shown("Tilt", False),
        "height": Shown("Ball height", False),
    }
    mode: int = ram(MODE)
    floor: int = ram(FLOOR)
    top_floor: int = ram(TOP_FLOOR)
    endless: int = ram(ENDLESS)
    lit_mask: int = ram(LIT)
    called: int = ram(LIFT_CALLED)
    bell_hp: int = ram(BELL_HP)
    bell_x: int = ram(BELL_X)
    tilt: int = ram(TILT)
    plunger: int = ram(PLUNGER)
    ball_x: list[int] = ram_array(BALL_X, 2)
    ball_y: list[int] = ram_array(BALL_Y, 2)
    ball_vy: list[int] = ram_array(BALL_VY, 2)

    def storey(self) -> int:
        return min(self.floor, BELFRY_FLOOR)

    def at_belfry(self) -> bool:
        return self.storey() == BELFRY_FLOOR

    def needed(self) -> int:
        return PLAYFIELDS[self.storey()].targets

    def lit(self) -> int:
        return bin(self.lit_mask & PLAYFIELDS[self.storey()].full).count("1")

    def bell_left(self) -> int:
        return min(self.bell_hp, BELL_MAX_HP) if self.at_belfry() else 0

    def ball(self) -> tuple[int, int]:
        return pair(self.ball_x) // SUB, pair(self.ball_y) // SUB

    def describe(self) -> dict[str, int]:
        return {
            "floor": self.storey(),
            "lit": self.lit(),
            "needed": self.needed(),
            "bell": self.bell_left(),
            "tilt": self.tilt,
            "height": max(0, FIELD_HEIGHT - self.ball()[1]),
        }

    def goals(self) -> list[tuple[int, int]]:
        return goals(self.storey(), self.lit_mask, self.bell_x)

    def done(self) -> int:
        if self.at_belfry():
            return (BELL_MAX_HP - self.bell_left()) * (self.needed() + 1) + self.lit()
        return self.lit() + min(1, self.called)

    def in_play(self) -> bool:
        return not self.endless and self.mode in CLIMBING | {LIFT}

    def progress(self) -> int:
        if not self.in_play():
            return 0
        floors = self.storey() * FLOOR_PROGRESS
        if self.mode == LIFT:
            return floors + FLOOR_PROGRESS
        if self.mode == PLUNGE:
            return floors + self.done() * SHIELD_PROGRESS + self.plunger
        return floors + self.done() * SHIELD_PROGRESS + nearness(self.ball(), self.goals())

    def position(self) -> Position | None:
        if not self.in_play():
            return None
        x, y = self.ball()
        return Position(self.storey(), x // SPREAD, self.done() * LIT_PIXELS, y // HEIGHT_SPREAD, self.mode == PLAY)

    def level(self) -> int:
        return min(self.top_floor, BELFRY_FLOOR)

    def dynamics(self) -> tuple[int, ...]:
        lane = max(-LANES, min(LANES, (self.ball()[0] - FIELD_MIDDLE) // LANE_PIXELS))
        return int(bool(self.ball_vy[1] & SIGN_BIT)), lane, self.plunger // CHARGE_STEP

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode in (DROP, OVER)

    def finished(self) -> bool:
        return self.mode in WON


class BellTyrant(Stage[TiltknightRam]):
    goal = "Ring down the Bell Tyrant"
    number = 6
    following = None


class RookeryFloor(Stage[TiltknightRam]):
    goal = "Climb out of the RookeryFloor"
    number = 5
    following = BellTyrant


class ClockLoftFloor(Stage[TiltknightRam]):
    goal = "Climb out of the Clock Loft"
    number = 4
    following = RookeryFloor


class MapLibraryFloor(Stage[TiltknightRam]):
    goal = "Climb out of the Map Library"
    number = 3
    following = ClockLoftFloor


class ArmoryFloor(Stage[TiltknightRam]):
    goal = "Climb out of the ArmoryFloor"
    number = 2
    following = MapLibraryFloor


class SculleryFloor(Stage[TiltknightRam]):
    goal = "Climb out of the SculleryFloor"
    number = 1
    following = ArmoryFloor


class RootCellarFloor(Stage[TiltknightRam]):
    goal = "Climb out of the Root Cellar"
    number = 0
    following = SculleryFloor


class TiltknightMenu(Menu[TiltknightRam]):
    first_stage = RootCellarFloor


STAGE_CLASSES = (RootCellarFloor, SculleryFloor, ArmoryFloor, MapLibraryFloor, ClockLoftFloor, RookeryFloor, BellTyrant)


class Wrapper(StateMachineGymWrapper[TiltknightRam]):
    start_state_cls = TiltknightMenu
    state_classes = (TiltknightMenu, *STAGE_CLASSES)
    ram_info_cls = TiltknightRam
    action_table = ACTION_TABLE
    levels = tuple((capwords(name), (stage,)) for name, stage in zip(FLOOR_NAMES, STAGE_CLASSES, strict=True))
