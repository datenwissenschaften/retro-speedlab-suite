from dataclasses import dataclass
from typing import ClassVar

from retrospeedlab.games.cinderhook.boss import MAX_HP
from retrospeedlab.games.cinderhook.codes import DYING, STORY, TITLE, WON
from retrospeedlab.games.cinderhook.layout import (
    BOSS_HP,
    DEATHS,
    FURTHEST,
    GROUNDED,
    HERO_X,
    HERO_Y,
    LIT,
    MODE,
    ROPE,
    STAGE,
    TIMER,
    WICK,
)
from retrospeedlab.games.cinderhook.stages import BOSS_STAGE, STAGES
from retrospeedlab.games.cinderhook.tuning import SUBPIXELS
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, repressed, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 4
BRAZIER_PROGRESS = 64
BOSS_HIT_PROGRESS = 4096
WICK_BUCKET = 512
SIGN_BIT_16 = 0x8000

ACTIONS: dict[str, Press] = {
    "run right": held("RIGHT", FRAMES_PER_DECISION),
    "run left": held("LEFT", FRAMES_PER_DECISION),
    "wait": held("", FRAMES_PER_DECISION),
    "jump right": held("B+RIGHT", FRAMES_PER_DECISION),
    "hook right": repressed("A", "RIGHT", FRAMES_PER_DECISION),
    "hook steep": repressed("A", "UP+RIGHT", FRAMES_PER_DECISION),
    "hook low": repressed("A", "DOWN+RIGHT", FRAMES_PER_DECISION),
    "hook left": repressed("A", "LEFT", FRAMES_PER_DECISION),
    "swing right": held("A+RIGHT", FRAMES_PER_DECISION),
    "swing left": held("A+LEFT", FRAMES_PER_DECISION),
    "swing": held("A", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def signed(low: int, high: int) -> int:
    value = low | high << 8
    return value - 0x10000 if value & SIGN_BIT_16 else value


@dataclass(frozen=True)
class CinderhookRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "stage": Shown("Stage", True),
        "deaths": Shown("Deaths", False),
        "fuse": Shown("Fuse", False),
        "braziers": Shown("Braziers lit", False),
        "boss_hp": Shown("Douser HP", False),
        "x": Shown("X", False),
        "y": Shown("Y", False),
    }
    mode: int = ram(MODE)
    stage: int = ram(STAGE)
    x: list[int] = ram_array(HERO_X, 3)
    y: list[int] = ram_array(HERO_Y, 2)
    rope: int = ram(ROPE)
    grounded: int = ram(GROUNDED)
    wick: list[int] = ram_array(WICK, 2)
    deaths: list[int] = ram_array(DEATHS, 2)
    timer: list[int] = ram_array(TIMER, 3)
    furthest: list[int] = ram_array(FURTHEST, 2)
    lit: list[int] = ram_array(LIT, 2)
    boss_hp: int = ram(BOSS_HP)

    def describe(self) -> dict[str, int]:
        return {
            "stage": self.stage,
            "deaths": self.deaths[0] | self.deaths[1] << 8,
            "fuse": (self.wick[0] | self.wick[1] << 8) // SUBPIXELS,
            "braziers": bin(self.lit[0] | self.lit[1] << 8).count("1"),
            "boss_hp": self.boss_hp,
        }

    def position(self) -> Position | None:
        if not self.playing() or self.failed() or self.finished():
            return None
        x = (self.x[0] | self.x[1] << 8 | self.x[2] << 16) // SUBPIXELS
        y = signed(*self.y) // SUBPIXELS
        return Position(area=self.stage, x=max(0, x), y=max(0, y), height=0, airborne=not self.grounded)

    def level(self) -> int:
        return self.stage

    def progress(self) -> int:
        if self.stage == BOSS_STAGE:
            return (MAX_HP - self.boss_hp) * BOSS_HIT_PROGRESS
        braziers = bin(self.lit[0] | self.lit[1] << 8).count("1")
        return (self.furthest[0] | self.furthest[1] << 8) + braziers * BRAZIER_PROGRESS

    def dynamics(self) -> tuple[int, ...]:
        return self.rope, self.grounded, (self.wick[0] | self.wick[1] << 8) // WICK_BUCKET

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode == DYING

    def finished(self) -> bool:
        return self.mode in WON


class DouserSpire(Stage[CinderhookRam]):
    goal = "Defeat the Douser"
    number = 5
    following = None


class StormBelfry(Stage[CinderhookRam]):
    goal = "Clear Storm Belfry"
    number = 4
    following = DouserSpire


class BellowsYard(Stage[CinderhookRam]):
    goal = "Clear Bellows Yard"
    number = 3
    following = StormBelfry


class GutterworksStage(Stage[CinderhookRam]):
    goal = "Clear Gutterworks"
    number = 2
    following = BellowsYard


class LanternLane(Stage[CinderhookRam]):
    goal = "Clear Lantern Lane"
    number = 1
    following = GutterworksStage


class KilnRoofs(Stage[CinderhookRam]):
    goal = "Clear Kiln Roofs"
    number = 0
    following = LanternLane


class CinderhookMenu(Menu[CinderhookRam]):
    first_stage = KilnRoofs


STAGE_CLASSES = (KilnRoofs, LanternLane, GutterworksStage, BellowsYard, StormBelfry, DouserSpire)


class Wrapper(StateMachineGymWrapper[CinderhookRam]):
    start_state_cls = CinderhookMenu
    state_classes = (CinderhookMenu, *STAGE_CLASSES)
    ram_info_cls = CinderhookRam
    action_table = ACTION_TABLE
    levels = tuple((course.name.title(), (stage,)) for course, stage in zip(STAGES, STAGE_CLASSES, strict=True))
