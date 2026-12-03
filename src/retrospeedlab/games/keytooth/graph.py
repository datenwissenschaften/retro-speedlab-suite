from collections import deque
from functools import lru_cache

from retrospeedlab.games.keytooth.codes import EAST, LOCKED, NORTH, SOUTH, WEST
from retrospeedlab.games.keytooth.plans import FloorPlan, door_kind, edge_of, neighbor

DIRECTIONS = (EAST, WEST, NORTH, SOUTH)
PLAN_CACHE = 64


def passages(plan: FloorPlan, index: int) -> list[tuple[int, int, int]]:
    found: list[tuple[int, int, int]] = []
    for direction in DIRECTIONS:
        kind = door_kind(plan, index, direction)
        other = neighbor(index, direction)
        if kind and other is not None and plan.rooms[other] is not None:
            found.append((direction, other, kind))
    return found


@lru_cache(maxsize=PLAN_CACHE)
def exit_distances(plan: FloorPlan) -> dict[int, int]:
    goal = plan.exit_room()
    distances = {goal: 0}
    queue = deque([goal])
    while queue:
        index = queue.popleft()
        for _, other, _ in passages(plan, index):
            if other not in distances:
                distances[other] = distances[index] + 1
                queue.append(other)
    return distances


def locks_needed(plan: FloorPlan, opened: int) -> int | None:
    costs = {plan.start: 0}
    queue = deque([plan.start])
    while queue:
        index = queue.popleft()
        for direction, other, kind in passages(plan, index):
            edge = edge_of(index, direction)
            locked = kind == LOCKED and edge is not None and not opened >> edge & 1
            cost = costs[index] + locked
            if other not in costs or cost < costs[other]:
                costs[other] = cost
                (queue.append if locked else queue.appendleft)(other)
    goal = plan.exit_room()
    return costs[goal] if goal in costs else None


def toward_exit(plan: FloorPlan, index: int) -> int | None:
    distances = exit_distances(plan)
    if index not in distances or not distances[index]:
        return None
    closer = [
        (kind, direction)
        for direction, other, kind in passages(plan, index)
        if other in distances and distances[other] < distances[index]
    ]
    return min(closer)[1]
