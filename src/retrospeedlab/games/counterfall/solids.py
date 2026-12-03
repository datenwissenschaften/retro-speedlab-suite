from collections.abc import Iterator

from retrospeedlab.games.counterfall.codes import BELT_LEFT, BELT_RIGHT, EMPTY, GATE, GLASS, PLATE, SPIKES, WALL
from retrospeedlab.games.counterfall.grid import Room
from retrospeedlab.games.counterfall.layout import (
    GATE_OPEN,
    GLASS_BROKEN,
    HERO_X,
    HERO_Y,
    WEIGHT_PRESENT,
    WEIGHT_SIZE,
    WEIGHT_Y,
    WEIGHTS,
)
from retrospeedlab.games.counterfall.tuning import BALLAST, COLUMNS, HERO_HEIGHT, HERO_WIDTH, ROWS, SUBPIXELS, TILE
from retrospeedlab.games.shared.ram import Memory, signed_word

HERO_SOLID = frozenset({WALL, BELT_LEFT, BELT_RIGHT, GATE, PLATE, GLASS})
BALLAST_SOLID = HERO_SOLID | SPIKES


def glass_broken(ram: Memory, index: int) -> bool:
    return bool(ram[GLASS_BROKEN + index // 8] >> index % 8 & 1)


def tile_code(ram: Memory, room: Room, cell: int) -> int:
    code = room.tiles[cell]
    if code == GATE and ram[GATE_OPEN]:
        return EMPTY
    if code == GLASS and glass_broken(ram, room.glass[cell]):
        return EMPTY
    return code


def cells(left: int, top: int, width: int, height: int) -> Iterator[int]:
    first_row, last_row = max(0, top // TILE), min(ROWS - 1, (top + height - 1) // TILE)
    first_column, last_column = max(0, left // TILE), min(COLUMNS - 1, (left + width - 1) // TILE)
    for row in range(first_row, last_row + 1):
        for column in range(first_column, last_column + 1):
            yield row * COLUMNS + column


def overlaps(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> bool:
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def ballast_top(ram: Memory, slot: int) -> int:
    return signed_word(ram, WEIGHTS + slot * WEIGHT_SIZE + WEIGHT_Y) // SUBPIXELS


def ballast_boxes(ram: Memory, room: Room, skip: int) -> Iterator[tuple[int, int, int, int]]:
    for slot, (x, _) in enumerate(room.ballast):
        if slot != skip and ram[WEIGHTS + slot * WEIGHT_SIZE + WEIGHT_PRESENT]:
            yield x, ballast_top(ram, slot), BALLAST, BALLAST


def hero_pixel(ram: Memory) -> tuple[int, int]:
    return signed_word(ram, HERO_X) // SUBPIXELS, signed_word(ram, HERO_Y) // SUBPIXELS


def hero_box(ram: Memory) -> tuple[int, int, int, int]:
    x, y = hero_pixel(ram)
    return x, y, HERO_WIDTH, HERO_HEIGHT


def hero_blocked(ram: Memory, room: Room, left: int, top: int) -> bool:
    if any(tile_code(ram, room, cell) in HERO_SOLID for cell in cells(left, top, HERO_WIDTH, HERO_HEIGHT)):
        return True
    box = (left, top, HERO_WIDTH, HERO_HEIGHT)
    return any(overlaps(box, other) for other in ballast_boxes(ram, room, -1))


def ballast_tiles_blocked(ram: Memory, room: Room, left: int, top: int) -> bool:
    return any(tile_code(ram, room, cell) in BALLAST_SOLID for cell in cells(left, top, BALLAST, BALLAST))
