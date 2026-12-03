from retrospeedlab.games.blinkwisp.areas import BOSS_AREA
from retrospeedlab.games.blinkwisp.blueprint import Room
from retrospeedlab.games.blinkwisp.body import hero_center, place_hero
from retrospeedlab.games.blinkwisp.boss import wake_boss
from retrospeedlab.games.blinkwisp.codes import DOOR, EAST, GATE, GLINT, NORTH, SOUTH, WEST
from retrospeedlab.games.blinkwisp.effects import burst, shake, signal
from retrospeedlab.games.blinkwisp.fixtures import all_lit
from retrospeedlab.games.blinkwisp.grid import cell_at, cell_center, current_room
from retrospeedlab.games.blinkwisp.layout import (
    AREA,
    BLINK_GLOW,
    BROKEN,
    ENTRY_X,
    ENTRY_Y,
    FLIPPED,
    GATE_OPEN,
    INVULNERABLE,
    KNOCK_TIMER,
    LIT,
    OLD_BROKEN,
    OLD_FLIPPED,
    OLD_GATE_OPEN,
    OLD_LIT,
    ROOM,
    ROOM_CLOCK,
    ROOMS_SEEN,
    WISP_COOLDOWN,
    WISP_FIRE,
    WISP_FLYING,
)
from retrospeedlab.games.blinkwisp.moths import living, spawn_moths
from retrospeedlab.games.blinkwisp.tuning import COLUMNS, ROOM_HEIGHT, ROOM_WIDTH, ROWS, TILE
from retrospeedlab.games.shared.ram import set_word, word

GATE_SHAKE = 10
HALF_TILE = TILE // 2


def objectives_met(ram: bytes | bytearray, room: Room) -> bool:
    return all_lit(ram, room) and not living(ram)


def enter_room(ram: bytearray, room_index: int, x: int, y: int) -> None:
    ram[ROOM] = room_index
    room = current_room(ram)
    set_word(ram, LIT, 0)
    set_word(ram, BROKEN, 0)
    ram[FLIPPED] = 0
    ram[WISP_FLYING], ram[WISP_FIRE], ram[WISP_COOLDOWN] = 0, 0, 0
    ram[INVULNERABLE], ram[KNOCK_TIMER], ram[BLINK_GLOW] = 0, 0, 0
    ram[ROOMS_SEEN] |= 1 << room_index
    ram[ROOM_CLOCK] = 0
    place_hero(ram, x, y)
    set_word(ram, ENTRY_X, x)
    set_word(ram, ENTRY_Y, y)
    spawn_moths(ram, room)
    ram[GATE_OPEN] = int(objectives_met(ram, room) or room.tiles[cell_at(*clamped(x, y))] == GATE)
    if ram[AREA] == BOSS_AREA:
        wake_boss(ram)


def clamped(x: int, y: int) -> tuple[int, int]:
    return min(ROOM_WIDTH - 1, max(0, x)), min(ROOM_HEIGHT - 1, max(0, y))


def reenter(ram: bytearray) -> None:
    enter_room(ram, ram[ROOM], word(ram, ENTRY_X), word(ram, ENTRY_Y))


def remember(ram: bytearray) -> None:
    ram[OLD_LIT : OLD_LIT + 2] = ram[LIT : LIT + 2]
    ram[OLD_BROKEN : OLD_BROKEN + 2] = ram[BROKEN : BROKEN + 2]
    ram[OLD_FLIPPED], ram[OLD_GATE_OPEN] = ram[FLIPPED], ram[GATE_OPEN]


def arrival(edge: int, x: int, y: int) -> tuple[int, int]:
    if edge == EAST:
        return HALF_TILE, y
    if edge == WEST:
        return ROOM_WIDTH - HALF_TILE, y
    if edge == NORTH:
        return x, ROOM_HEIGHT - HALF_TILE
    return x, HALF_TILE


def walk_through(ram: bytearray, edge: int, target: int) -> None:
    remember(ram)
    enter_room(ram, target, *arrival(edge, *hero_center(ram)))


def update_gate(ram: bytearray, room: Room) -> None:
    if ram[GATE_OPEN] or not objectives_met(ram, room):
        return
    ram[GATE_OPEN] = 1
    for cell, code in enumerate(room.tiles):
        if code == GATE:
            burst(ram, *cell_center(cell), GLINT, 6)
    shake(ram, GATE_SHAKE)
    signal(ram, DOOR)


def along_edge(ram: bytes | bytearray, edge: int) -> int:
    x, y = hero_center(ram)
    if edge in (EAST, WEST):
        return min(ROWS - 1, max(0, y // TILE))
    return min(COLUMNS - 1, max(0, x // TILE))


def edge_crossed(ram: bytes | bytearray) -> int | None:
    x, y = hero_center(ram)
    if x < 0:
        return WEST
    if x >= ROOM_WIDTH:
        return EAST
    if y < 0:
        return NORTH
    if y >= ROOM_HEIGHT:
        return SOUTH
    return None
