from dataclasses import dataclass
from string import capwords
from typing import ClassVar

from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.games.windrung.codes import CLEAR, COLLAPSE, INTRO, LOST, PLAY, STORY, TITLE, WON
from retrospeedlab.games.windrung.courses import Course
from retrospeedlab.games.windrung.drift import distance_at
from retrospeedlab.games.windrung.field import layer_of
from retrospeedlab.games.windrung.hazards import charged
from retrospeedlab.games.windrung.layout import (
    BALLOON_X,
    BALLOON_Y,
    COURSE_CLOCK,
    DELIVERY,
    ENDLESS,
    LIVES,
    MODE,
    SKY,
    VELOCITY_X,
    VELOCITY_Y,
)
from retrospeedlab.games.windrung.skies import LAST_SKY, SKIES, SKY_NAMES
from retrospeedlab.games.windrung.tuning import DELIVERIES_PER_SKY, FIELD_HEIGHT, SUBPIXELS
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 6
FAR_AWAY = 4000
DANGER = 400
DELIVERY_PROGRESS = 2 * FAR_AWAY
SPEED_CELL = 8
SIGN_BIT = 0x80
BYTE = 0x100
PLAY_MODES = frozenset({INTRO, PLAY, CLEAR})
STEERING = {"": "", " left": "LEFT", " right": "RIGHT"}

ACTIONS: dict[str, Press] = {
    **{f"drift{name}": held(button, FRAMES_PER_DECISION) for name, button in STEERING.items()},
    **{
        f"burn{name}": held("+".join(filter(None, ("A", button))), FRAMES_PER_DECISION)
        for name, button in STEERING.items()
    },
    **{
        f"vent{name}": held("+".join(filter(None, ("B", button))), FRAMES_PER_DECISION)
        for name, button in STEERING.items()
    },
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def signed(value: int) -> int:
    return value - BYTE if value & SIGN_BIT else value


@dataclass(frozen=True)
class WindrungRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "sky": Shown("Sky", True),
        "letter": Shown("Letter", True),
        "lives": Shown("Balloons", False),
        "altitude": Shown("Altitude", False),
        "wind": Shown("Wind", False),
    }
    mode: int = ram(MODE)
    sky: int = ram(SKY)
    delivery: int = ram(DELIVERY)
    endless: int = ram(ENDLESS)
    lives: int = ram(LIVES)
    x_low: int = ram(BALLOON_X)
    x_high: int = ram(BALLOON_X + 1)
    y_low: int = ram(BALLOON_Y)
    y_high: int = ram(BALLOON_Y + 1)
    velocity_x: int = ram(VELOCITY_X)
    velocity_y: int = ram(VELOCITY_Y)
    clock_low: int = ram(COURSE_CLOCK)
    clock_high: int = ram(COURSE_CLOCK + 1)

    def campaign(self) -> bool:
        return not self.endless and self.sky <= LAST_SKY and self.delivery < DELIVERIES_PER_SKY

    def in_play(self) -> bool:
        return self.campaign() and self.mode in PLAY_MODES

    def course(self) -> Course:
        return SKIES[min(self.sky, LAST_SKY)].courses[min(self.delivery, DELIVERIES_PER_SKY - 1)]

    def point(self) -> tuple[int, int]:
        return (self.x_low | self.x_high << 8) // SUBPIXELS, (self.y_low | self.y_high << 8) // SUBPIXELS

    def clock(self) -> int:
        return self.clock_low | self.clock_high << 8

    def altitude(self) -> int:
        return max(0, FIELD_HEIGHT - self.point()[1])

    def wind(self) -> int:
        return self.course().winds[layer_of(self.point()[1])]

    def describe(self) -> dict[str, int]:
        return {
            "sky": self.sky,
            "letter": self.delivery,
            "lives": self.lives,
            "altitude": self.altitude(),
            "wind": self.wind(),
        }

    def guide(self) -> int:
        course, point = self.course(), self.point()
        danger = DANGER if charged(course, point, signed(self.velocity_x), self.clock()) else 0
        return max(0, FAR_AWAY - distance_at(course, point) - danger)

    def progress(self) -> int:
        if not self.in_play():
            return 0
        delivered = self.delivery * DELIVERY_PROGRESS
        if self.mode == CLEAR:
            return delivered + DELIVERY_PROGRESS
        return delivered + self.guide()

    def position(self) -> Position | None:
        if not self.in_play():
            return None
        x, y = self.point()
        return Position(self.sky * DELIVERIES_PER_SKY + self.delivery, x, y, 0, True)

    def remaining_lives(self) -> int:
        return self.lives

    def level(self) -> int:
        return self.sky

    def dynamics(self) -> tuple[int, ...]:
        return signed(self.velocity_x) // SPEED_CELL, signed(self.velocity_y) // SPEED_CELL

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode in (LOST, COLLAPSE)

    def finished(self) -> bool:
        return self.mode in WON


class StormEye(Stage[WindrungRam]):
    goal = "Deliver the last letter into the Storm Eye"
    number = 5
    following = None


class SpirePeaks(Stage[WindrungRam]):
    goal = "Deliver over Spire Peaks"
    number = 4
    following = StormEye


class ThunderClouds(Stage[WindrungRam]):
    goal = "Deliver through the Thunderhead"
    number = 3
    following = SpirePeaks


class GullCoast(Stage[WindrungRam]):
    goal = "Deliver along Gull Coast"
    number = 2
    following = ThunderClouds


class ChimneyRow(Stage[WindrungRam]):
    goal = "Deliver over Chimney Row"
    number = 1
    following = GullCoast


class MeadowHills(Stage[WindrungRam]):
    goal = "Deliver over Meadow Hills"
    number = 0
    following = ChimneyRow


class WindrungMenu(Menu[WindrungRam]):
    first_stage = MeadowHills


STAGE_CLASSES = (MeadowHills, ChimneyRow, GullCoast, ThunderClouds, SpirePeaks, StormEye)


class Wrapper(StateMachineGymWrapper[WindrungRam]):
    start_state_cls = WindrungMenu
    state_classes = (WindrungMenu, *STAGE_CLASSES)
    ram_info_cls = WindrungRam
    action_table = ACTION_TABLE
    levels = tuple((capwords(name), (stage,)) for name, stage in zip(SKY_NAMES, STAGE_CLASSES, strict=True))
