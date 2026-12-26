from dataclasses import dataclass
from typing import ClassVar

from retrospeedlab.games.scarabogey.codes import AIM, BUST, CROWNED, METER, ROLL, SPLASH, STORY, SUNK, TITLE, WON
from retrospeedlab.games.scarabogey.course import GARDENS
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.layout import (
    AIR,
    BALL_X,
    BALL_Y,
    ENDLESS,
    GARDEN,
    HEADING,
    HOLE,
    HOPPED,
    LIE_X,
    LIE_Y,
    MODE,
    POWER,
    RISING,
    STROKES,
)
from retrospeedlab.games.scarabogey.reach import UNREACHED, flow_distance
from retrospeedlab.games.scarabogey.tuning import BUST_OVER_PAR, DIRECTIONS, POWER_MAX, SUBPIXEL_SHIFT, TILE_SHIFT
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 4
HOLE_PROGRESS = 4096
TILE_PROGRESS = 16
FAR_AWAY = 255
HEADING_SECTORS = 64
POWER_BANDS = 8
STROKE_TILES = 8
HOLES_PER_AREA = max(len(garden.holes) for garden in GARDENS)
IN_PLAY = {AIM: 0, METER: 1, ROLL: 2, SPLASH: 3}
DONE = frozenset({SUNK, CROWNED})
MOVING = frozenset({ROLL, SPLASH})
FROZEN_SWING = (0, 0, 0)

ACTIONS: dict[str, Press] = {
    "aim left": held("LEFT", FRAMES_PER_DECISION),
    "aim right": held("RIGHT", FRAMES_PER_DECISION),
    "nudge left": held("UP", FRAMES_PER_DECISION),
    "nudge right": held("DOWN", FRAMES_PER_DECISION),
    "swing": tapped("A", "", FRAMES_PER_DECISION),
    "swing late": ("", "A", "", ""),
    "swing later": ("", "", "A", ""),
    "hop": tapped("B", "", FRAMES_PER_DECISION),
    "wait": held("", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def little_endian(values: list[int]) -> int:
    return sum(value << (8 * index) for index, value in enumerate(values))


@dataclass(frozen=True)
class ScarabogeyRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "garden": Shown("Garden", True),
        "hole": Shown("Hole", True),
        "strokes": Shown("Strokes", False),
        "par": Shown("Par", False),
        "power": Shown("Power", False),
        "x": Shown("X", False),
        "y": Shown("Y", False),
    }
    mode: int = ram(MODE)
    garden: int = ram(GARDEN)
    hole: int = ram(HOLE)
    strokes: int = ram(STROKES)
    endless: int = ram(ENDLESS)
    ball_x: list[int] = ram_array(BALL_X, 3)
    ball_y: list[int] = ram_array(BALL_Y, 3)
    lie_x: list[int] = ram_array(LIE_X, 3)
    lie_y: list[int] = ram_array(LIE_Y, 3)
    heading: list[int] = ram_array(HEADING, 2)
    power: int = ram(POWER)
    rising: int = ram(RISING)
    air: int = ram(AIR)
    hopped: int = ram(HOPPED)

    def course_hole(self) -> Hole | None:
        if self.endless or self.garden >= len(GARDENS):
            return None
        holes = GARDENS[self.garden].holes
        return holes[self.hole] if self.hole < len(holes) else None

    def ball(self) -> tuple[int, int]:
        return little_endian(self.ball_x) >> SUBPIXEL_SHIFT, little_endian(self.ball_y) >> SUBPIXEL_SHIFT

    def lie(self) -> tuple[int, int]:
        return little_endian(self.lie_x) >> SUBPIXEL_SHIFT, little_endian(self.lie_y) >> SUBPIXEL_SHIFT

    def describe(self) -> dict[str, int]:
        hole = self.course_hole()
        return {
            "garden": self.garden,
            "hole": self.hole,
            "strokes": self.strokes,
            "par": 0 if hole is None else hole.par,
            "power": min(self.power, POWER_MAX) * 100 // POWER_MAX,
        }

    def in_play(self) -> bool:
        return self.mode in IN_PLAY and self.course_hole() is not None

    def position(self) -> Position | None:
        if not self.in_play():
            return None
        x, y = self.ball()
        return Position(self.garden * HOLES_PER_AREA + self.hole, x, y, self.air, self.air > 0)

    def level(self) -> int:
        return self.garden

    def out_of_strokes(self, hole: Hole) -> bool:
        return self.strokes >= hole.par + BUST_OVER_PAR

    def closeness(self, hole: Hole) -> int:
        x, y = self.lie() if self.mode == SPLASH else self.ball()
        distance = flow_distance(hole, x >> TILE_SHIFT, y >> TILE_SHIFT)
        return 0 if distance == UNREACHED else max(0, FAR_AWAY - distance) * TILE_PROGRESS

    def progress(self) -> int:
        hole = self.course_hole()
        if hole is None:
            return 0
        if self.mode in DONE:
            return (self.hole + 1) * HOLE_PROGRESS
        if not self.in_play():
            return 0
        if self.out_of_strokes(hole):
            return self.hole * HOLE_PROGRESS
        return self.hole * HOLE_PROGRESS + max(0, self.closeness(hole) - self.strokes * STROKE_TILES * TILE_PROGRESS)

    def dynamics(self) -> tuple[int, ...]:
        phase = IN_PLAY[self.mode] if self.mode in IN_PLAY else len(IN_PLAY)
        if self.mode in MOVING:
            return phase, *FROZEN_SWING, self.hopped & 1, self.strokes
        sector = little_endian(self.heading) % DIRECTIONS * HEADING_SECTORS // DIRECTIONS
        power = min(self.power, POWER_MAX) // POWER_BANDS
        return phase, sector, power, self.rising & 1, self.hopped & 1, self.strokes

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode == BUST

    def finished(self) -> bool:
        return self.mode in WON


class HoleStage(Stage[ScarabogeyRam]):
    hole: ClassVar[int]

    def _cleared(self) -> bool:
        return (self.ram.garden, self.ram.hole) > (self.number, self.hole)


class CompostHeap(Stage[ScarabogeyRam]):
    goal = "Sink the golden cup on the Compost Heap"
    number = 6
    following = None


class Undertow(HoleStage):
    goal = "Sink Undertow on the Sunken Grotto"
    number = 5
    hole = 5
    following = CompostHeap


class CrystalCross(HoleStage):
    goal = "Sink Crystal Cross on the Sunken Grotto"
    number = 5
    hole = 4
    following = Undertow


class BatCave(HoleStage):
    goal = "Sink Bat Cave on the Sunken Grotto"
    number = 5
    hole = 3
    following = CrystalCross


class EchoChamber(HoleStage):
    goal = "Sink Echo Chamber on the Sunken Grotto"
    number = 5
    hole = 2
    following = BatCave


class DripPool(HoleStage):
    goal = "Sink Drip Pool on the Sunken Grotto"
    number = 5
    hole = 1
    following = EchoChamber


class SunkenGrotto(HoleStage):
    goal = "Sink Mossy Steps on the Sunken Grotto"
    number = 5
    hole = 0
    following = DripPool


class GravelGorge(HoleStage):
    goal = "Sink Gravel Gorge on the Gravel Walk"
    number = 4
    hole = 5
    following = SunkenGrotto


class CobbleCourt(HoleStage):
    goal = "Sink Cobble Court on the Gravel Walk"
    number = 4
    hole = 4
    following = GravelGorge


class DuneTrap(HoleStage):
    goal = "Sink Dune Trap on the Gravel Walk"
    number = 4
    hole = 3
    following = CobbleCourt


class TheLongWalk(HoleStage):
    goal = "Sink The Long Walk on the Gravel Walk"
    number = 4
    hole = 2
    following = DuneTrap


class PebblePinball(HoleStage):
    goal = "Sink Pebble Pinball on the Gravel Walk"
    number = 4
    hole = 1
    following = TheLongWalk


class GravelWalk(HoleStage):
    goal = "Sink Sand Alley on the Gravel Walk"
    number = 4
    hole = 0
    following = PebblePinball


class HerbTerrace(Stage[ScarabogeyRam]):
    goal = "Clear the Herb Terrace"
    number = 3
    following = GravelWalk


class LilyPond(Stage[ScarabogeyRam]):
    goal = "Clear the Lily Pond"
    number = 2
    following = HerbTerrace


class RoseBed(Stage[ScarabogeyRam]):
    goal = "Clear the Rose Bed"
    number = 1
    following = LilyPond


class MossyLawn(Stage[ScarabogeyRam]):
    goal = "Clear the Mossy Lawn"
    number = 0
    following = RoseBed


class ScarabogeyMenu(Menu[ScarabogeyRam]):
    first_stage = MossyLawn


GRAVEL_WALK = (GravelWalk, PebblePinball, TheLongWalk, DuneTrap, CobbleCourt, GravelGorge)
SUNKEN_GROTTO = (SunkenGrotto, DripPool, EchoChamber, BatCave, CrystalCross, Undertow)
GARDEN_STAGES = ((MossyLawn,), (RoseBed,), (LilyPond,), (HerbTerrace,), GRAVEL_WALK, SUNKEN_GROTTO, (CompostHeap,))
STAGE_CLASSES = tuple(stage for stages in GARDEN_STAGES for stage in stages)


class Wrapper(StateMachineGymWrapper[ScarabogeyRam]):
    start_state_cls = ScarabogeyMenu
    state_classes = (ScarabogeyMenu, *STAGE_CLASSES)
    ram_info_cls = ScarabogeyRam
    action_table = ACTION_TABLE
    levels = tuple((garden.name.title(), stages) for garden, stages in zip(GARDENS, GARDEN_STAGES, strict=True))
