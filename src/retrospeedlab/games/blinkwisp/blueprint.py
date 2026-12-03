from dataclasses import dataclass

from retrospeedlab.games.blinkwisp.codes import (
    BACKSLASH,
    BRAZIER,
    CRYSTAL,
    EAST,
    FLOOR,
    GATE,
    GRATE,
    NORTH,
    PIT,
    SLASH,
    SOUTH,
    TIMBER,
    WALL,
    WEST,
)
from retrospeedlab.games.blinkwisp.plans import RoomPlan
from retrospeedlab.games.blinkwisp.tuning import COLUMNS, ROWS

CODES = {
    ".": FLOOR,
    "S": FLOOR,
    "m": FLOOR,
    "#": WALL,
    "o": PIT,
    "=": GRATE,
    "B": BRAZIER,
    "D": GATE,
    "/": SLASH,
    "\\": BACKSLASH,
    "T": TIMBER,
    "C": CRYSTAL,
}


@dataclass(slots=True, frozen=True)
class Room:
    tiles: tuple[int, ...]
    braziers: tuple[int, ...]
    timbers: tuple[int, ...]
    moths: tuple[int, ...]
    start: int | None
    exits: dict[tuple[int, int], int]

    def brazier_index(self, cell: int) -> int:
        return self.braziers.index(cell)

    def timber_index(self, cell: int) -> int:
        return self.timbers.index(cell)


@dataclass(slots=True, frozen=True)
class Chamber:
    room: Room
    looks: tuple[str, ...]


def cells_of(plan: RoomPlan, marks: str) -> tuple[int, ...]:
    return tuple(
        row * COLUMNS + column
        for row, line in enumerate(plan.rows)
        for column, mark in enumerate(line)
        if mark in marks
    )


def edge_tiles(plan: RoomPlan, edge: int) -> str:
    if edge == WEST:
        return "".join(line[0] for line in plan.rows)
    if edge == EAST:
        return "".join(line[-1] for line in plan.rows)
    return plan.rows[0] if edge == NORTH else plan.rows[-1]


def opening(marks: str, tile: int) -> range:
    if marks[tile] == "#":
        raise ValueError(f"An exit names the wall tile {tile} of {marks}")
    first, last = tile, tile
    while first > 0 and marks[first - 1] != "#":
        first -= 1
    while last < len(marks) - 1 and marks[last + 1] != "#":
        last += 1
    return range(first, last + 1)


def exit_map(plan: RoomPlan) -> dict[tuple[int, int], int]:
    mapped = {
        (edge, spot): target for edge, tile, target in plan.exits for spot in opening(edge_tiles(plan, edge), tile)
    }
    for edge in (EAST, WEST, NORTH, SOUTH):
        unmapped = [
            tile for tile, mark in enumerate(edge_tiles(plan, edge)) if mark != "#" and (edge, tile) not in mapped
        ]
        if unmapped:
            raise ValueError(f"Edge {edge} opens at {unmapped} without an exit in {plan.rows}")
    return mapped


def compile_room(plan: RoomPlan) -> Room:
    if len(plan.rows) != ROWS or any(len(line) != COLUMNS for line in plan.rows):
        raise ValueError(f"A room is {COLUMNS}x{ROWS} tiles: {plan.rows}")
    starts = cells_of(plan, "S")
    return Room(
        tiles=tuple(CODES[mark] for line in plan.rows for mark in line),
        braziers=cells_of(plan, "B"),
        timbers=cells_of(plan, "T"),
        moths=cells_of(plan, "m"),
        start=starts[0] if starts else None,
        exits=exit_map(plan),
    )
