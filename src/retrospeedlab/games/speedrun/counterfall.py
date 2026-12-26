from dataclasses import dataclass
from typing import ClassVar

from retrospeedlab.games.counterfall.areas import AREAS
from retrospeedlab.games.counterfall.boss import MAX_HP
from retrospeedlab.games.counterfall.codes import DYING, STORY, TITLE, WON
from retrospeedlab.games.counterfall.layout import (
    AREA,
    BELLS_RUNG,
    BOSS_HP,
    DEATHS,
    GATE_OPEN,
    GLASS_BROKEN,
    GLASS_BYTES,
    GRAVITY,
    GROUNDED,
    HERO_X,
    HERO_Y,
    MODE,
    PLATES,
    ROOM,
    ROOMS_SEEN,
)
from retrospeedlab.games.counterfall.tuning import SUBPIXELS
from retrospeedlab.games.counterfall.world_map import BOSS_ROOM, FINAL_AREA
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 4
ROOM_PROGRESS = 4096
BELL_PROGRESS = 512
FEAT_PROGRESS = 256
BOSS_HIT_PROGRESS = 2048
ROOMS_PER_AREA = 16
SIGN_BIT_16 = 0x8000

ACTIONS: dict[str, Press] = {
    "run right": held("RIGHT", FRAMES_PER_DECISION),
    "run left": held("LEFT", FRAMES_PER_DECISION),
    "wait": held("", FRAMES_PER_DECISION),
    "flip": tapped("A", "", FRAMES_PER_DECISION),
    "flip right": tapped("A", "RIGHT", FRAMES_PER_DECISION),
    "flip left": tapped("A", "LEFT", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def signed(low: int, high: int) -> int:
    value = low | high << 8
    return value - 0x10000 if value & SIGN_BIT_16 else value


def bits(values: list[int]) -> int:
    return sum(bin(value).count("1") for value in values)


@dataclass(frozen=True)
class CounterfallRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "stage": Shown("Area", True),
        "room": Shown("Room", True),
        "deaths": Shown("Deaths", False),
        "x": Shown("X", False),
        "y": Shown("Y", False),
    }
    mode: int = ram(MODE)
    area: int = ram(AREA)
    room: int = ram(ROOM)
    x: list[int] = ram_array(HERO_X, 2)
    y: list[int] = ram_array(HERO_Y, 2)
    gravity: int = ram(GRAVITY)
    grounded: int = ram(GROUNDED)
    deaths: list[int] = ram_array(DEATHS, 2)
    seen: list[int] = ram_array(ROOMS_SEEN, 2)
    bells: list[int] = ram_array(BELLS_RUNG, 2)
    plates: int = ram(PLATES)
    gate: int = ram(GATE_OPEN)
    glass: list[int] = ram_array(GLASS_BROKEN, GLASS_BYTES)
    boss_hp: int = ram(BOSS_HP)

    def describe(self) -> dict[str, int]:
        return {
            "stage": self.area,
            "room": self.room,
            "deaths": self.deaths[0] | self.deaths[1] << 8,
        }

    def position(self) -> Position | None:
        if not self.playing() or self.failed() or self.finished():
            return None
        x, y = signed(*self.x) // SUBPIXELS, signed(*self.y) // SUBPIXELS
        return Position(
            area=self.area * ROOMS_PER_AREA + self.room,
            x=max(0, x),
            y=max(0, y),
            height=0,
            airborne=not self.grounded,
        )

    def level(self) -> int:
        return self.area

    def progress(self) -> int:
        feats = bits([self.plates, self.gate, *self.glass])
        boss_hits = MAX_HP - self.boss_hp if self.area == FINAL_AREA and self.room == BOSS_ROOM else 0
        return (
            bits(self.seen) * ROOM_PROGRESS
            + bits(self.bells) * BELL_PROGRESS
            + feats * FEAT_PROGRESS
            + boss_hits * BOSS_HIT_PROGRESS
        )

    def dynamics(self) -> tuple[int, ...]:
        return self.gravity, self.grounded, self.plates, self.gate

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode == DYING

    def finished(self) -> bool:
        return self.mode in WON


class TheCrown(Stage[CounterfallRam]):
    goal = "Defeat the Mawsprocket"
    number = 5
    following = None


class GlassFlues(Stage[CounterfallRam]):
    goal = "Clear Glass Flues"
    number = 4
    following = TheCrown


class GrinderHalls(Stage[CounterfallRam]):
    goal = "Clear Grinder Halls"
    number = 3
    following = GlassFlues


class BeltMills(Stage[CounterfallRam]):
    goal = "Clear Belt Mills"
    number = 2
    following = GrinderHalls


class BallastYard(Stage[CounterfallRam]):
    goal = "Clear Ballast Yard"
    number = 1
    following = BeltMills


class SumpCellars(Stage[CounterfallRam]):
    goal = "Clear Sump Cellars"
    number = 0
    following = BallastYard


class CounterfallMenu(Menu[CounterfallRam]):
    first_stage = SumpCellars


STAGE_CLASSES = (SumpCellars, BallastYard, BeltMills, GrinderHalls, GlassFlues, TheCrown)


class Wrapper(StateMachineGymWrapper[CounterfallRam]):
    start_state_cls = CounterfallMenu
    state_classes = (CounterfallMenu, *STAGE_CLASSES)
    ram_info_cls = CounterfallRam
    action_table = ACTION_TABLE
    levels = tuple((area.name.title(), (stage,)) for area, stage in zip(AREAS, STAGE_CLASSES, strict=True))
