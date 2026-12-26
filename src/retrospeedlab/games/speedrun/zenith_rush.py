from dataclasses import dataclass
from typing import ClassVar

from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Stage, action_table, held, tapped
from retrospeedlab.games.zenith_rush.bosses import BOSSES
from retrospeedlab.games.zenith_rush.codes import DYING, FIGHTING, GAME_OVER, STORY, TITLE, WON
from retrospeedlab.games.zenith_rush.layout import (
    BOSS_HP,
    BOSS_STATE,
    CHAIN,
    LEVEL,
    LIVES,
    MODE,
    PARRY_COOLDOWN,
    SCROLL,
    SHIP_X,
    SHIP_Y,
)
from retrospeedlab.games.zenith_rush.stages import STAGES
from retrospeedlab.games.zenith_rush.tuning import CHAIN_SCROLL_CAP
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 6
BOSS_HIT_PROGRESS = 16
SCREEN_BOTTOM = 240
CHAIN_BUCKET = 8
MOVES = {
    "": "",
    "up": "UP",
    "down": "DOWN",
    "left": "LEFT",
    "right": "RIGHT",
    "up left": "UP+LEFT",
    "up right": "UP+RIGHT",
    "down left": "DOWN+LEFT",
    "down right": "DOWN+RIGHT",
}
PARRY_MOVES = ("", "up", "left", "right", "down")


def fire(move: str) -> str:
    return f"B+{MOVES[move]}" if MOVES[move] else "B"


ACTIONS = {
    **{f"fire {name}".strip(): held(fire(name), FRAMES_PER_DECISION) for name in MOVES},
    **{f"parry {name}".strip(): tapped("A", fire(name), FRAMES_PER_DECISION) for name in PARRY_MOVES},
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


@dataclass(frozen=True)
class ZenithRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "stage": Shown("Stage", True),
        "lives": Shown("Lives", False),
        "chain": Shown("Chain", False),
    }
    mode: int = ram(MODE)
    stage: int = ram(LEVEL)
    lives: int = ram(LIVES)
    x: int = ram(SHIP_X)
    y: int = ram(SHIP_Y)
    scroll: list[int] = ram_array(SCROLL, 2)
    boss_hp: list[int] = ram_array(BOSS_HP, 2)
    boss_state: int = ram(BOSS_STATE)
    chain: int = ram(CHAIN)
    parry_cooldown: int = ram(PARRY_COOLDOWN)

    def describe(self) -> dict[str, int]:
        return {"stage": self.stage, "lives": self.lives, "chain": self.chain}

    def position(self) -> Position | None:
        if not self.playing() or self.failed() or self.stage >= len(STAGES):
            return None
        return Position(area=self.stage, x=self.x, y=self.progress(), height=SCREEN_BOTTOM - self.y, airborne=True)

    def remaining_lives(self) -> int:
        return self.lives

    def level(self) -> int:
        return self.stage

    def boss_damage(self) -> int:
        if self.boss_state != FIGHTING:
            return 0
        return BOSSES[STAGES[self.stage].boss].hp - (self.boss_hp[0] | self.boss_hp[1] << 8)

    def progress(self) -> int:
        travelled = min(self.scroll[0] | self.scroll[1] << 8, STAGES[min(self.stage, len(STAGES) - 1)].length)
        return travelled + self.boss_damage() * BOSS_HIT_PROGRESS

    def dynamics(self) -> tuple[int, ...]:
        return int(not self.parry_cooldown), min(self.chain, CHAIN_SCROLL_CAP) // CHAIN_BUCKET

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode in (DYING, GAME_OVER)

    def finished(self) -> bool:
        return self.mode in WON


class Zenith(Stage[ZenithRam]):
    goal = "Defeat the Zenith"
    number = 5
    following = None


class OrbitYard(Stage[ZenithRam]):
    goal = "Clear Orbit Yard"
    number = 4
    following = Zenith


class IonStorm(Stage[ZenithRam]):
    goal = "Clear Ion Storm"
    number = 3
    following = OrbitYard


class ShellReef(Stage[ZenithRam]):
    goal = "Clear Shell Reef"
    number = 2
    following = IonStorm


class LaserLattice(Stage[ZenithRam]):
    goal = "Clear Laser Lattice"
    number = 1
    following = ShellReef


class DawnShelf(Stage[ZenithRam]):
    goal = "Clear Dawn Shelf"
    number = 0
    following = LaserLattice


class ZenithMenu(Menu[ZenithRam]):
    first_stage = DawnShelf


STAGE_CLASSES = (DawnShelf, LaserLattice, ShellReef, IonStorm, OrbitYard, Zenith)


class Wrapper(StateMachineGymWrapper[ZenithRam]):
    start_state_cls = ZenithMenu
    state_classes = (ZenithMenu, *STAGE_CLASSES)
    ram_info_cls = ZenithRam
    action_table = ACTION_TABLE
    levels = tuple((stage.name, (state,)) for stage, state in zip(STAGES, STAGE_CLASSES, strict=True))
