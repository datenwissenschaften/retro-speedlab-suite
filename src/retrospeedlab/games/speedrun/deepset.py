from dataclasses import dataclass
from typing import ClassVar

from retrospeedlab.games.deepset.boss import MAX_HP
from retrospeedlab.games.deepset.codes import DYING, STORY, TITLE, WON, WORLD
from retrospeedlab.games.deepset.layout import (
    AMMO,
    BOSS_HP,
    DEATHS,
    DEPTH,
    DIVING,
    GROUNDED,
    HERO_X,
    HERO_Y,
    HP,
    MODE,
    TIMER,
)
from retrospeedlab.games.deepset.plans import BOSS_DEPTH, PLANS
from retrospeedlab.games.deepset.tuning import HERO_HEIGHT, HERO_WIDTH, SUBPIXELS, TILE
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, repressed, tapped
from retrospeedlab.games.speedrun.deepset_descent import descent
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 4
BOSS_HIT_PROGRESS = 256
AMMO_BUCKET = 3

ACTIONS: dict[str, Press] = {
    "dive press": repressed("A", "B", FRAMES_PER_DECISION),
    "left": held("LEFT", FRAMES_PER_DECISION),
    "right": held("RIGHT", FRAMES_PER_DECISION),
    "dive": held("B", FRAMES_PER_DECISION),
    "dive left": held("B+LEFT", FRAMES_PER_DECISION),
    "dive right": held("B+RIGHT", FRAMES_PER_DECISION),
    "press": repressed("A", "", FRAMES_PER_DECISION),
    "press left": repressed("A", "LEFT", FRAMES_PER_DECISION),
    "press right": repressed("A", "RIGHT", FRAMES_PER_DECISION),
    "hold": held("A", FRAMES_PER_DECISION),
    "hold left": held("A+LEFT", FRAMES_PER_DECISION),
    "hold right": held("A+RIGHT", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def little_endian(values: list[int]) -> int:
    return sum(value << 8 * index for index, value in enumerate(values))


@dataclass(frozen=True)
class DeepsetRam(CartridgeRam):
    mode: int = ram(MODE)
    depth: int = ram(DEPTH)
    x: list[int] = ram_array(HERO_X, 2)
    y: list[int] = ram_array(HERO_Y, 3)
    grounded: int = ram(GROUNDED)
    diving: int = ram(DIVING)
    ammo: int = ram(AMMO)
    hp: int = ram(HP)
    deaths: list[int] = ram_array(DEATHS, 2)
    timer: list[int] = ram_array(TIMER, 3)
    boss_hp: int = ram(BOSS_HP)

    shown: ClassVar[dict[str, Shown]] = {
        "depth": Shown("Depth", True),
        "hearts": Shown("Hearts", False),
        "mortar": Shown("Mortar", False),
        "deaths": Shown("Deaths", False),
        "gristmother": Shown("Gristmother", False),
        "x": Shown("X", False),
        "y": Shown("Fallen", False),
    }

    def describe(self) -> dict[str, int]:
        return {
            "depth": self.depth,
            "hearts": self.hp,
            "mortar": self.ammo,
            "deaths": little_endian(self.deaths),
            "gristmother": self.boss_hp,
        }

    def pixel_y(self) -> int:
        return little_endian(self.y) // SUBPIXELS

    def position(self) -> Position | None:
        if not self.in_world() or self.failed() or self.finished():
            return None
        x = little_endian(self.x) // SUBPIXELS
        return Position(area=self.depth, x=max(0, x), y=self.pixel_y(), height=0, airborne=not self.grounded)

    def remaining_lives(self) -> int:
        return self.hp

    def level(self) -> int:
        return self.depth

    def progress(self) -> int:
        if not self.in_world():
            return 0
        if self.depth == BOSS_DEPTH:
            return (MAX_HP - self.boss_hp) * BOSS_HIT_PROGRESS
        x = little_endian(self.x) // SUBPIXELS
        return descent(self.depth, x + HERO_WIDTH // 2, self.pixel_y() + HERO_HEIGHT // 2)

    def dynamics(self) -> tuple[int, ...]:
        return self.grounded, self.diving, self.ammo // AMMO_BUCKET

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def in_world(self) -> bool:
        return self.mode in WORLD

    def failed(self) -> bool:
        return self.mode == DYING

    def finished(self) -> bool:
        return self.mode in WON


class BandStage(Stage[DeepsetRam]):
    band_row: ClassVar[int]

    def _cleared(self) -> bool:
        if self.ram.depth != self.number:
            return self.ram.depth > self.number
        return self.ram.in_world() and self.ram.pixel_y() // TILE >= self.band_row


class GristNestStage(Stage[DeepsetRam]):
    goal = "Defeat the Gristmother"
    number = 6
    following = None


class HollowHeartStage(Stage[DeepsetRam]):
    goal = "Clear the Hollow Heart"
    number = 5
    following = GristNestStage


class FrostThroatStage(Stage[DeepsetRam]):
    goal = "Clear the Frost Throat"
    number = 4
    following = HollowHeartStage


class FurnaceVeinStage(Stage[DeepsetRam]):
    goal = "Clear the Furnace Vein"
    number = 3
    following = FrostThroatStage


class GlowwormGrottoStage(Stage[DeepsetRam]):
    goal = "Clear the Glowworm Grotto"
    number = 2
    following = FurnaceVeinStage


class BrineWellsDeepStage(Stage[DeepsetRam]):
    goal = "Clear the Brine Wells"
    number = 1
    following = GlowwormGrottoStage


class BrineWellsStage(BandStage):
    goal = "Get through the Brine Wells' well"
    number = 1
    band_row = 160
    following = BrineWellsDeepStage


class RootcellarStage(Stage[DeepsetRam]):
    goal = "Clear the Rootcellar"
    number = 0
    following = BrineWellsStage


class DeepsetMenu(Menu[DeepsetRam]):
    first_stage = RootcellarStage


LEVEL_STAGES = (
    (RootcellarStage,),
    (BrineWellsStage, BrineWellsDeepStage),
    (GlowwormGrottoStage,),
    (FurnaceVeinStage,),
    (FrostThroatStage,),
    (HollowHeartStage,),
    (GristNestStage,),
)
STAGE_CLASSES = tuple(stage for stages in LEVEL_STAGES for stage in stages)


class Wrapper(StateMachineGymWrapper[DeepsetRam]):
    start_state_cls = DeepsetMenu
    state_classes = (DeepsetMenu, *STAGE_CLASSES)
    ram_info_cls = DeepsetRam
    action_table = ACTION_TABLE
    levels = tuple((plan.name.title(), stages) for plan, stages in zip(PLANS, LEVEL_STAGES, strict=True))
