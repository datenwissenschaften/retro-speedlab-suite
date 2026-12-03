from collections import deque
from functools import cache

from retrospeedlab.games.scarabogey.codes import GROUND_SOLID, HAZARDS, SOLID, WATER
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.tuning import COLUMNS

STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))
HAZARD_COST = 2
HOP_TILES = 2
UNREACHED = -1


def neighbours(hole: Hole, column: int, row: int) -> list[tuple[int, int]]:
    return [(column + dx, row + dy) for dx, dy in STEPS if hole.kind(column + dx, row + dy) not in SOLID]


@cache
def flow_field(hole: Hole) -> tuple[int, ...]:
    distances = [UNREACHED] * (COLUMNS * hole.rows)
    distances[hole.cup[1] * COLUMNS + hole.cup[0]] = 0
    buckets: list[list[tuple[int, int]]] = [[hole.cup]]
    level = 0
    while level < len(buckets):
        for column, row in buckets[level]:
            if distances[row * COLUMNS + column] != level:
                continue
            for near in neighbours(hole, column, row):
                cost = level + (HAZARD_COST if hole.kind(*near) in HAZARDS else 1)
                index = near[1] * COLUMNS + near[0]
                if distances[index] != UNREACHED and distances[index] <= cost:
                    continue
                distances[index] = cost
                while len(buckets) <= cost:
                    buckets.append([])
                buckets[cost].append(near)
        level += 1
    return tuple(distances)


def flow_distance(hole: Hole, column: int, row: int) -> int:
    if not (0 <= column < COLUMNS and 0 <= row < hole.rows):
        return UNREACHED
    return flow_field(hole)[row * COLUMNS + column]


def rollable(hole: Hole, column: int, row: int) -> bool:
    return hole.kind(column, row) not in GROUND_SOLID and hole.kind(column, row) != WATER


def hops(hole: Hole, column: int, row: int) -> list[tuple[int, int]]:
    landings: list[tuple[int, int]] = []
    for dx, dy in STEPS:
        for span in range(1, HOP_TILES + 1):
            if hole.kind(column + dx * span, row + dy * span) not in HAZARDS:
                break
            landing = (column + dx * (span + 1), row + dy * (span + 1))
            if rollable(hole, *landing):
                landings.append(landing)
                break
    return landings


def sinkable(hole: Hole) -> bool:
    seen = {hole.tee}
    queue = deque([hole.tee])
    while queue:
        column, row = queue.popleft()
        if (column, row) == hole.cup:
            return True
        walks = [(column + dx, row + dy) for dx, dy in STEPS if rollable(hole, column + dx, row + dy)]
        for near in (*walks, *hops(hole, column, row)):
            if near not in seen:
                seen.add(near)
                queue.append(near)
    return False
