from retrospeedlab.games.deepset.codes import CRUMBLE, EMPTY, HAZARDS, LEDGE, MORTAR
from retrospeedlab.games.deepset.grid import Depth
from retrospeedlab.games.deepset.layout import CRUMBLED, PAVED
from retrospeedlab.games.deepset.tuning import COLUMNS, TILE
from retrospeedlab.games.shared.ram import Memory

BITS = 8


def bit(ram: Memory, base: int, index: int) -> bool:
    return bool(ram[base + index // BITS] >> index % BITS & 1)


def set_bit(ram: bytearray, base: int, index: int, on: bool) -> None:
    mask = 1 << index % BITS
    address = base + index // BITS
    ram[address] = ram[address] | mask if on else ram[address] & ~mask


def tile_at(ram: Memory, depth: Depth, column: int, row: int) -> int:
    code = depth.code(column, row)
    if code in HAZARDS and bit(ram, PAVED, depth.hazards[row * COLUMNS + column]):
        return MORTAR
    if code == CRUMBLE and bit(ram, CRUMBLED, depth.crumbles[row * COLUMNS + column]):
        return EMPTY
    return code


def pave(ram: bytearray, depth: Depth, column: int, row: int) -> bool:
    if depth.code(column, row) not in HAZARDS or tile_at(ram, depth, column, row) == MORTAR:
        return False
    set_bit(ram, PAVED, depth.hazards[row * COLUMNS + column], True)
    return True


def melt(ram: bytearray, depth: Depth, column: int, row: int) -> bool:
    if tile_at(ram, depth, column, row) != MORTAR:
        return False
    set_bit(ram, PAVED, depth.hazards[row * COLUMNS + column], False)
    return True


def crumble(ram: bytearray, depth: Depth, column: int, row: int) -> bool:
    if tile_at(ram, depth, column, row) != CRUMBLE:
        return False
    set_bit(ram, CRUMBLED, depth.crumbles[row * COLUMNS + column], True)
    return True


def cell_span(start: int, size: int) -> range:
    return range(start // TILE, (start + size - 1) // TILE + 1)


def box_codes(ram: Memory, depth: Depth, box: tuple[int, int, int, int]) -> set[int]:
    x, y, width, height = box
    return {tile_at(ram, depth, column, row) for row in cell_span(y, height) for column in cell_span(x, width)}


def ledge_top(ram: Memory, depth: Depth, x: int, width: int, foot: int) -> bool:
    if foot % TILE:
        return False
    return any(tile_at(ram, depth, column, foot // TILE) == LEDGE for column in cell_span(x, width))
