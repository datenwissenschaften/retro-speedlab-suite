from dataclasses import dataclass

from retrospeedlab.games.floeporter.codes import CRATE, DOCK, ICE, RIDGE, SEA, SNOW, THIN, WATER
from retrospeedlab.games.floeporter.tuning import CELLS, COLUMNS, ROWS

Plan = tuple[str, ...]
TILES = {" ": SEA, ".": ICE, ":": SNOW, "-": THIN, "~": WATER, "x": DOCK, "#": RIDGE}
CRATES = {"o": ICE, "O": DOCK, "s": SNOW}
PORTERS = {"@": ICE, "+": DOCK, "&": SNOW}


@dataclass(slots=True, frozen=True)
class Room:
    cells: bytes
    porter: int
    par: int


def symbol_cell(symbol: str) -> int:
    if symbol in CRATES:
        return CRATES[symbol] | CRATE
    if symbol in PORTERS:
        return PORTERS[symbol]
    if symbol not in TILES:
        raise ValueError(f"Unknown room symbol {symbol!r}")
    return TILES[symbol]


def build_room(plan: Plan, par: int) -> Room:
    width, height = max(len(line) for line in plan), len(plan)
    if width > COLUMNS or height > ROWS:
        raise ValueError(f"A room is at most {COLUMNS}x{ROWS}, not {width}x{height}")
    left, top = (COLUMNS - width) // 2, (ROWS - height) // 2
    cells, porters = bytearray(CELLS), list[int]()
    for row, line in enumerate(plan):
        for column, symbol in enumerate(line):
            index = (top + row) * COLUMNS + left + column
            cells[index] = symbol_cell(symbol)
            if symbol in PORTERS:
                porters.append(index)
    if len(porters) != 1:
        raise ValueError(f"A room needs exactly one porter, not {len(porters)}")
    return Room(bytes(cells), porters[0], par)
