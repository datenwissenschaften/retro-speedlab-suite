from dataclasses import dataclass

from retrospeedlab.games.keytooth.codes import (
    ALTAR,
    EAST,
    LOCKED,
    LOCKJAW,
    LOCKJAW_UP,
    MITE,
    NORTH,
    OPEN,
    PEEPER,
    SHACKLE,
    SOUTH,
    STAIRS,
    TOOTH,
    WEST,
)
from retrospeedlab.games.keytooth.tuning import GRID, ROOM_SLOTS

HORIZONTAL_EDGES = GRID * (GRID - 1)
EDGES = 2 * HORIZONTAL_EDGES
STEPS = {EAST: (1, 0), WEST: (-1, 0), NORTH: (0, -1), SOUTH: (0, 1)}
OPPOSITE = {EAST: WEST, WEST: EAST, NORTH: SOUTH, SOUTH: NORTH}
FOE_MARKS = {"m": MITE, "s": SHACKLE, "p": PEEPER, "j": LOCKJAW, "v": LOCKJAW_UP}
ITEM_MARKS = {"t": TOOTH, "a": ALTAR, "x": STAIRS}
DOOR_MARKS = {"-": OPEN, "=": LOCKED, "|": OPEN, ":": LOCKED}
START_MARK = "S"


@dataclass(slots=True, frozen=True)
class Spot:
    kind: int
    column: int
    row: int


@dataclass(slots=True, frozen=True)
class RoomPlan:
    shape: int
    foes: tuple[Spot, ...]
    items: tuple[Spot, ...]
    trap: bool
    boss: bool

    def item(self, kind: int) -> Spot | None:
        return next((spot for spot in self.items if spot.kind == kind), None)


@dataclass(slots=True, frozen=True)
class FloorPlan:
    name: str
    hint: str
    theme: int
    rooms: tuple[RoomPlan | None, ...]
    doors: tuple[int, ...]
    start: int
    entry: tuple[int, int]
    relics: tuple[int, int]

    def room(self, index: int) -> RoomPlan:
        plan = self.rooms[index]
        if plan is None:
            raise ValueError(f"{self.name} has no room {index}")
        return plan

    def exit_room(self) -> int:
        return next(
            index
            for index, plan in enumerate(self.rooms)
            if plan is not None and (plan.boss or plan.item(STAIRS) is not None)
        )


def spots(text: str, marks: dict[str, int]) -> tuple[Spot, ...]:
    found: list[Spot] = []
    for token in text.split():
        column, row = token[1:].split(".")
        found.append(Spot(marks[token[0]], int(column), int(row)))
    return tuple(found)


def room(shape: int, foes: str, items: str, trap: bool) -> RoomPlan:
    return RoomPlan(shape, spots(foes, FOE_MARKS), spots(items, ITEM_MARKS), trap, False)


def neighbor(index: int, direction: int) -> int | None:
    row, column = divmod(index, GRID)
    dx, dy = STEPS[direction]
    column, row = column + dx, row + dy
    if not (0 <= column < GRID and 0 <= row < GRID):
        return None
    return row * GRID + column


def edge_of(index: int, direction: int) -> int | None:
    other = neighbor(index, direction)
    if other is None:
        return None
    low = min(index, other)
    row, column = divmod(low, GRID)
    if direction in (EAST, WEST):
        return row * (GRID - 1) + column
    return HORIZONTAL_EDGES + low


def required_edge(index: int, direction: int) -> int:
    edge = edge_of(index, direction)
    if edge is None:
        raise ValueError(f"Room {index} has no neighbour towards {direction}")
    return edge


def door_kind(plan: FloorPlan, index: int, direction: int) -> int:
    edge = edge_of(index, direction)
    return 0 if edge is None else plan.doors[edge]


Layout = tuple[tuple[RoomPlan | None, ...], tuple[int, ...], int]


def parse_map(lines: tuple[str, ...], plans: dict[str, RoomPlan]) -> Layout:
    rooms: list[RoomPlan | None] = [None] * ROOM_SLOTS
    doors = [0] * EDGES
    start = -1
    for line_index, line in enumerate(lines):
        row = line_index // 2
        for position, mark in enumerate(line):
            if mark == " ":
                continue
            column = position // 2
            index = row * GRID + column
            if line_index % 2:
                doors[required_edge(index, SOUTH)] = DOOR_MARKS[mark]
            elif position % 2:
                doors[required_edge(index, EAST)] = DOOR_MARKS[mark]
            else:
                rooms[index] = plans[mark]
                start = index if mark == START_MARK else start
    if start < 0:
        raise ValueError("A floor map needs a start room S")
    return tuple(rooms), tuple(doors), start
