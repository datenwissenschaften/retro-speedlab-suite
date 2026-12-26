from dataclasses import dataclass
from typing import ClassVar

from retrospeedlab.games.saltskid.codes import COUNTDOWN, CROWNED, FINISH, LOST, RACE, STORY, TITLE, WON, WORLD
from retrospeedlab.games.saltskid.courses import COURSES
from retrospeedlab.games.saltskid.layout import (
    AIR,
    BOOST,
    CHARGE,
    DRIFTING,
    HEADING,
    LAP,
    LEVEL,
    MODE,
    MODE_TIMER,
    PLACE,
    PROGRESS,
    SKIFF_X,
    SKIFF_Y,
    SPEED,
    START_READY,
)
from retrospeedlab.games.saltskid.skiff import sail_level
from retrospeedlab.games.saltskid.tuning import NODE_UNITS, START_WINDOW, SUBPIXELS
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 6
AREAS_PER_RACE = 4
LAST_AREA_LAP = AREAS_PER_RACE - 1
GRID_UNITS = 16 * NODE_UNITS
FINISHED_PROGRESS = 1 << 23
HEADING_SECTORS = 8
TURN = 1 << 16
FRAMES_PER_SECOND = 60

ACTIONS: dict[str, Press] = {
    "sail": held("A", FRAMES_PER_DECISION),
    "sail left": held("A+LEFT", FRAMES_PER_DECISION),
    "sail right": held("A+RIGHT", FRAMES_PER_DECISION),
    "drift": held("A+B", FRAMES_PER_DECISION),
    "drift left": held("A+B+LEFT", FRAMES_PER_DECISION),
    "drift right": held("A+B+RIGHT", FRAMES_PER_DECISION),
    "coast": held("", FRAMES_PER_DECISION),
    "coast left": held("LEFT", FRAMES_PER_DECISION),
    "coast right": held("RIGHT", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def little_endian(values: list[int]) -> int:
    return sum(value << (8 * index) for index, value in enumerate(values))


def signed(values: list[int]) -> int:
    value = little_endian(values)
    top = 1 << (8 * len(values))
    return value - top if value >= top >> 1 else value


@dataclass(frozen=True)
class SaltskidRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "race": Shown("Race", True),
        "lap": Shown("Lap", True),
        "place": Shown("Place", True),
        "sail": Shown("Sail", False),
        "speed": Shown("Speed", False),
        "x": Shown("X", False),
        "y": Shown("Y", False),
    }
    mode: int = ram(MODE)
    stage: int = ram(LEVEL)
    lap: int = ram(LAP)
    place: int = ram(PLACE)
    track_progress: list[int] = ram_array(PROGRESS, 3)
    x: list[int] = ram_array(SKIFF_X, 3)
    y: list[int] = ram_array(SKIFF_Y, 3)
    heading: list[int] = ram_array(HEADING, 2)
    speed: list[int] = ram_array(SPEED, 2)
    charge: list[int] = ram_array(CHARGE, 2)
    boost: int = ram(BOOST)
    air: int = ram(AIR)
    drifting: int = ram(DRIFTING)
    start_ready: int = ram(START_READY)
    mode_timer: int = ram(MODE_TIMER)

    def describe(self) -> dict[str, int]:
        return {
            "race": self.stage,
            "lap": self.lap,
            "place": self.place,
            "sail": sail_level(little_endian(self.charge)),
            "speed": little_endian(self.speed) * FRAMES_PER_SECOND // SUBPIXELS,
        }

    def racing(self) -> bool:
        return self.mode in WORLD and self.stage < len(COURSES)

    def position(self) -> Position | None:
        if not self.racing() or self.failed():
            return None
        area = self.stage * AREAS_PER_RACE + min(self.lap, LAST_AREA_LAP)
        x, y = little_endian(self.x[1:]), little_endian(self.y[1:])
        return Position(area=area, x=x, y=y, height=self.air, airborne=self.air > 0)

    def level(self) -> int:
        return self.stage

    def progress(self) -> int:
        if self.mode in (FINISH, CROWNED):
            return FINISHED_PROGRESS
        if self.mode != RACE or self.stage >= len(COURSES):
            return 0
        return max(0, signed(self.track_progress) + GRID_UNITS)

    def dynamics(self) -> tuple[int, ...]:
        sector = little_endian(self.heading) * HEADING_SECTORS // TURN
        sail = sail_level(little_endian(self.charge))
        return sector, sail, int(self.boost > 0), self.drifting, *self.countdown()

    def countdown(self) -> tuple[int, int]:
        if self.mode != COUNTDOWN:
            return 0, 0
        return self.start_ready, min(self.mode_timer, START_WINDOW + 1)

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode == LOST

    def finished(self) -> bool:
        return self.mode in WON


class GrandFlat(Stage[SaltskidRam]):
    goal = "Beat the Brinemarshal on the Grand Flat"
    number = 5
    following = None


class DuneTeeth(Stage[SaltskidRam]):
    goal = "Win at Dune Teeth"
    number = 4
    following = GrandFlat


class MirageMile(Stage[SaltskidRam]):
    goal = "Win the Mirage Mile"
    number = 3
    following = DuneTeeth


class GypsumGate(Stage[SaltskidRam]):
    goal = "Win at Gypsum Gate"
    number = 2
    following = MirageMile


class CracklePans(Stage[SaltskidRam]):
    goal = "Win the Crackle Pans"
    number = 1
    following = GypsumGate


class BrineBasin(Stage[SaltskidRam]):
    goal = "Win the Brine Basin"
    number = 0
    following = CracklePans


class SaltskidMenu(Menu[SaltskidRam]):
    first_stage = BrineBasin


STAGE_CLASSES = (BrineBasin, CracklePans, GypsumGate, MirageMile, DuneTeeth, GrandFlat)


class Wrapper(StateMachineGymWrapper[SaltskidRam]):
    start_state_cls = SaltskidMenu
    state_classes = (SaltskidMenu, *STAGE_CLASSES)
    ram_info_cls = SaltskidRam
    action_table = ACTION_TABLE
    levels = tuple((course.name.title(), (stage,)) for course, stage in zip(COURSES, STAGE_CLASSES, strict=True))
