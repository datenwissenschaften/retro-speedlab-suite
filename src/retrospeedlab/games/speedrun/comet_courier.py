from dataclasses import dataclass
from typing import ClassVar

from retrospeedlab.games.comet_courier.boss import MAX_HP
from retrospeedlab.games.comet_courier.codes import CLEAR, DYING, GAME_OVER, STORY, TITLE, WON
from retrospeedlab.games.comet_courier.layout import (
    BOSS_HP,
    DASH_READY,
    FURTHEST_X,
    GROUNDED,
    HEALTH,
    HEAT,
    LEVEL,
    LIVES,
    MODE,
    PLAYER_VX,
    PLAYER_X,
    PLAYER_Y,
)
from retrospeedlab.games.comet_courier.stages import BOSS_LEVEL, STAGES
from retrospeedlab.games.comet_courier.tuning import BLAZE_HEAT, RUN_SPEED
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Stage, action_table, held, repressed, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 6
BOSS_HIT_PROGRESS = 256
CLEAR_PROGRESS = 8192
SIGN_BIT_16 = 0x8000

ACTIONS = {
    "right": held("RIGHT", FRAMES_PER_DECISION),
    "left": held("LEFT", FRAMES_PER_DECISION),
    "jump": repressed("A", "", FRAMES_PER_DECISION),
    "jump right": repressed("A", "RIGHT", FRAMES_PER_DECISION),
    "jump left": repressed("A", "LEFT", FRAMES_PER_DECISION),
    "dash right": tapped("B", "RIGHT", FRAMES_PER_DECISION),
    "dash left": tapped("B", "LEFT", FRAMES_PER_DECISION),
    "dash up": tapped("B", "UP", FRAMES_PER_DECISION),
    "dash up right": tapped("B", "UP+RIGHT", FRAMES_PER_DECISION),
    "dash down right": tapped("B", "DOWN+RIGHT", FRAMES_PER_DECISION),
    "wait": held("", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def signed(low: int, high: int) -> int:
    value = low | high << 8
    return value - 0x10000 if value & SIGN_BIT_16 else value


@dataclass(frozen=True)
class CourierRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "stage": Shown("Stage", True),
        "lives": Shown("Lives", False),
        "health": Shown("Health", False),
        "heat": Shown("Heat", False),
        "x": Shown("X", False),
        "y": Shown("Y", False),
    }
    mode: int = ram(MODE)
    stage: int = ram(LEVEL)
    lives: int = ram(LIVES)
    health: int = ram(HEALTH)
    x: list[int] = ram_array(PLAYER_X, 3)
    y: list[int] = ram_array(PLAYER_Y, 3)
    vx: list[int] = ram_array(PLAYER_VX, 2)
    grounded: int = ram(GROUNDED)
    dash_ready: int = ram(DASH_READY)
    heat: int = ram(HEAT)
    furthest: list[int] = ram_array(FURTHEST_X, 2)
    boss_hp: int = ram(BOSS_HP)

    def describe(self) -> dict[str, int]:
        return {"stage": self.stage, "lives": self.lives, "health": self.health, "heat": self.heat}

    def position(self) -> Position | None:
        if not self.playing() or self.failed():
            return None
        x, y = self.x[1] | self.x[2] << 8, max(0, signed(self.y[1], self.y[2]))
        return Position(area=self.stage, x=x, y=y, height=0, airborne=not self.grounded)

    def remaining_lives(self) -> int:
        return self.lives

    def level(self) -> int:
        return self.stage

    def progress(self) -> int:
        if self.stage == BOSS_LEVEL:
            return (MAX_HP - self.boss_hp) * BOSS_HIT_PROGRESS
        furthest = self.furthest[0] | self.furthest[1] << 8
        return furthest + CLEAR_PROGRESS if self.mode == CLEAR else furthest

    def dynamics(self) -> tuple[int, ...]:
        speed_tier = abs(signed(self.vx[0], self.vx[1])) // RUN_SPEED
        return speed_tier, self.dash_ready, int(self.heat >= BLAZE_HEAT), self.boss_hp

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode in (DYING, GAME_OVER)

    def finished(self) -> bool:
        return self.mode in WON


class Ironmaw(Stage[CourierRam]):
    goal = "Defeat Ironmaw"
    number = 5
    following = None


class StormSpire(Stage[CourierRam]):
    goal = "Clear Storm Spire"
    number = 4
    following = Ironmaw


class SkyCables(Stage[CourierRam]):
    goal = "Clear Sky Cables"
    number = 3
    following = StormSpire


class ForgeWorks(Stage[CourierRam]):
    goal = "Clear Forge Works"
    number = 2
    following = SkyCables


class NeonAlley(Stage[CourierRam]):
    goal = "Clear Noodle Row"
    number = 1
    following = ForgeWorks


class RooftopRun(Stage[CourierRam]):
    goal = "Clear Rooftop Run"
    number = 0
    following = NeonAlley


class CourierMenu(Menu[CourierRam]):
    first_stage = RooftopRun


STAGE_CLASSES = (RooftopRun, NeonAlley, ForgeWorks, SkyCables, StormSpire, Ironmaw)


class Wrapper(StateMachineGymWrapper[CourierRam]):
    start_state_cls = CourierMenu
    state_classes = (CourierMenu, *STAGE_CLASSES)
    ram_info_cls = CourierRam
    action_table = ACTION_TABLE
    levels = tuple((stage.name.title(), (state,)) for stage, state in zip(STAGES, STAGE_CLASSES, strict=True))
