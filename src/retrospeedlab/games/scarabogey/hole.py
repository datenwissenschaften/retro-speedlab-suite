from dataclasses import dataclass

from retrospeedlab.games.scarabogey.codes import (
    BED,
    CUP,
    GRASS,
    HEDGE,
    SAND,
    SLOPE_DOWN,
    SLOPE_LEFT,
    SLOPE_RIGHT,
    SLOPE_UP,
    TEE,
    WALL,
    WATER,
)
from retrospeedlab.games.scarabogey.tuning import COLUMNS, SUBPIXELS, TILE, TILE_SHIFT, VIEW_ROWS

LEGEND = {
    ".": GRASS,
    "#": WALL,
    "%": BED,
    "=": HEDGE,
    "~": WATER,
    ":": SAND,
    "^": SLOPE_UP,
    "v": SLOPE_DOWN,
    "<": SLOPE_LEFT,
    ">": SLOPE_RIGHT,
    "O": CUP,
    "T": TEE,
}
SYMBOLS = {kind: symbol for symbol, kind in LEGEND.items()}
HALF_TILE = TILE // 2
WALL_ROW = "#" * COLUMNS


@dataclass(slots=True, frozen=True, eq=False)
class Hole:
    name: str
    par: int
    theme: int
    rows: int
    tiles: bytes
    tee: tuple[int, int]
    cup: tuple[int, int]

    def kind(self, column: int, row: int) -> int:
        if not (0 <= column < COLUMNS and 0 <= row < self.rows):
            return WALL
        return self.tiles[row * COLUMNS + column]

    def kind_at(self, x: int, y: int) -> int:
        return self.kind(x >> TILE_SHIFT, y >> TILE_SHIFT)

    def centre(self, cell: tuple[int, int]) -> tuple[int, int]:
        return (cell[0] * TILE + HALF_TILE) * SUBPIXELS, (cell[1] * TILE + HALF_TILE) * SUBPIXELS


def only(rows: tuple[str, ...], symbol: str) -> tuple[int, int]:
    found = [(column, row) for row, line in enumerate(rows) for column, char in enumerate(line) if char == symbol]
    if len(found) != 1:
        raise ValueError(f"A hole needs exactly one {symbol!r}, found {len(found)}")
    return found[0]


def framed(rows: tuple[str, ...]) -> tuple[str, ...]:
    missing = max(0, VIEW_ROWS - len(rows))
    return (WALL_ROW,) * (missing // 2) + rows + (WALL_ROW,) * (missing - missing // 2)


def parse_hole(name: str, par: int, theme: int, drawn: tuple[str, ...]) -> Hole:
    rows = framed(drawn)
    widths = {len(line) for line in rows}
    if widths != {COLUMNS}:
        raise ValueError(f"{name} rows must be {COLUMNS} wide, not {sorted(widths)}")
    unknown = {char for line in rows for char in line} - set(LEGEND)
    if unknown:
        raise ValueError(f"{name} uses unknown tiles {sorted(unknown)}")
    tiles = bytes(LEGEND[char] for line in rows for char in line)
    return Hole(name, par, theme, len(rows), tiles, only(rows, "T"), only(rows, "O"))
