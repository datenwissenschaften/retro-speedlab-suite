from collections.abc import Iterator
from dataclasses import dataclass

from retrospeedlab.games.deepset.codes import CRUMBLE, EMPTY, HAZARDS, LANTERN, LEDGE, MORTAR, SPIKES, STONE
from retrospeedlab.games.deepset.grid import SPAWN, Depth
from retrospeedlab.games.deepset.layout import RAM_SIZE
from retrospeedlab.games.deepset.terrain import pave, tile_at
from retrospeedlab.games.deepset.tuning import COLUMNS, GRAVITY, HERO_HEIGHT, HERO_WIDTH, JUMP_SPEED, SUBPIXELS, TILE

JUMP_ROWS = JUMP_SPEED * JUMP_SPEED // (2 * GRAVITY) // SUBPIXELS // TILE
ACROSS = frozenset({EMPTY, LANTERN, LEDGE})
DOWNWARD = frozenset({EMPTY, LANTERN, CRUMBLE})
INSIDE = ACROSS | DOWNWARD
FLOORS = frozenset({STONE, CRUMBLE, LEDGE, MORTAR})
SIDES = (-1, 1)

Spot = tuple[int, int]


@dataclass(slots=True, frozen=True)
class Shaft:
    rows: int
    codes: tuple[int, ...]

    def code(self, column: int, row: int) -> int:
        if column < 0 or column >= COLUMNS:
            return STONE
        if row < 0 or row >= self.rows:
            return EMPTY
        return self.codes[row * COLUMNS + column]


def paved_shaft(depth: Depth) -> Shaft:
    ram = bytearray(RAM_SIZE)
    codes = list(depth.tiles)
    for cell in depth.hazards:
        row, column = divmod(cell, COLUMNS)
        if row and depth.tiles[cell - COLUMNS] in INSIDE:
            pave(ram, depth, column, row)
            codes[cell] = tile_at(ram, depth, column, row)
    return Shaft(depth.rows, tuple(codes))


def body_fits(shaft: Shaft, column: int, foot: int, passable: frozenset[int]) -> bool:
    upper, lower, below = (shaft.code(column, row) for row in (foot - 1, foot, foot + 1))
    return upper in passable and lower in passable and below != SPIKES


def standing(shaft: Shaft, column: int, foot: int) -> bool:
    return shaft.code(column, foot + 1) in FLOORS


def jumps(shaft: Shaft, column: int, foot: int) -> Iterator[Spot]:
    for lift in range(1, JUMP_ROWS + 1):
        if shaft.code(column, foot - lift - 1) not in ACROSS:
            return
        yield column, foot - lift


def moves(shaft: Shaft, column: int, foot: int) -> Iterator[Spot]:
    grounded = standing(shaft, column, foot)
    if shaft.code(column, foot + 1) in DOWNWARD:
        yield column, foot + 1
    for side in SIDES:
        beside = column + side
        if not body_fits(shaft, beside, foot, ACROSS):
            continue
        if grounded:
            yield beside, foot
        elif shaft.code(beside, foot + 1) in DOWNWARD:
            yield beside, foot + 1
    if grounded:
        yield from jumps(shaft, column, foot)


def safe(shaft: Shaft, spot: Spot) -> bool:
    column, foot = spot
    return 0 <= column < COLUMNS and foot >= 1 and body_fits(shaft, column, foot, INSIDE)


def traced(parents: dict[Spot, Spot], spot: Spot) -> set[Spot]:
    path = {spot}
    while parents[spot] != spot:
        spot = parents[spot]
        path.add(spot)
    return path


def escape_path(shaft: Shaft, start: Spot, escaping: set[Spot]) -> set[Spot] | None:
    parents = {start: start}
    stack = [start]
    while stack:
        spot = stack.pop()
        if spot[1] > shaft.rows or spot in escaping:
            return traced(parents, spot)
        for near in reversed(list(moves(shaft, *spot))):
            if near not in parents and safe(shaft, near):
                parents[near] = spot
                stack.append(near)
    return None


def spawn_spot() -> Spot:
    return SPAWN[0] // TILE, (SPAWN[1] + HERO_HEIGHT - 1) // TILE


def lantern_spot(x: int, y: int) -> Spot:
    return (x - HERO_WIDTH // 2) // TILE, (y - HERO_HEIGHT // 2 + HERO_HEIGHT - 1) // TILE


def lanterns_over_safe_ground(depth: Depth) -> bool:
    for x, y in depth.lanterns:
        column, row = x // TILE, y // TILE + 1
        while depth.code(column, row) == EMPTY:
            row += 1
        if depth.code(column, row) in HAZARDS:
            return False
    return True


def solvable(depth: Depth) -> bool:
    shaft = paved_shaft(depth)
    escaping: set[Spot] = set()
    for start in (spawn_spot(), *(lantern_spot(x, y) for x, y in depth.lanterns)):
        path = escape_path(shaft, start, escaping)
        if path is None:
            return False
        escaping |= path
    return lanterns_over_safe_ground(depth)
