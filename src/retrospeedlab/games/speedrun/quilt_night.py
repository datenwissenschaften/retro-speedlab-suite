from dataclasses import dataclass
from string import capwords
from typing import ClassVar

from retrospeedlab.games.quilt_night.codes import CLEAR, INTRO, LOST, PLAY, STORY, TITLE, UNRAVEL, WON
from retrospeedlab.games.quilt_night.layout import (
    ENDLESS,
    LEVEL,
    LIVES,
    MODE,
    NEEDLE_X,
    NEEDLE_Y,
    SEWN,
    STITCH_LENGTH,
    STITCHING,
)
from retrospeedlab.games.quilt_night.quilts import CAMPAIGN, LAST_QUILT, QUILT_NAMES
from retrospeedlab.games.quilt_night.stage import goal_cells
from retrospeedlab.games.quilt_night.tuning import CELLS, PERCENT
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 4
THREAD_PROGRESS = max(quilt.spool for quilt in CAMPAIGN) + 1
QUILT_PROGRESS = (CELLS + 1) * THREAD_PROGRESS
PLAY_MODES = frozenset({INTRO, PLAY, CLEAR})
DIRECTIONS = ("UP", "DOWN", "LEFT", "RIGHT")

ACTIONS: dict[str, Press] = {
    **{f"walk {name.lower()}": held(name, FRAMES_PER_DECISION) for name in DIRECTIONS},
    **{f"stitch {name.lower()}": held(f"A+{name}", FRAMES_PER_DECISION) for name in DIRECTIONS},
    "reel": held("B", FRAMES_PER_DECISION),
    "wait": held("", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def pair(values: list[int]) -> int:
    return values[0] | values[1] << 8


@dataclass(frozen=True)
class QuiltNightRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "quilt": Shown("Block", True),
        "sewn": Shown("Sewn %", False),
        "goal": Shown("Goal %", False),
        "thimbles": Shown("Thimbles", False),
        "thread": Shown("Thread out", False),
    }
    mode: int = ram(MODE)
    quilt: int = ram(LEVEL)
    endless: int = ram(ENDLESS)
    lives: int = ram(LIVES)
    sewn_cells: list[int] = ram_array(SEWN, 2)
    needle_x: int = ram(NEEDLE_X)
    needle_y: int = ram(NEEDLE_Y)
    stitching: int = ram(STITCHING)
    stitch_length: int = ram(STITCH_LENGTH)

    def index(self) -> int:
        return min(self.quilt, LAST_QUILT)

    def in_play(self) -> bool:
        return not self.endless and self.quilt <= LAST_QUILT and self.mode in PLAY_MODES

    def sewn(self) -> int:
        return min(pair(self.sewn_cells), goal_cells(CAMPAIGN[self.index()]))

    def thread(self) -> int:
        return min(max(0, self.stitch_length - 1), THREAD_PROGRESS - 1) if self.stitching else 0

    def describe(self) -> dict[str, int]:
        return {
            "quilt": self.quilt,
            "sewn": min(pair(self.sewn_cells), CELLS) * PERCENT // CELLS,
            "goal": CAMPAIGN[self.index()].goal,
            "thimbles": self.lives,
            "thread": self.thread(),
        }

    def progress(self) -> int:
        if not self.in_play():
            return 0
        done = self.index() * QUILT_PROGRESS
        if self.mode == CLEAR:
            return done + QUILT_PROGRESS
        return done + self.sewn() * THREAD_PROGRESS + self.thread()

    def position(self) -> Position | None:
        if not self.in_play():
            return None
        return Position(self.index(), self.needle_x, self.needle_y, self.thread(), bool(self.stitching))

    def remaining_lives(self) -> int:
        return self.lives

    def level(self) -> int:
        return self.quilt

    def dynamics(self) -> tuple[int, ...]:
        return int(bool(self.stitching)), self.thread()

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode in (LOST, UNRAVEL)

    def finished(self) -> bool:
        return self.mode in WON


class LoneStar(Stage[QuiltNightRam]):
    goal = "Sew the Lone Star past the Moth Queen"
    number = 6
    following = None


class WeddingRing(Stage[QuiltNightRam]):
    goal = "Sew the Wedding Ring"
    number = 5
    following = LoneStar


class CathedralWindow(Stage[QuiltNightRam]):
    goal = "Sew the Cathedral Window"
    number = 4
    following = WeddingRing


class DrunkardsPath(Stage[QuiltNightRam]):
    goal = "Sew the Drunkard's Path"
    number = 3
    following = CathedralWindow


class NinePatch(Stage[QuiltNightRam]):
    goal = "Sew the Nine Patch"
    number = 2
    following = DrunkardsPath


class FlyingGeese(Stage[QuiltNightRam]):
    goal = "Sew the Flying Geese"
    number = 1
    following = NinePatch


class LogCabin(Stage[QuiltNightRam]):
    goal = "Sew the Log Cabin"
    number = 0
    following = FlyingGeese


class QuiltNightMenu(Menu[QuiltNightRam]):
    first_stage = LogCabin


STAGE_CLASSES = (LogCabin, FlyingGeese, NinePatch, DrunkardsPath, CathedralWindow, WeddingRing, LoneStar)


class Wrapper(StateMachineGymWrapper[QuiltNightRam]):
    start_state_cls = QuiltNightMenu
    state_classes = (QuiltNightMenu, *STAGE_CLASSES)
    ram_info_cls = QuiltNightRam
    action_table = ACTION_TABLE
    levels = tuple((capwords(name), (stage,)) for name, stage in zip(QUILT_NAMES, STAGE_CLASSES, strict=True))
