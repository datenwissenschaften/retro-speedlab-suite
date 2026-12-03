from functools import cache

from retrospeedlab.games.scarabogey.codes import SLOPES, WATER
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.layout import BALL_Y
from retrospeedlab.games.scarabogey.tuning import COLUMNS, SUBPIXEL_SHIFT, TILE, VIEW_HEIGHT
from retrospeedlab.games.shared.ram import Memory, triple

Tiles = tuple[tuple[int, int, int], ...]


def camera_top(ram: Memory, hole: Hole) -> int:
    span = hole.rows * TILE - VIEW_HEIGHT
    if span <= 0:
        return 0
    return max(0, min(span, (triple(ram, BALL_Y) >> SUBPIXEL_SHIFT) - VIEW_HEIGHT // 2))


@cache
def animated_tiles(hole: Hole) -> Tiles:
    return tuple(
        (column, row, hole.kind(column, row))
        for row in range(hole.rows)
        for column in range(COLUMNS)
        if hole.kind(column, row) in SLOPES or hole.kind(column, row) == WATER
    )
