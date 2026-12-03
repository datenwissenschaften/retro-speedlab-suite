from dataclasses import dataclass

from retrospeedlab.games.sumspire.heavy import mirrored
from retrospeedlab.games.sumspire.plans import FloorPlan
from retrospeedlab.games.sumspire.tuning import COLUMNS, ROWS

FOE_MARKERS = "abcdefghijklmnop"
WALL, AIR, START, DOOR = "#", ".", "P", "D"
INTERIOR = range(1, COLUMNS - 1)
STOREY_ROWS = (11, 8, 5, 2)
PLATFORM_ROWS = (9, 6, 3)
TOP = len(STOREY_ROWS) - 1


@dataclass(slots=True, frozen=True)
class Design:
    plan: FloorPlan
    tagline: str
    start_power: int
    growth: tuple[int, int]


@dataclass(slots=True)
class Sketch:
    grid: list[list[str]]
    foes: dict[str, tuple[int, int]]

    def at(self, column: int, row: int) -> str:
        return self.grid[row][column]

    def put(self, column: int, row: int, char: str) -> None:
        self.grid[row][column] = char

    def fill(self, row: int, line: str) -> None:
        if len(line) != len(INTERIOR):
            raise ValueError(f"A platform line spans {len(INTERIOR)} tiles, not {len(line)}")
        self.grid[row][INTERIOR.start : INTERIOR.stop] = list(line)

    def add_foe(self, column: int, row: int, kind: int, value: int) -> None:
        marker = FOE_MARKERS[len(self.foes)]
        self.put(column, row, marker)
        self.foes[marker] = (kind, value)

    def plan(self, flip: bool) -> FloorPlan:
        rows = tuple("".join(line) for line in self.grid)
        return FloorPlan(mirrored(rows) if flip else rows, dict(self.foes))


def blank_sketch() -> Sketch:
    edge = [WALL] * COLUMNS
    middle = [WALL] + [AIR] * len(INTERIOR) + [WALL]
    return Sketch([list(edge)] + [list(middle) for _ in range(ROWS - 2)] + [list(edge)], {})
