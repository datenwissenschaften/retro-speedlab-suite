from dataclasses import dataclass
from typing import ClassVar

from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Stage, action_table, held, repressed, tapped
from retrospeedlab.games.sumspire.codes import DOOR, DYING, GAME_OVER, STORY, TITLE, WARDEN, WON, WORLD
from retrospeedlab.games.sumspire.floors import TOWERS, Floor
from retrospeedlab.games.sumspire.layout import (
    DOOR_OPEN,
    EATEN,
    FLOOR,
    GROUNDED,
    HEALTH,
    HERO_X,
    HERO_Y,
    KING_VALUE,
    LEVEL,
    LIVES,
    LUNGE_READY,
    MODE,
    POWER,
    SIZE,
)
from retrospeedlab.games.sumspire.tuning import SCREEN_WIDTH, TILE, VIEW_HEIGHT
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 6
FLOOR_PROGRESS = 4096
POWER_PROGRESS = 1024
WARDEN_PROGRESS = 1536
DOOR_SPAN = SCREEN_WIDTH + VIEW_HEIGHT
DOOR_PROGRESS = WARDEN_PROGRESS + DOOR_SPAN + 1
FLOORS_PER_AREA = 12

ACTIONS = {
    "right": held("RIGHT", FRAMES_PER_DECISION),
    "left": held("LEFT", FRAMES_PER_DECISION),
    "wait": held("", FRAMES_PER_DECISION),
    "jump": repressed("A", "", FRAMES_PER_DECISION),
    "jump right": repressed("A", "RIGHT", FRAMES_PER_DECISION),
    "jump left": repressed("A", "LEFT", FRAMES_PER_DECISION),
    "float right": held("A+RIGHT", FRAMES_PER_DECISION),
    "float left": held("A+LEFT", FRAMES_PER_DECISION),
    "lunge right": tapped("B", "RIGHT", FRAMES_PER_DECISION),
    "lunge left": tapped("B", "LEFT", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def little_endian(values: list[int]) -> int:
    return sum(value << (8 * index) for index, value in enumerate(values))


def toward(power: int, target: int) -> int:
    return min(POWER_PROGRESS, power * POWER_PROGRESS // target)


def warden_value(floor: Floor) -> int:
    return max(value for kind, _, _, value in floor.foes if kind == WARDEN)


def door_closeness(floor: Floor, x: int, y: int) -> int:
    if floor.door is None:
        return 0
    column, row = floor.door
    return max(0, DOOR_SPAN - abs(column * TILE - x) - abs(row * TILE - y))


@dataclass(frozen=True)
class SumspireRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "tower": Shown("Tower", True),
        "floor": Shown("Floor", True),
        "lives": Shown("Lives", False),
        "health": Shown("Health", False),
        "power": Shown("Power", False),
        "size": Shown("Size", True),
        "x": Shown("X", False),
        "y": Shown("Y", False),
    }
    mode: int = ram(MODE)
    stage: int = ram(LEVEL)
    floor: int = ram(FLOOR)
    lives: int = ram(LIVES)
    health: int = ram(HEALTH)
    power: list[int] = ram_array(POWER, 3)
    x: list[int] = ram_array(HERO_X, 3)
    y: list[int] = ram_array(HERO_Y, 3)
    grounded: int = ram(GROUNDED)
    size: int = ram(SIZE)
    lunge_ready: int = ram(LUNGE_READY)
    door_open: int = ram(DOOR_OPEN)
    eaten: int = ram(EATEN)
    king_value: list[int] = ram_array(KING_VALUE, 3)

    def describe(self) -> dict[str, int]:
        return {
            "tower": self.stage,
            "floor": self.floor,
            "lives": self.lives,
            "health": self.health,
            "power": little_endian(self.power),
            "size": self.size,
        }

    def position(self) -> Position | None:
        if not self.playing() or self.failed() or self.stage >= len(TOWERS):
            return None
        area = self.stage * FLOORS_PER_AREA + self.floor
        x, y = little_endian(self.x[1:]), little_endian(self.y[1:])
        return Position(area=area, x=x, y=y, height=0, airborne=not self.grounded)

    def remaining_lives(self) -> int:
        return self.lives

    def level(self) -> int:
        return self.stage

    def current_floor(self) -> Floor | None:
        if self.stage >= len(TOWERS) or self.floor >= len(TOWERS[self.stage].floors):
            return None
        return TOWERS[self.stage].floors[self.floor]

    def progress(self) -> int:
        reached = self.floor * FLOOR_PROGRESS
        floor = self.current_floor()
        if self.mode == DOOR:
            return reached + DOOR_PROGRESS
        if floor is None or self.mode not in WORLD:
            return reached
        power = little_endian(self.power)
        if floor.king is not None:
            return reached + toward(power, little_endian(self.king_value) + 1)
        if not self.door_open:
            return reached + toward(power, warden_value(floor) + 1)
        x, y = little_endian(self.x[1:]), little_endian(self.y[1:])
        return reached + WARDEN_PROGRESS + door_closeness(floor, x, y)

    def dynamics(self) -> tuple[int, ...]:
        return self.size, self.lunge_ready, self.door_open, self.eaten

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode in (DYING, GAME_OVER)

    def finished(self) -> bool:
        return self.mode in WON


class CrownSummit(Stage[SumspireRam]):
    goal = "Defeat the Hoard King"
    number = 5
    following = None


class EmberChimney(Stage[SumspireRam]):
    goal = "Clear Ember Chimney"
    number = 4
    following = CrownSummit


class GearGallery(Stage[SumspireRam]):
    goal = "Clear Gear Gallery"
    number = 3
    following = EmberChimney


class FrostFlue(Stage[SumspireRam]):
    goal = "Clear Frost Flue"
    number = 2
    following = GearGallery


class LanternLoft(Stage[SumspireRam]):
    goal = "Clear Lantern Loft"
    number = 1
    following = FrostFlue


class MossSteps(Stage[SumspireRam]):
    goal = "Clear Moss Steps"
    number = 0
    following = LanternLoft


class SumspireMenu(Menu[SumspireRam]):
    first_stage = MossSteps


STAGE_CLASSES = (MossSteps, LanternLoft, FrostFlue, GearGallery, EmberChimney, CrownSummit)


class Wrapper(StateMachineGymWrapper[SumspireRam]):
    start_state_cls = SumspireMenu
    state_classes = (SumspireMenu, *STAGE_CLASSES)
    ram_info_cls = SumspireRam
    action_table = ACTION_TABLE
    levels = tuple((TOWERS[index].name.title(), (stage,)) for index, stage in enumerate(STAGE_CLASSES))
