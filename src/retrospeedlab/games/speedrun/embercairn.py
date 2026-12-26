from dataclasses import dataclass
from typing import ClassVar

from retrospeedlab.games.embercairn.codes import SHOWN_WORLD, SNUFF, STORY, TITLE, WON
from retrospeedlab.games.embercairn.layout import (
    BANKED,
    BOSS_CALLED,
    BOSS_HP,
    CAIRN_FUEL,
    CARRIED,
    DASH_TIMER,
    ENDLESS,
    HERO_X,
    HERO_Y,
    MODE,
    NIGHT,
    WARMTH,
)
from retrospeedlab.games.embercairn.nights import NIGHTS
from retrospeedlab.games.embercairn.plans import NightPlan
from retrospeedlab.games.embercairn.tuning import SUBPIXELS
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, repressed, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 4
BANK_PROGRESS = 512
CARRY_PROGRESS = 256
BOSS_PROGRESS = 256
HOME_PROGRESS = 1
FAR_AWAY = 256
BOSS_BUCKET = 4
DIRECTIONS = ("UP", "DOWN", "LEFT", "RIGHT", "UP+LEFT", "UP+RIGHT", "DOWN+LEFT", "DOWN+RIGHT")

ACTIONS: dict[str, Press] = {
    **{f"walk {direction.lower()}": held(direction, FRAMES_PER_DECISION) for direction in DIRECTIONS},
    **{f"cairn {direction.lower()}": tapped("A", direction, FRAMES_PER_DECISION) for direction in DIRECTIONS},
    **{f"dash {direction.lower()}": tapped("B", direction, FRAMES_PER_DECISION) for direction in DIRECTIONS},
    "choose up": repressed("UP", "", FRAMES_PER_DECISION),
    "choose down": repressed("DOWN", "", FRAMES_PER_DECISION),
    "take": repressed("A", "", FRAMES_PER_DECISION),
    "wait": held("", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def pair(values: list[int]) -> int:
    return values[0] | values[1] << 8


@dataclass(frozen=True)
class EmbercairnRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "night": Shown("Moor", True),
        "warmth": Shown("Warmth", False),
        "carried": Shown("Embers carried", False),
        "banked": Shown("Embers banked", False),
        "boss": Shown("Boss", False),
    }
    mode: int = ram(MODE)
    night: int = ram(NIGHT)
    warmth: int = ram(WARMTH)
    carried: int = ram(CARRIED)
    banked: list[int] = ram_array(BANKED, 2)
    boss_hp: int = ram(BOSS_HP)
    boss_called: int = ram(BOSS_CALLED)
    endless: int = ram(ENDLESS)
    hero_x: list[int] = ram_array(HERO_X, 2)
    hero_y: list[int] = ram_array(HERO_Y, 2)
    dash: int = ram(DASH_TIMER)
    fuel: list[int] = ram_array(CAIRN_FUEL, 2)

    def plan(self) -> NightPlan | None:
        if self.endless or self.mode not in SHOWN_WORLD or self.finished() or self.night >= len(NIGHTS):
            return None
        return NIGHTS[self.night]

    def hero(self) -> tuple[int, int]:
        return pair(self.hero_x) // SUBPIXELS, pair(self.hero_y) // SUBPIXELS

    def boss_damage(self, plan: NightPlan) -> int:
        if plan.boss is None or not self.boss_called:
            return 0
        return plan.boss.health - min(self.boss_hp, plan.boss.health)

    def stores(self, plan: NightPlan) -> tuple[int, int]:
        banked = min(pair(self.banked), plan.quota)
        return banked, min(self.carried, plan.quota - banked)

    def homing(self, plan: NightPlan, carried: int, banked: int) -> int:
        if not carried or carried + banked < plan.quota:
            return 0
        x, y = self.hero()
        return max(0, FAR_AWAY - abs(plan.hearth[0] - x) - abs(plan.hearth[1] - y)) * HOME_PROGRESS

    def progress(self) -> int:
        plan = self.plan()
        if plan is None:
            return 0
        banked, carried = self.stores(plan)
        boss = self.boss_damage(plan) * BOSS_PROGRESS
        return banked * BANK_PROGRESS + carried * CARRY_PROGRESS + boss + self.homing(plan, carried, banked)

    def describe(self) -> dict[str, int]:
        return {
            "night": self.night,
            "warmth": self.warmth,
            "carried": self.carried,
            "banked": pair(self.banked),
            "boss": self.boss_hp if self.boss_called else 0,
        }

    def position(self) -> Position | None:
        if self.plan() is None or self.failed():
            return None
        x, y = self.hero()
        return Position(self.night, x, y, 0, bool(self.dash))

    def dynamics(self) -> tuple[int, ...]:
        plan = self.plan()
        if plan is None:
            return ()
        banked, carried = self.stores(plan)
        return banked, carried, self.boss_damage(plan) // BOSS_BUCKET, int(pair(self.fuel) > 0)

    def level(self) -> int:
        return self.night

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode == SNUFF

    def finished(self) -> bool:
        return self.mode in WON


class AshTide(Stage[EmbercairnRam]):
    goal = "Burn the Ash Tide"
    number = 6
    following = None


class LastKnoll(Stage[EmbercairnRam]):
    goal = "Hold the Last Knoll"
    number = 5
    following = AshTide


class GreywaterShore(Stage[EmbercairnRam]):
    goal = "Hold Greywater Shore"
    number = 4
    following = LastKnoll


class CrowscarRidge(Stage[EmbercairnRam]):
    goal = "Hold Crowscar Ridge"
    number = 3
    following = GreywaterShore


class DrownedFen(Stage[EmbercairnRam]):
    goal = "Hold the Drowned Fen"
    number = 2
    following = CrowscarRidge


class HeatherRise(Stage[EmbercairnRam]):
    goal = "Hold Heather Rise"
    number = 1
    following = DrownedFen


class BrackenFell(Stage[EmbercairnRam]):
    goal = "Hold Bracken Fell"
    number = 0
    following = HeatherRise


class EmbercairnMenu(Menu[EmbercairnRam]):
    first_stage = BrackenFell


STAGE_CLASSES = (BrackenFell, HeatherRise, DrownedFen, CrowscarRidge, GreywaterShore, LastKnoll, AshTide)
LEVEL_NAMES = (
    "Bracken Fell",
    "Heather Rise",
    "Drowned Fen",
    "Crowscar Ridge",
    "Greywater Shore",
    "The Last Knoll",
    "The Ash Tide",
)


class Wrapper(StateMachineGymWrapper[EmbercairnRam]):
    start_state_cls = EmbercairnMenu
    state_classes = (EmbercairnMenu, *STAGE_CLASSES)
    ram_info_cls = EmbercairnRam
    action_table = ACTION_TABLE
    levels = tuple((name, (stage,)) for name, stage in zip(LEVEL_NAMES, STAGE_CLASSES, strict=True))
