from collections import deque

from retrospeedlab.games.keytooth.codes import ALTAR, EAST, LOCKED, NORTH, OPEN, SOUTH, TOOTH, WEST
from retrospeedlab.games.keytooth.graph import locks_needed
from retrospeedlab.games.keytooth.plans import EDGES, FloorPlan, edge_of, neighbor
from retrospeedlab.games.keytooth.shapes import SHAPES

Tile = tuple[int, int]
DIRECTIONS = (EAST, WEST, NORTH, SOUTH)
DOOR_STEPS: dict[int, tuple[Tile, ...]] = {
    WEST: ((1, 5), (1, 6), (1, 7)),
    EAST: ((14, 5), (14, 6), (14, 7)),
    NORTH: ((7, 1), (8, 1)),
    SOUTH: ((7, 11), (8, 11)),
}
WALKABLE = "."
RISKY = ".^"


def walkable(shape: int, tile: Tile, marks: str) -> bool:
    column, row = tile
    if not (1 <= column <= 14 and 1 <= row <= 11):
        return False
    return SHAPES[shape][row - 1][column - 1] in marks


def reachable(shape: int, start: Tile, marks: str) -> set[Tile]:
    seen, queue = {start}, deque([start])
    while queue:
        column, row = queue.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            tile = (column + dx, row + dy)
            if tile not in seen and walkable(shape, tile, marks):
                seen.add(tile)
                queue.append(tile)
    return seen


def doors_of(plan: FloorPlan, index: int) -> list[int]:
    found: list[int] = []
    for direction in DIRECTIONS:
        edge = edge_of(index, direction)
        if edge is not None and plan.doors[edge]:
            found.append(direction)
    return found


def connected(plan: FloorPlan) -> bool:
    rooms = {index for index, room in enumerate(plan.rooms) if room is not None}
    seen, queue = {plan.start}, deque([plan.start])
    while queue:
        index = queue.popleft()
        for direction in doors_of(plan, index):
            other = neighbor(index, direction)
            if other is not None and other not in seen:
                seen.add(other)
                queue.append(other)
    return seen == rooms


def map_problems(plan: FloorPlan) -> list[str]:
    problems: list[str] = []
    for edge in range(EDGES):
        if plan.doors[edge] not in (0, OPEN, LOCKED):
            problems.append(f"edge {edge} has kind {plan.doors[edge]}")
    for index, room in enumerate(plan.rooms):
        if room is None:
            continue
        for direction in doors_of(plan, index):
            other = neighbor(index, direction)
            if other is None or plan.rooms[other] is None:
                problems.append(f"room {index} has a door to nowhere towards {direction}")
        lanes = [DOOR_STEPS[direction][1] for direction in doors_of(plan, index)]
        if not lanes:
            problems.append(f"room {index} has no door")
            continue
        area = reachable(room.shape, lanes[0], WALKABLE)
        risky = reachable(room.shape, lanes[0], RISKY)
        problems += [f"room {index} cuts off a door" for lane in lanes if lane not in area]
        for spot in room.foes:
            if (spot.column, spot.row) not in risky:
                problems.append(f"room {index} hides a foe at {spot}")
        for spot in room.items:
            tile = (spot.column, spot.row)
            fair = tile in area or (spot.kind == TOOTH and tile in risky)
            if not fair:
                problems.append(f"room {index} hides an item at {spot}")
            if spot.kind == ALTAR and not {(spot.column - 1, spot.row), (spot.column + 1, spot.row)} <= area:
                problems.append(f"room {index} blocks an altar pedestal")
    if not connected(plan):
        problems.append("some rooms cannot be reached")
    if plan.exit_room() == plan.start:
        problems.append("the stairs are in the start room")
    if plan.room(plan.start).foes:
        problems.append("foes wait in the start room")
    return problems


def locks_on_cheapest_route(plan: FloorPlan) -> int:
    needed = locks_needed(plan, 0)
    if needed is None:
        raise AssertionError(f"{plan.name} has no way to its exit")
    return needed
