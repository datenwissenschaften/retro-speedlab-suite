from dataclasses import dataclass
from string import capwords
from typing import ClassVar

from retrospeedlab.games.duskstep.campaign import CAMPAIGN, FINALE_ROUTE, ROUTE_NAMES
from retrospeedlab.games.duskstep.codes import CLEAR, DROP, INTRO, LOST, PLAY, STORY, TITLE, WON
from retrospeedlab.games.duskstep.layout import (
    CHECKPOINT_SEGMENT,
    COMBO,
    ENDLESS,
    FOX_X,
    FOX_Y,
    GROUNDED,
    LAYER,
    LIVES,
    MODE,
    ROUTE,
)
from retrospeedlab.games.duskstep.tuning import BAND_HEIGHT, CHECKPOINT_EVERY, MOST_COMBO, SEGMENT_WIDTH, SUBPIXELS
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 4
LONGEST_ROUTE = max(len(each.segments) for each in CAMPAIGN) * SEGMENT_WIDTH
ROUTE_PROGRESS = 2 * LONGEST_ROUTE
PLAY_MODES = frozenset({INTRO, PLAY, CLEAR})
SIGN_BIT = 0x8000
WORD = 0x10000
BYTE = 8

ACTIONS: dict[str, Press] = {
    "run": held("", FRAMES_PER_DECISION),
    "hop": tapped("A", "", FRAMES_PER_DECISION),
    "jump": held("A", FRAMES_PER_DECISION),
    "step": tapped("B", "", FRAMES_PER_DECISION),
    "step and jump": tapped("B+A", "A", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


@dataclass(frozen=True)
class DuskstepRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "route": Shown("Route", True),
        "checkpoint": Shown("Checkpoint", False),
        "lives": Shown("Lives", False),
        "pace": Shown("Pace", False),
        "layer": Shown("Midnight", False),
    }
    mode: int = ram(MODE)
    route: int = ram(ROUTE)
    endless: int = ram(ENDLESS)
    lives: int = ram(LIVES)
    x0: int = ram(FOX_X)
    x1: int = ram(FOX_X + 1)
    x2: int = ram(FOX_X + 2)
    y_low: int = ram(FOX_Y)
    y_high: int = ram(FOX_Y + 1)
    layer: int = ram(LAYER)
    grounded: int = ram(GROUNDED)
    combo: int = ram(COMBO)
    checkpoint: int = ram(CHECKPOINT_SEGMENT)

    def index(self) -> int:
        return min(self.route, FINALE_ROUTE)

    def in_play(self) -> bool:
        return not self.endless and self.route <= FINALE_ROUTE and self.mode in PLAY_MODES

    def x(self) -> int:
        return min(LONGEST_ROUTE, (self.x0 | self.x1 << BYTE | self.x2 << 2 * BYTE) // SUBPIXELS)

    def y(self) -> int:
        raw = self.y_low | self.y_high << BYTE
        return max(0, min(BAND_HEIGHT, (raw - WORD if raw & SIGN_BIT else raw) // SUBPIXELS))

    def pace(self) -> int:
        return min(self.combo, MOST_COMBO)

    def describe(self) -> dict[str, int]:
        return {
            "route": self.route,
            "checkpoint": self.checkpoint // CHECKPOINT_EVERY,
            "lives": self.lives,
            "pace": self.pace(),
            "layer": self.layer % 2,
        }

    def progress(self) -> int:
        if not self.in_play():
            return 0
        done = self.index() * ROUTE_PROGRESS
        if self.mode == CLEAR:
            return done + ROUTE_PROGRESS
        return done + self.x()

    def position(self) -> Position | None:
        if not self.in_play():
            return None
        return Position(self.index(), self.x(), self.layer % 2 * BAND_HEIGHT + self.y(), self.pace(), not self.grounded)

    def remaining_lives(self) -> int:
        return self.lives

    def level(self) -> int:
        return self.route + (self.mode == CLEAR)

    def dynamics(self) -> tuple[int, ...]:
        return self.layer % 2, self.pace()

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode in (LOST, DROP)

    def finished(self) -> bool:
        return self.mode in WON


class RooftopChase(Stage[DuskstepRam]):
    goal = "Catch the magpie on the Rooftop Chase"
    number = 5
    following = None


class HarborWall(Stage[DuskstepRam]):
    goal = "Run Harbor Wall"
    number = 4
    following = RooftopChase


class CanalWard(Stage[DuskstepRam]):
    goal = "Run Canal Ward"
    number = 3
    following = HarborWall


class ClockmakersStair(Stage[DuskstepRam]):
    goal = "Run Clockmakers Stair"
    number = 2
    following = CanalWard


class ChimneyRow(Stage[DuskstepRam]):
    goal = "Run Chimney Row"
    number = 1
    following = ClockmakersStair


class MarketLane(Stage[DuskstepRam]):
    goal = "Run Market Lane"
    number = 0
    following = ChimneyRow


class DuskstepMenu(Menu[DuskstepRam]):
    first_stage = MarketLane


STAGE_CLASSES = (MarketLane, ChimneyRow, ClockmakersStair, CanalWard, HarborWall, RooftopChase)


class Wrapper(StateMachineGymWrapper[DuskstepRam]):
    start_state_cls = DuskstepMenu
    state_classes = (DuskstepMenu, *STAGE_CLASSES)
    ram_info_cls = DuskstepRam
    action_table = ACTION_TABLE
    levels = tuple((capwords(name), (stage,)) for name, stage in zip(ROUTE_NAMES, STAGE_CLASSES, strict=True))
