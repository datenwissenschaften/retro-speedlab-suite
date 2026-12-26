from dataclasses import dataclass
from typing import ClassVar

from retrospeedlab.games.drumfort.codes import GAME_OVER, STORY, TITLE, WON
from retrospeedlab.games.drumfort.grid import LANE_HEIGHT, TILE_WIDTH
from retrospeedlab.games.drumfort.layout import (
    CARD,
    COGS,
    CURSOR_COLUMN,
    CURSOR_LANE,
    LEVEL,
    LOCKS,
    MODE,
    PROGRESS,
    TURN,
    TURN_TIMER,
    WAVE,
)
from retrospeedlab.games.drumfort.stages import STAGES
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Stage, action_table, held, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 6
COG_BUCKET = 50
COG_BUCKETS = 8

ACTIONS = {
    "wait": held("", FRAMES_PER_DECISION),
    "up": tapped("UP", "", FRAMES_PER_DECISION),
    "down": tapped("DOWN", "", FRAMES_PER_DECISION),
    "left": tapped("LEFT", "", FRAMES_PER_DECISION),
    "right": tapped("RIGHT", "", FRAMES_PER_DECISION),
    "plant": tapped("A", "", FRAMES_PER_DECISION),
    "next card": tapped("SELECT", "", FRAMES_PER_DECISION),
    "turn down": tapped("B+DOWN", "", FRAMES_PER_DECISION),
    "turn up": tapped("B+UP", "", FRAMES_PER_DECISION),
    "call wave": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


@dataclass(frozen=True)
class DrumfortRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "stage": Shown("Stage", True),
        "locks": Shown("Locks", False),
        "wave": Shown("Wave", False),
        "cogs": Shown("Cogs", False),
    }
    mode: int = ram(MODE)
    stage: int = ram(LEVEL)
    locks: int = ram(LOCKS)
    cogs: list[int] = ram_array(COGS, 2)
    wave: int = ram(WAVE)
    damage: list[int] = ram_array(PROGRESS, 2)
    lane: int = ram(CURSOR_LANE)
    column: int = ram(CURSOR_COLUMN)
    card: int = ram(CARD)
    turn: int = ram(TURN)
    turning: int = ram(TURN_TIMER)

    def describe(self) -> dict[str, int]:
        return {"stage": self.stage, "locks": self.locks, "wave": self.wave, "cogs": self.purse()}

    def purse(self) -> int:
        return self.cogs[0] | self.cogs[1] << 8

    def position(self) -> Position | None:
        if not self.playing() or self.failed() or self.stage >= len(STAGES):
            return None
        return Position(
            area=self.stage, x=self.column * TILE_WIDTH, y=self.lane * LANE_HEIGHT, height=0, airborne=False
        )

    def remaining_lives(self) -> int:
        return self.locks

    def level(self) -> int:
        return self.stage

    def progress(self) -> int:
        return self.damage[0] | self.damage[1] << 8

    def dynamics(self) -> tuple[int, ...]:
        return self.turn, int(self.turning > 0), self.card, min(COG_BUCKETS, self.purse() // COG_BUCKET)

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode == GAME_OVER

    def finished(self) -> bool:
        return self.mode in WON


class RustHeart(Stage[DrumfortRam]):
    goal = "Defeat Ferrox"
    number = 5
    following = None


class GutterStorm(Stage[DrumfortRam]):
    goal = "Clear Gutter Storm"
    number = 4
    following = RustHeart


class MoonlitGears(Stage[DrumfortRam]):
    goal = "Clear Moonlit Gears"
    number = 3
    following = GutterStorm


class FoundryYard(Stage[DrumfortRam]):
    goal = "Clear Foundry Yard"
    number = 2
    following = MoonlitGears


class CopperOrchard(Stage[DrumfortRam]):
    goal = "Clear Copper Orchard"
    number = 1
    following = FoundryYard


class BrassMeadow(Stage[DrumfortRam]):
    goal = "Clear Brass Meadow"
    number = 0
    following = CopperOrchard


class DrumfortMenu(Menu[DrumfortRam]):
    first_stage = BrassMeadow


STAGE_CLASSES = (BrassMeadow, CopperOrchard, FoundryYard, MoonlitGears, GutterStorm, RustHeart)


class Wrapper(StateMachineGymWrapper[DrumfortRam]):
    start_state_cls = DrumfortMenu
    state_classes = (DrumfortMenu, *STAGE_CLASSES)
    ram_info_cls = DrumfortRam
    action_table = ACTION_TABLE
    levels = tuple((stage.name, (state,)) for stage, state in zip(STAGES, STAGE_CLASSES, strict=True))
