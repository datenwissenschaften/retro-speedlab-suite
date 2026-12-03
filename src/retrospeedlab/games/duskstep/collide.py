from functools import cache

from retrospeedlab.games.duskstep.stage import column
from retrospeedlab.games.duskstep.tuning import BAND_ROWS, FOX_HEIGHT, FOX_WIDTH, SPIKE_INSET, SPIKE_LIFT, TILE
from retrospeedlab.games.shared.ram import Memory


@cache
def row_bits(top: int, height: int) -> int:
    first, last = max(0, top // TILE), min(BAND_ROWS - 1, (top + height - 1) // TILE)
    return sum(1 << row for row in range(first, last + 1))


def spanned(left: int, width: int) -> range:
    return range(left // TILE, (left + width - 1) // TILE + 1)


def solid_box(ram: Memory, layer: int, left: int, top: int) -> bool:
    bits = row_bits(top, FOX_HEIGHT)
    return any(column(ram, layer, number).solid & bits for number in spanned(left, FOX_WIDTH))


def spiked(ram: Memory, layer: int, left: int, top: int) -> bool:
    bits = row_bits(top, FOX_HEIGHT - SPIKE_LIFT)
    width = FOX_WIDTH - 2 * SPIKE_INSET
    return any(column(ram, layer, number).spike & bits for number in spanned(left + SPIKE_INSET, width))


def footing_row(ram: Memory, layer: int, left: int, row: int) -> bool:
    if not 0 <= row < BAND_ROWS:
        return False
    bit = 1 << row
    return any(
        (column(ram, layer, number).solid | column(ram, layer, number).ledge) & bit
        for number in spanned(left, FOX_WIDTH)
    )


def supported(ram: Memory, layer: int, left: int, top: int) -> bool:
    bottom = top + FOX_HEIGHT
    return bottom % TILE == 0 and footing_row(ram, layer, left, bottom // TILE)
