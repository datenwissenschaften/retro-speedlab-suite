from functools import lru_cache

from retrospeedlab.games.keytooth.codes import EAST, FLOOR, NORTH, SOUTH, WEST
from retrospeedlab.games.keytooth.shapes import INTERIOR_COLUMNS, INTERIOR_ROWS, shape_tile

Tile = tuple[int, int]

LANES: dict[int, tuple[Tile, ...]] = {
    WEST: ((1, 5), (1, 6), (1, 7)),
    EAST: ((14, 5), (14, 6), (14, 7)),
    NORTH: ((7, 1), (8, 1)),
    SOUTH: ((7, 11), (8, 11)),
}
CLEARANCE = {
    WEST: (1, 2, 4, 8),
    EAST: (13, 14, 4, 8),
    NORTH: (6, 9, 1, 2),
    SOUTH: (6, 9, 10, 11),
}
STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))
CENTER = (7, 6)


def walkable(shape: int, tile: Tile) -> bool:
    column, row = tile
    inside = 1 <= column <= INTERIOR_COLUMNS and 1 <= row <= INTERIOR_ROWS
    return inside and shape_tile(shape, column, row) == FLOOR


def flood(shape: int, start: Tile) -> frozenset[Tile]:
    if not walkable(shape, start):
        return frozenset()
    seen, frontier = {start}, [start]
    while frontier:
        column, row = frontier.pop()
        for dx, dy in STEPS:
            tile = (column + dx, row + dy)
            if tile not in seen and walkable(shape, tile):
                seen.add(tile)
                frontier.append(tile)
    return frozenset(seen)


@lru_cache(maxsize=None)
def open_tiles(shape: int) -> frozenset[Tile]:
    return flood(shape, LANES[WEST][1])


def lanes_joined(shape: int) -> bool:
    tiles = open_tiles(shape)
    return all(lane in tiles for lanes in LANES.values() for lane in lanes)


def in_clearance(tile: Tile) -> bool:
    column, row = tile
    return any(left <= column <= right and top <= row <= bottom for left, right, top, bottom in CLEARANCE.values())


@lru_cache(maxsize=None)
def spawn_tiles(shape: int) -> tuple[Tile, ...]:
    return tuple(sorted(tile for tile in open_tiles(shape) if not in_clearance(tile)))


def nearest_center(tiles: tuple[Tile, ...]) -> Tile:
    return min(tiles, key=lambda tile: (abs(tile[0] - CENTER[0]) + abs(tile[1] - CENTER[1]), tile))
