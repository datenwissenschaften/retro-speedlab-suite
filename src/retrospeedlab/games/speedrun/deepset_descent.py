from collections import deque

from retrospeedlab.games.deepset.codes import CRUMBLE, EMPTY, LANTERN
from retrospeedlab.games.deepset.depths import DEPTHS
from retrospeedlab.games.deepset.grid import Depth
from retrospeedlab.games.deepset.tuning import COLUMNS, TILE

OPEN = frozenset({EMPTY, LANTERN, CRUMBLE})
UNREACHED = -1
STEPS = ((0, 1), (0, -1), (1, 0), (-1, 0))


def passable(depth: Depth, column: int, row: int) -> bool:
    return 0 <= column < COLUMNS and 0 <= row < depth.rows and depth.code(column, row) in OPEN


def remaining_tiles(depth: Depth) -> tuple[int, ...]:
    distance = [UNREACHED] * (depth.rows * COLUMNS)
    exits = [(column, depth.rows - 1) for column in range(COLUMNS) if passable(depth, column, depth.rows - 1)]
    queue = deque(exits)
    for column, row in exits:
        distance[row * COLUMNS + column] = 0
    while queue:
        column, row = queue.popleft()
        for dx, dy in STEPS:
            near = (column + dx, row + dy)
            if passable(depth, *near) and distance[near[1] * COLUMNS + near[0]] == UNREACHED:
                distance[near[1] * COLUMNS + near[0]] = distance[row * COLUMNS + column] + 1
                queue.append(near)
    return tuple(distance)


REMAINING = tuple(remaining_tiles(depth) for depth in DEPTHS)
FARTHEST = tuple(max(distances) for distances in REMAINING)


def descent(depth: int, x: int, y: int) -> int:
    level = DEPTHS[depth]
    column, row = max(0, min(COLUMNS - 1, x // TILE)), y // TILE
    if row >= level.rows:
        return (FARTHEST[depth] + 1) * TILE
    left = REMAINING[depth][max(0, row) * COLUMNS + column]
    return (FARTHEST[depth] - left) * TILE if left != UNREACHED else 0
