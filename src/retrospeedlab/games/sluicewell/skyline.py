from collections.abc import Sequence

from retrospeedlab.games.sluicewell.codes import EMPTY
from retrospeedlab.games.sluicewell.layout import BUMPS, HOLES, STACK
from retrospeedlab.games.sluicewell.tuning import BYTE_LIMIT, COLUMNS, ROWS
from retrospeedlab.games.sluicewell.well import well_cells

Cells = Sequence[int]


def column_height(cells: Cells, x: int) -> int:
    for y in range(ROWS):
        if cells[y * COLUMNS + x] != EMPTY:
            return ROWS - y
    return 0


def heights(cells: Cells) -> tuple[int, ...]:
    return tuple(column_height(cells, x) for x in range(COLUMNS))


def holes(cells: Cells) -> int:
    found = 0
    for x in range(COLUMNS):
        top = ROWS - column_height(cells, x)
        found += sum(1 for y in range(top, ROWS) if cells[y * COLUMNS + x] == EMPTY)
    return found


def bumpiness(tops: tuple[int, ...]) -> int:
    return sum(abs(left - right) for left, right in zip(tops, tops[1:]))


def survey(ram: bytearray) -> None:
    cells = well_cells(ram)
    tops = heights(cells)
    ram[STACK], ram[HOLES], ram[BUMPS] = max(tops), holes(cells), min(BYTE_LIMIT, bumpiness(tops))
