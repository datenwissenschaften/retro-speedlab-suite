from dataclasses import dataclass
from string import capwords
from typing import ClassVar

from retrospeedlab.games.hushbeat.clock import bpm
from retrospeedlab.games.hushbeat.codes import CAUGHT, STORY, TITLE, WON
from retrospeedlab.games.hushbeat.heists import HEISTS
from retrospeedlab.games.hushbeat.layout import (
    BUSTS,
    DASH_WAIT,
    HEIST,
    HERO_CELL,
    LOOT_TOTAL,
    MODE,
    PENDING_TEMPO,
    ROOM,
    ROOM_BEAT,
    ROOM_LOOT,
    TEMPO,
    TIMER,
)
from retrospeedlab.games.hushbeat.rules import loot_bit
from retrospeedlab.games.hushbeat.tuning import BEATS_PER_BAR, COLUMNS, TILE
from retrospeedlab.games.hushbeat.world_map import ROOMS
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 6
ROOMS_PER_HEIST = 8
ROOM_PROGRESS = 4096
PRIZE_PROGRESS = 1024
LOOT_PROGRESS = 256
CLOSING_PROGRESS = 8
FAR_AWAY = COLUMNS * 2

ACTIONS: dict[str, Press] = {
    "wait": held("", FRAMES_PER_DECISION),
    "step right": tapped("RIGHT", "", FRAMES_PER_DECISION),
    "step left": tapped("LEFT", "", FRAMES_PER_DECISION),
    "step up": tapped("UP", "", FRAMES_PER_DECISION),
    "step down": tapped("DOWN", "", FRAMES_PER_DECISION),
    "dash right": tapped("A+RIGHT", "", FRAMES_PER_DECISION),
    "dash left": tapped("A+LEFT", "", FRAMES_PER_DECISION),
    "dash up": tapped("A+UP", "", FRAMES_PER_DECISION),
    "dash down": tapped("A+DOWN", "", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def pair(values: list[int]) -> int:
    return values[0] | values[1] << 8


def distance(first: int, second: int) -> int:
    return abs(first % COLUMNS - second % COLUMNS) + abs(first // COLUMNS - second // COLUMNS)


@dataclass(frozen=True)
class HushbeatRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "heist": Shown("Heist", True),
        "room": Shown("Room", True),
        "loot in room": Shown("Loot in room", False),
        "haul": Shown("Haul", False),
        "busts": Shown("Busts", False),
        "bpm": Shown("BPM", False),
    }
    mode: int = ram(MODE)
    heist: int = ram(HEIST)
    room: int = ram(ROOM)
    thief_cell: int = ram(HERO_CELL)
    room_beat: list[int] = ram_array(ROOM_BEAT, 2)
    tempo: int = ram(TEMPO)
    next_tempo: int = ram(PENDING_TEMPO)
    room_loot: list[int] = ram_array(ROOM_LOOT, 2)
    haul: list[int] = ram_array(LOOT_TOTAL, 2)
    busts: list[int] = ram_array(BUSTS, 2)
    dash_wait: int = ram(DASH_WAIT)
    timer: list[int] = ram_array(TIMER, 3)

    def describe(self) -> dict[str, int]:
        return {
            "heist": self.heist,
            "room": self.room,
            "loot in room": pair(self.room_loot).bit_count(),
            "haul": pair(self.haul),
            "busts": pair(self.busts),
            "bpm": bpm(self.tempo),
        }

    def in_heist(self) -> bool:
        return self.heist < len(HEISTS) and self.playing() and not self.finished()

    def position(self) -> Position | None:
        if not self.in_heist() or self.failed():
            return None
        column, row = self.thief_cell % COLUMNS, self.thief_cell // COLUMNS
        return Position(self.heist * ROOMS_PER_HEIST + self.room, column * TILE, row * TILE, 0, False)

    def level(self) -> int:
        return self.heist

    def progress(self) -> int:
        if not self.in_heist():
            return 0
        room = ROOMS[self.heist][self.room]
        taken = pair(self.room_loot)
        prized = bool(taken & loot_bit(room, room.prize))
        target = room.exit if prized else room.prize
        closing = max(0, FAR_AWAY - distance(self.thief_cell, target)) * CLOSING_PROGRESS
        return self.room * ROOM_PROGRESS + prized * PRIZE_PROGRESS + taken.bit_count() * LOOT_PROGRESS + closing

    def dynamics(self) -> tuple[int, ...]:
        return self.tempo, self.next_tempo, pair(self.room_beat) % BEATS_PER_BAR, int(self.dash_wait > 0)

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode == CAUGHT

    def finished(self) -> bool:
        return self.mode in WON


class MaestrosSpire(Stage[HushbeatRam]):
    goal = "Steal the Maestro's crown"
    number = 5
    following = None


class GlasshouseManor(Stage[HushbeatRam]):
    goal = "Crack Glasshouse Manor"
    number = 4
    following = MaestrosSpire


class OperaCellars(Stage[HushbeatRam]):
    goal = "Crack the Opera Cellars"
    number = 3
    following = GlasshouseManor


class ClockworkBank(Stage[HushbeatRam]):
    goal = "Crack the Clockwork Bank"
    number = 2
    following = OperaCellars


class VelvetGallery(Stage[HushbeatRam]):
    goal = "Crack the Velvet Gallery"
    number = 1
    following = ClockworkBank


class PawnshopRow(Stage[HushbeatRam]):
    goal = "Crack Pawnshop Row"
    number = 0
    following = VelvetGallery


class HushbeatMenu(Menu[HushbeatRam]):
    first_stage = PawnshopRow


STAGE_CLASSES = (PawnshopRow, VelvetGallery, ClockworkBank, OperaCellars, GlasshouseManor, MaestrosSpire)


class Wrapper(StateMachineGymWrapper[HushbeatRam]):
    start_state_cls = HushbeatMenu
    state_classes = (HushbeatMenu, *STAGE_CLASSES)
    ram_info_cls = HushbeatRam
    action_table = ACTION_TABLE
    levels = tuple((capwords(heist.name), (stage,)) for heist, stage in zip(HEISTS, STAGE_CLASSES, strict=True))
