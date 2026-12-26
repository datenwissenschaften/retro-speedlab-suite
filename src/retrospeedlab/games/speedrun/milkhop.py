from dataclasses import dataclass
from string import capwords
from typing import ClassVar

from retrospeedlab.games.milkhop.codes import CLEAR, INTRO, LOST, PLAY, SPILL, STORY, TITLE, WON
from retrospeedlab.games.milkhop.districts import CAMPAIGN, DISTRICT_NAMES, FINALE_DISTRICT
from retrospeedlab.games.milkhop.layout import (
    AIRBORNE,
    DELIVERED_COUNT,
    DISTRICT,
    ENDLESS,
    GIRL_ROW,
    GIRL_X,
    LIVES,
    MODE,
)
from retrospeedlab.games.milkhop.tuning import COLUMNS, NORTH_QUAY, ROWS, SOUTH_QUAY, SUBPIXELS, TILE
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 4
FIELD_WIDTH = COLUMNS * TILE
ROW_PROGRESS = 2 * FIELD_WIDTH
DELIVERY_PROGRESS = 2 * ROWS * ROW_PROGRESS
DISTRICT_PROGRESS = 64 * DELIVERY_PROGRESS
PLAY_MODES = frozenset({INTRO, PLAY, CLEAR})
DIRECTIONS = ("UP", "DOWN", "LEFT", "RIGHT")
SIGN_BIT = 0x8000
WORD = 0x10000

ACTIONS: dict[str, Press] = {
    **{f"hop {name.lower()}": held(name, FRAMES_PER_DECISION) for name in DIRECTIONS},
    **{f"long hop {name.lower()}": tapped("A", name, FRAMES_PER_DECISION) for name in DIRECTIONS},
    "wait": held("", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


@dataclass(frozen=True)
class MilkhopRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "district": Shown("District", True),
        "delivered": Shown("Bottles delivered", False),
        "quota": Shown("Bottles to deliver", False),
        "lives": Shown("Lives", False),
        "rows": Shown("Rows to the door", False),
    }
    mode: int = ram(MODE)
    district: int = ram(DISTRICT)
    delivered: int = ram(DELIVERED_COUNT)
    endless: int = ram(ENDLESS)
    lives: int = ram(LIVES)
    x_low: int = ram(GIRL_X)
    x_high: int = ram(GIRL_X + 1)
    row: int = ram(GIRL_ROW)
    airborne: int = ram(AIRBORNE)

    def index(self) -> int:
        return min(self.district, FINALE_DISTRICT)

    def quota(self) -> int:
        return len(CAMPAIGN[self.index()].orders)

    def counted(self) -> int:
        return min(self.delivered, self.quota())

    def in_play(self) -> bool:
        return not self.endless and self.district <= FINALE_DISTRICT and self.mode in PLAY_MODES

    def x(self) -> int:
        raw = self.x_low | self.x_high << 8
        return (raw - WORD if raw & SIGN_BIT else raw) // SUBPIXELS

    def door(self) -> tuple[int, int]:
        orders = CAMPAIGN[self.index()].orders
        row = NORTH_QUAY if self.counted() % 2 == 0 else SOUTH_QUAY
        return row, orders[min(self.counted(), len(orders) - 1)] * TILE

    def rows_to_go(self) -> int:
        return min(ROWS, abs(min(self.row, ROWS) - self.door()[0]))

    def describe(self) -> dict[str, int]:
        return {
            "district": self.district,
            "delivered": self.delivered,
            "quota": self.quota(),
            "lives": self.lives,
            "rows": self.rows_to_go(),
        }

    def closeness(self) -> int:
        across = min(FIELD_WIDTH, abs(self.x() - self.door()[1]))
        return (ROWS - self.rows_to_go()) * ROW_PROGRESS + FIELD_WIDTH - across

    def progress(self) -> int:
        if not self.in_play():
            return 0
        done = self.index() * DISTRICT_PROGRESS
        if self.mode == CLEAR:
            return done + DISTRICT_PROGRESS
        return done + self.counted() * DELIVERY_PROGRESS + self.closeness()

    def position(self) -> Position | None:
        if not self.in_play():
            return None
        area = self.index() * len(CAMPAIGN[0].orders) + self.counted()
        x, y = max(0, min(FIELD_WIDTH, self.x())), min(self.row, ROWS) * TILE
        return Position(area, x, y, self.counted(), bool(self.airborne))

    def remaining_lives(self) -> int:
        return self.lives

    def level(self) -> int:
        return self.district

    def dynamics(self) -> tuple[int, ...]:
        return (self.counted(),)

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode in (LOST, SPILL)

    def finished(self) -> bool:
        return self.mode in WON


class MarketDrawbridge(Stage[MilkhopRam]):
    goal = "Deliver across the Market Drawbridge"
    number = 6
    following = None


class LanternDocks(Stage[MilkhopRam]):
    goal = "Deliver Lantern Docks"
    number = 5
    following = MarketDrawbridge


class BelltowerSquare(Stage[MilkhopRam]):
    goal = "Deliver Belltower Square"
    number = 4
    following = LanternDocks


class LockgateWalk(Stage[MilkhopRam]):
    goal = "Deliver Lockgate Walk"
    number = 3
    following = BelltowerSquare


class SwanReach(Stage[MilkhopRam]):
    goal = "Deliver Swan Reach"
    number = 2
    following = LockgateWalk


class TramlineBend(Stage[MilkhopRam]):
    goal = "Deliver Tramline Bend"
    number = 1
    following = SwanReach


class CreameryRow(Stage[MilkhopRam]):
    goal = "Deliver Creamery Row"
    number = 0
    following = TramlineBend


class MilkhopMenu(Menu[MilkhopRam]):
    first_stage = CreameryRow


STAGE_CLASSES = (CreameryRow, TramlineBend, SwanReach, LockgateWalk, BelltowerSquare, LanternDocks, MarketDrawbridge)


class Wrapper(StateMachineGymWrapper[MilkhopRam]):
    start_state_cls = MilkhopMenu
    state_classes = (MilkhopMenu, *STAGE_CLASSES)
    ram_info_cls = MilkhopRam
    action_table = ACTION_TABLE
    levels = tuple((capwords(name), (stage,)) for name, stage in zip(DISTRICT_NAMES, STAGE_CLASSES, strict=True))
