from collections.abc import Callable
from dataclasses import dataclass

from retrospeedlab.games.counterfall import cartridge
from retrospeedlab.games.counterfall.codes import CLEAR, DYING, PLAY, SPIKES, WALL
from retrospeedlab.games.counterfall.endless_canvas import LANES, Corridor
from retrospeedlab.games.counterfall.endless_rooms import endless_level
from retrospeedlab.games.counterfall.grid import Room
from retrospeedlab.games.counterfall.layout import (
    ENDLESS_CLEARED,
    ENDLESS_SEED,
    GRAVITY,
    GROUNDED,
    HERO_VX,
    MODE,
    ROOM,
)
from retrospeedlab.games.counterfall.solids import HERO_SOLID, hero_pixel
from retrospeedlab.games.counterfall.tuning import COLUMNS, SAW_REACH, TILE
from retrospeedlab.games.counterfall.world_map import current_room
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import signed_word, word

BLOCKING = HERO_SOLID | SPIKES
STOP_SLACK = 3
HERO_HALF = 3
WAIT_FRAMES = 4
ATTEMPTS = 120
MOVE_LIMIT = 900
IDLE = buttons_of("")
RIGHT = buttons_of("RIGHT")
FLIP = buttons_of("A")

Move = Callable[[bytearray], bool]


@dataclass(slots=True, frozen=True)
class Zone:
    first: int
    last: int

    def center(self) -> int:
        return (self.first + self.last + 1) * TILE // 2 - HERO_HALF


def near_saw(room: Room, column: int, lane: int | None, corridor: Corridor) -> bool:
    for saw in room.saws:
        if lane is not None and (saw.rows or saw.row != corridor.saw_row(lane)):
            continue
        ends = (saw.column * TILE, (saw.column + saw.columns) * TILE)
        if column * TILE <= max(ends) + SAW_REACH and min(ends) - SAW_REACH <= column * TILE + TILE - 1:
            return True
    return False


def in_pocket(room: Room, column: int) -> bool:
    return any(x // TILE <= column <= x // TILE + 1 for x, _ in room.ballast)


def lane_clear(room: Room, corridor: Corridor, lane: int, column: int) -> bool:
    if any(room.tiles[row * COLUMNS + column] in BLOCKING for row in corridor.lane_rows(lane)):
        return False
    if room.tiles[corridor.surface_row(lane) * COLUMNS + column] not in HERO_SOLID and not in_pocket(room, column):
        return False
    return not near_saw(room, column, lane, corridor)


def resting(room: Room, corridor: Corridor, column: int) -> bool:
    surfaces = (room.tiles[corridor.surface_row(lane) * COLUMNS + column] for lane in LANES)
    clear = all(lane_clear(room, corridor, lane, column) for lane in LANES)
    return clear and all(surface == WALL for surface in surfaces) and not near_saw(room, column, None, corridor)


def rest_zones(room: Room, corridor: Corridor) -> list[Zone]:
    zones: list[Zone] = []
    for column in range(COLUMNS):
        if not resting(room, corridor, column):
            continue
        if zones and zones[-1].last == column - 1:
            zones[-1] = Zone(zones[-1].first, column)
        else:
            zones.append(Zone(column, column))
    return zones


def stretch_lanes(room: Room, corridor: Corridor, start: Zone, end: Zone) -> list[int]:
    columns = range(start.last + 1, end.first)
    return [lane for lane in LANES if all(lane_clear(room, corridor, lane, column) for column in columns)]


def timed(room: Room, corridor: Corridor, start: Zone, end: Zone) -> bool:
    columns = range(start.last + 1, end.first)
    return any(near_saw(room, column, None, corridor) or in_pocket(room, column) for column in columns)


def walk_to(target: int) -> Move:
    def move(ram: bytearray) -> bool:
        for _ in range(MOVE_LIMIT):
            if ram[MODE] != PLAY:
                return False
            arrived = hero_pixel(ram)[0] >= target - STOP_SLACK
            if arrived and ram[GROUNDED] and not signed_word(ram, HERO_VX):
                return True
            cartridge.step(ram, IDLE if arrived else RIGHT)
        return False

    return move


def flip(ram: bytearray) -> bool:
    cartridge.step(ram, FLIP)
    for _ in range(MOVE_LIMIT):
        if ram[MODE] != PLAY:
            return False
        if ram[GROUNDED]:
            return True
        cartridge.step(ram, IDLE)
    return False


def walk_out(ram: bytearray) -> bool:
    room = ram[ROOM]
    for _ in range(MOVE_LIMIT):
        if ram[MODE] == CLEAR or (ram[MODE] == PLAY and ram[ROOM] != room):
            return True
        if ram[MODE] != PLAY:
            return False
        cartridge.step(ram, RIGHT)
    return False


def commit(ram: bytearray, move: Move) -> bytearray:
    for _ in range(ATTEMPTS):
        trial = bytearray(ram)
        if move(trial):
            return trial
        for _ in range(WAIT_FRAMES):
            cartridge.step(ram, IDLE)
        assert ram[MODE] != DYING, "Kit died while waiting in a rest zone"
    raise AssertionError("No safe moment to move on")


def clear_room(ram: bytearray) -> bytearray:
    room = current_room(ram)
    corridor = endless_level(word(ram, ENDLESS_SEED), word(ram, ENDLESS_CLEARED)).corridor
    zones = rest_zones(room, corridor)
    assert zones[-1].last == COLUMNS - 1, f"{room.name} has no rest zone at its exit"
    for zone, following in zip(zones, zones[1:]):
        assert zone.last > zone.first, f"{room.name} has a rest zone too narrow to flip in"
        lanes = stretch_lanes(room, corridor, zone, following)
        assert lanes, f"{room.name} blocks both lanes between columns {zone.last} and {following.first}"
        flipping = ram[GRAVITY] not in lanes
        if flipping or timed(room, corridor, zone, following):
            ram = commit(ram, walk_to(zone.center()))
        if flipping:
            ram = commit(ram, flip)
    return commit(ram, walk_out)


def clear_level(ram: bytearray) -> bytearray:
    while ram[MODE] == PLAY:
        ram = clear_room(ram)
    assert ram[MODE] == CLEAR
    return ram
