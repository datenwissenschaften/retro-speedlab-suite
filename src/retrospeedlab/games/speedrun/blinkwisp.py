from dataclasses import dataclass
from typing import ClassVar

from retrospeedlab.games.blinkwisp.areas import AREAS, BOSS_AREA
from retrospeedlab.games.blinkwisp.codes import DYING, STORY, TITLE, WON
from retrospeedlab.games.blinkwisp.gloam import MAX_HP
from retrospeedlab.games.blinkwisp.grid import ROOMS, room_at
from retrospeedlab.games.blinkwisp.layout import (
    AREA,
    BOSS_HP,
    BROKEN,
    FLIPPED,
    HEALTH,
    HERO_X,
    HERO_Y,
    LIT,
    MODE,
    MOTH_ALIVE,
    MOTH_SIZE,
    MOTH_SLOTS,
    MOTHS,
    ROOM,
    ROOMS_SEEN,
    WISP_FIRE,
    WISP_FLYING,
)
from retrospeedlab.games.blinkwisp.tuning import SUBPIXELS
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 4
ROOM_PROGRESS = 4096
FEAT_PROGRESS = 256
BOSS_HIT_PROGRESS = 1024
ROOMS_PER_AREA = 8
SIGN_BIT_16 = 0x8000
DIRECTIONS = ("UP", "DOWN", "LEFT", "RIGHT", "UP+LEFT", "UP+RIGHT", "DOWN+LEFT", "DOWN+RIGHT")


def aimed(direction: str, frames: int) -> Press:
    aim = f"B+{direction}"
    return (aim, f"{aim}+A") + held(aim, frames - 2)


ACTIONS: dict[str, Press] = {
    **{f"walk {direction.lower()}": held(direction, FRAMES_PER_DECISION) for direction in DIRECTIONS},
    **{f"throw {direction.lower()}": aimed(direction, FRAMES_PER_DECISION) for direction in DIRECTIONS},
    "blink": tapped("A", "", FRAMES_PER_DECISION),
    "recall": tapped("B", "", FRAMES_PER_DECISION),
    "wait": held("", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def signed(low: int, high: int) -> int:
    value = low | high << 8
    return value - 0x10000 if value & SIGN_BIT_16 else value


def bits(low: int, high: int) -> int:
    return bin(low | high << 8).count("1")


@dataclass(frozen=True)
class BlinkwispRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "stage": Shown("Area", True),
        "room": Shown("Room", True),
        "health": Shown("Health", False),
        "x": Shown("X", False),
        "y": Shown("Y", False),
    }
    mode: int = ram(MODE)
    area: int = ram(AREA)
    room: int = ram(ROOM)
    health: int = ram(HEALTH)
    x: list[int] = ram_array(HERO_X, 2)
    y: list[int] = ram_array(HERO_Y, 2)
    flying: int = ram(WISP_FLYING)
    fire: int = ram(WISP_FIRE)
    flipped: int = ram(FLIPPED)
    seen: int = ram(ROOMS_SEEN)
    lit: list[int] = ram_array(LIT, 2)
    broken: list[int] = ram_array(BROKEN, 2)
    moths: list[int] = ram_array(MOTHS, MOTH_SLOTS * MOTH_SIZE)
    boss_hp: int = ram(BOSS_HP)

    def describe(self) -> dict[str, int]:
        return {"stage": self.area, "room": self.room, "health": self.health}

    def position(self) -> Position | None:
        if not self.playing() or self.failed() or self.area >= len(AREAS):
            return None
        x, y = signed(*self.x) // SUBPIXELS, signed(*self.y) // SUBPIXELS
        return Position(
            area=self.area * ROOMS_PER_AREA + self.room, x=max(0, x), y=max(0, y), height=0, airborne=bool(self.flying)
        )

    def remaining_lives(self) -> int:
        return self.health

    def level(self) -> int:
        return self.area

    def burned(self) -> int:
        if self.room >= len(ROOMS[self.area]):
            return 0
        alive = sum(self.moths[slot * MOTH_SIZE + MOTH_ALIVE] for slot in range(MOTH_SLOTS))
        return len(room_at(self.area, self.room).moths) - alive

    def progress(self) -> int:
        if self.area == BOSS_AREA:
            return (MAX_HP - self.boss_hp) * BOSS_HIT_PROGRESS
        if self.area >= len(AREAS):
            return 0
        feats = bits(*self.lit) + bits(*self.broken) + self.burned()
        return bin(self.seen).count("1") * ROOM_PROGRESS + feats * FEAT_PROGRESS

    def dynamics(self) -> tuple[int, ...]:
        return self.flying, self.fire, self.flipped

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode == DYING

    def finished(self) -> bool:
        return self.mode in WON


class GloamMoth(Stage[BlinkwispRam]):
    goal = "Defeat the Gloam Moth"
    number = 5
    following = None


class ClockworkSpire(Stage[BlinkwispRam]):
    goal = "Clear Clockwork Spire"
    number = 4
    following = GloamMoth


class TimberForge(Stage[BlinkwispRam]):
    goal = "Clear Timber Forge"
    number = 3
    following = ClockworkSpire


class MothGarden(Stage[BlinkwispRam]):
    goal = "Clear Moth Garden"
    number = 2
    following = TimberForge


class MirrorGallery(Stage[BlinkwispRam]):
    goal = "Clear Mirror Gallery"
    number = 1
    following = MothGarden


class LamplitHall(Stage[BlinkwispRam]):
    goal = "Clear Lamplit Hall"
    number = 0
    following = MirrorGallery


class BlinkwispMenu(Menu[BlinkwispRam]):
    first_stage = LamplitHall


STAGE_CLASSES = (LamplitHall, MirrorGallery, MothGarden, TimberForge, ClockworkSpire, GloamMoth)


class Wrapper(StateMachineGymWrapper[BlinkwispRam]):
    start_state_cls = BlinkwispMenu
    state_classes = (BlinkwispMenu, *STAGE_CLASSES)
    ram_info_cls = BlinkwispRam
    action_table = ACTION_TABLE
    levels = tuple((area.name.title(), (stage,)) for area, stage in zip(AREAS, STAGE_CLASSES, strict=True))


WRAPPER = Wrapper
