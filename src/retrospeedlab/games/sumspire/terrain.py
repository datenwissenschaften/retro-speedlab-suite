from collections.abc import Iterator

from retrospeedlab.games.sumspire.floors import CRUMBLE, EMPTY, LEDGE, SOLID, SPIKE, SPRING, Floor
from retrospeedlab.games.sumspire.layout import CRUMBLED
from retrospeedlab.games.sumspire.tuning import COLUMNS, ROWS

TILE_SHIFT = 4
WALLS = frozenset({SOLID, SPRING, CRUMBLE})
FLOORS = WALLS | {LEDGE}


def crumbled(ram: bytes | bytearray, floor: Floor, index: int) -> bool:
    flag = floor.crumbles[index]
    return bool(ram[CRUMBLED + (flag >> 3)] & (1 << (flag & 7)))


def crumble(ram: bytearray, floor: Floor, column: int, row: int) -> None:
    flag = floor.crumbles[row * COLUMNS + column]
    ram[CRUMBLED + (flag >> 3)] |= 1 << (flag & 7)


def kind_at(ram: bytes | bytearray, floor: Floor, column: int, row: int) -> int:
    if column < 0 or column >= COLUMNS or row < 0 or row >= ROWS:
        return SOLID
    index = row * COLUMNS + column
    kind = floor.kinds[index]
    if kind == CRUMBLE and crumbled(ram, floor, index):
        return EMPTY
    return kind


def kind_under(ram: bytes | bytearray, floor: Floor, x: int, y: int) -> int:
    return kind_at(ram, floor, x >> TILE_SHIFT, y >> TILE_SHIFT)


def walled(ram: bytes | bytearray, floor: Floor, x: int, y: int) -> bool:
    return kind_under(ram, floor, x, y) in WALLS


def floored(ram: bytes | bytearray, floor: Floor, x: int, y: int) -> bool:
    return kind_under(ram, floor, x, y) in FLOORS


def columns(left: int, right: int) -> range:
    return range(left >> TILE_SHIFT, (right >> TILE_SHIFT) + 1)


def rows(top: int, bottom: int) -> range:
    return range(top >> TILE_SHIFT, (bottom >> TILE_SHIFT) + 1)


def kinds_in(ram: bytes | bytearray, floor: Floor, box: tuple[int, int, int, int]) -> Iterator[int]:
    left, top, right, bottom = box
    for column in columns(left, right):
        for row in rows(top, bottom):
            yield kind_at(ram, floor, column, row)


def box_walled(ram: bytes | bytearray, floor: Floor, box: tuple[int, int, int, int]) -> bool:
    return any(kind in WALLS for kind in kinds_in(ram, floor, box))


def spiked(ram: bytes | bytearray, floor: Floor, box: tuple[int, int, int, int]) -> bool:
    return any(kind == SPIKE for kind in kinds_in(ram, floor, box))
