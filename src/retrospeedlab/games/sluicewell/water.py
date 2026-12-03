from retrospeedlab.games.shared.ram import Memory
from retrospeedlab.games.sluicewell.layout import WATER
from retrospeedlab.games.sluicewell.tuning import (
    MAX_WATER,
    NOTCH_PIXELS,
    NOTCHES_PER_ROW,
    ROWS,
    SLUICE_ROWS,
    WELL_BOTTOM,
)


def submerged(ram: Memory, row: int) -> bool:
    return (ROWS - 1 - row) * NOTCHES_PER_ROW < ram[WATER]


def raise_water(ram: bytearray, notches: int) -> None:
    ram[WATER] = min(MAX_WATER, ram[WATER] + notches)


def drain(ram: bytearray, rows: int) -> bool:
    if rows >= SLUICE_ROWS:
        ram[WATER] = 0
        return True
    ram[WATER] = max(0, ram[WATER] - rows * NOTCHES_PER_ROW)
    return False


def water_rows(ram: Memory) -> int:
    return (ram[WATER] + NOTCHES_PER_ROW - 1) // NOTCHES_PER_ROW


def surface_y(notches: int) -> int:
    return WELL_BOTTOM - notches * NOTCH_PIXELS
