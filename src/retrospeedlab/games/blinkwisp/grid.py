from retrospeedlab.games.blinkwisp.areas import AREAS
from retrospeedlab.games.blinkwisp.blueprint import Chamber, Room, compile_room
from retrospeedlab.games.blinkwisp.chambers import chamber
from retrospeedlab.games.blinkwisp.codes import (
    BACKSLASH,
    BRAZIER,
    CRYSTAL,
    FLOOR,
    GATE,
    GRATE,
    SLASH,
    TIMBER,
    WALL,
)
from retrospeedlab.games.blinkwisp.endless_run import cleared, endless
from retrospeedlab.games.blinkwisp.layout import AREA, BROKEN, ENDLESS_SEED, FLIPPED, GATE_OPEN, ROOM
from retrospeedlab.games.blinkwisp.looks import room_looks
from retrospeedlab.games.blinkwisp.tuning import COLUMNS, ROWS, TILE
from retrospeedlab.games.shared.ram import Memory, word

HERO_SOLID = frozenset({WALL, GRATE, BRAZIER, GATE, SLASH, BACKSLASH, TIMBER, CRYSTAL})
WISP_SOLID = frozenset({WALL, BRAZIER, GATE, TIMBER, CRYSTAL})
CHANGING = frozenset({GATE, TIMBER, SLASH, BACKSLASH})
MIRRORS = frozenset({SLASH, BACKSLASH})
HALF_TILE = TILE // 2

ROOMS = tuple(tuple(compile_room(plan) for plan in area.rooms) for area in AREAS)
CAMPAIGN = tuple(tuple(Chamber(room, room_looks(room)) for room in area) for area in ROOMS)


def room_at(area: int, room: int) -> Room:
    return ROOMS[area][room]


def chamber_in(ram: Memory, index: int) -> Chamber:
    if endless(ram):
        return chamber(word(ram, ENDLESS_SEED), cleared(ram))
    return CAMPAIGN[ram[AREA]][index]


def room_in(ram: Memory, index: int) -> Room:
    return chamber_in(ram, index).room


def current_room(ram: Memory) -> Room:
    return room_in(ram, ram[ROOM])


def cell_center(cell: int) -> tuple[int, int]:
    return cell % COLUMNS * TILE + HALF_TILE, cell // COLUMNS * TILE + HALF_TILE


def changed(room: Room, cell: int, code: int, broken: int, flipped: int, gate_open: int) -> int:
    if code == GATE:
        return FLOOR if gate_open else GATE
    if code == TIMBER:
        return FLOOR if broken >> room.timber_index(cell) & 1 else TIMBER
    if flipped:
        return BACKSLASH if code == SLASH else SLASH
    return code


def cell_code(ram: Memory, room: Room, cell: int) -> int:
    code = room.tiles[cell]
    if code not in CHANGING:
        return code
    return changed(room, cell, code, word(ram, BROKEN), ram[FLIPPED], ram[GATE_OPEN])


def hero_tile(ram: Memory, room: Room, x: int, y: int) -> int:
    column = min(COLUMNS - 1, max(0, x // TILE))
    row = min(ROWS - 1, max(0, y // TILE))
    return cell_code(ram, room, row * COLUMNS + column)


def on_screen(x: int, y: int) -> bool:
    return 0 <= x < COLUMNS * TILE and 0 <= y < ROWS * TILE


def wisp_tile(ram: Memory, room: Room, x: int, y: int) -> int:
    if not on_screen(x, y):
        return WALL
    return cell_code(ram, room, cell_at(x, y))


def cell_at(x: int, y: int) -> int:
    if not on_screen(x, y):
        raise ValueError(f"({x}, {y}) is off the screen and has no cell")
    return y // TILE * COLUMNS + x // TILE
