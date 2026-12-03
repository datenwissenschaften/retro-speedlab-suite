from collections.abc import Sequence
from dataclasses import dataclass

from retrospeedlab.games.counterfall.plans import RoomPlan, Saw
from retrospeedlab.games.counterfall.tuning import COLUMNS, ROWS
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word

FLOOR, CEILING = 0, 1
LANES = (FLOOR, CEILING)
ROLL_BITS = 8


class Dice:
    __slots__ = ("state",)

    def __init__(self, seed: int) -> None:
        self.state = bytearray(2)
        set_word(self.state, 0, seed)

    def roll(self, sides: int) -> int:
        return next_random(self.state, 0) * sides >> ROLL_BITS

    def pick[Item](self, items: Sequence[Item]) -> Item:
        return items[self.roll(len(items))]


@dataclass(slots=True, frozen=True)
class Corridor:
    top: int
    bottom: int

    def lane_row(self, lane: int) -> int:
        return self.bottom if lane == FLOOR else self.top

    def lane_rows(self, lane: int) -> tuple[int, int]:
        return (self.bottom - 1, self.bottom) if lane == FLOOR else (self.top, self.top + 1)

    def surface_row(self, lane: int) -> int:
        return self.bottom + 1 if lane == FLOOR else self.top - 1

    def saw_row(self, lane: int) -> int:
        return self.bottom if lane == FLOOR else self.top + 1


class Canvas:
    __slots__ = ("corridor", "rows")

    def __init__(self, corridor: Corridor) -> None:
        self.corridor = corridor
        self.rows = [["#"] * COLUMNS for _ in range(ROWS)]
        self.fill((corridor.top, corridor.bottom + 1), (0, COLUMNS), ".")

    def fill(self, rows: tuple[int, int], columns: tuple[int, int], mark: str) -> None:
        for row in range(*rows):
            self.rows[row][columns[0] : columns[1]] = [mark] * (columns[1] - columns[0])

    def spike(self, lane: int, start: int, width: int) -> None:
        row = self.corridor.lane_row(lane)
        self.fill((row, row + 1), (start, start + width), "^" if lane == FLOOR else "v")

    def surface(self, lane: int, start: int, width: int, mark: str) -> None:
        row = self.corridor.surface_row(lane)
        self.fill((row, row + 1), (start, start + width), mark)

    def mark(self, row: int, column: int, mark: str) -> None:
        self.rows[row][column] = mark

    def plan(self, name: str, exits: tuple[tuple[int, int], ...], saws: tuple[Saw, ...]) -> RoomPlan:
        return RoomPlan(name, tuple("".join(row) for row in self.rows), exits, saws)
