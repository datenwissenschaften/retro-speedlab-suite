from collections import deque
from collections.abc import Callable
from functools import lru_cache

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
from retrospeedlab.games.keytooth.graph import locks_needed
from retrospeedlab.games.keytooth.plans import EDGES, FloorPlan, RoomPlan, Spot, neighbor, required_edge
from retrospeedlab.games.keytooth.reach import Tile, nearest_center, spawn_tiles
from retrospeedlab.games.keytooth.shapes import ENDLESS_SHAPES
from retrospeedlab.games.keytooth.tuning import GRID, ROOM_SLOTS
from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word

DIRECTIONS = (EAST, WEST, NORTH, SOUTH)
SMALL_SIDE, LARGE_SIDE = 3, GRID
LARGE_FROM = 4
FIRST_ROOMS = 5
ROOMS_EVERY = 2
MAX_ROOMS = 11
LOCK_CAP = 4
LOCKS_EVERY = 3
LADDER = (MITE, SHACKLE, LOCKJAW, PEEPER, LOCKJAW_UP)
FOE_CAP = 5
TRAP_ODDS = 6
TRAP_CAP = 3
TOOTH_ODDS = 3
ALTAR_EVERY = 3
THEMES = 5
RELIC_COUNT = 4
CAPPED_FROM = 2 * (MAX_ROOMS - FIRST_ROOMS)
LEVEL_CACHE = 64
LOCK_BUDGET = 1
STATE = 0
NAMES = ("LOST CELLAR", "RUSTED WING", "MELTED HALL", "COLD FOUNDRY", "SEALED VAULT")
HINT = "FIND THE STAIRS. MIND YOUR TEETH."

Roll = Callable[[int], int]


def roller(seed: int, number: int) -> Roll:
    state = bytearray(2)
    set_word(state, STATE, level_seed(seed, number))
    return lambda limit: next_random(state, STATE) % limit


def grow(roll: Roll, side: int, count: int) -> tuple[int, list[int], dict[int, int]]:
    cells = [row * GRID + column for row in range(side) for column in range(side)]
    start = cells[roll(len(cells))]
    chosen: list[int] = [start]
    doors: dict[int, int] = {}
    while len(chosen) < count:
        frontier = sorted(
            (index, direction)
            for index in chosen
            for direction in DIRECTIONS
            if neighbor(index, direction) in cells and neighbor(index, direction) not in chosen
        )
        index, direction = frontier[roll(len(frontier))]
        target = neighbor(index, direction)
        if target is None:
            raise ValueError("The frontier only holds rooms inside the grid")
        chosen.append(target)
        doors[required_edge(index, direction)] = OPEN
    return start, chosen, doors


def add_loops(roll: Roll, chosen: list[int], doors: dict[int, int], loops: int) -> None:
    candidates = sorted(
        {
            required_edge(index, direction)
            for index in chosen
            for direction in (EAST, SOUTH)
            if neighbor(index, direction) in chosen and required_edge(index, direction) not in doors
        }
    )
    for _ in range(min(loops, len(candidates))):
        doors[candidates.pop(roll(len(candidates)))] = OPEN


def farthest(start: int, chosen: list[int], doors: dict[int, int]) -> int:
    distances, queue = {start: 0}, deque([start])
    while queue:
        index = queue.popleft()
        for direction in DIRECTIONS:
            target = neighbor(index, direction)
            if target in chosen and target not in distances and required_edge(index, direction) in doors:
                distances[target] = distances[index] + 1
                queue.append(target)
    return max(chosen, key=lambda index: (distances[index], index))


def door_table(doors: dict[int, int]) -> tuple[int, ...]:
    return tuple(doors[edge] if edge in doors else 0 for edge in range(EDGES))


def take(roll: Roll, free: list[Tile]) -> Tile:
    return free.pop(roll(len(free)))


def altar_spot(free: list[Tile]) -> Tile | None:
    for column, row in free:
        if (column - 1, row) in free and (column + 1, row) in free:
            free.remove((column - 1, row))
            free.remove((column + 1, row))
            free.remove((column, row))
            return column, row
    return None


def room_items(roll: Roll, free: list[Tile], role: str) -> tuple[Spot, ...]:
    if role == "stairs":
        tile = nearest_center(tuple(free))
        free.remove(tile)
        return (Spot(STAIRS, *tile),)
    if role == "altar":
        tile = altar_spot(free)
        return () if tile is None else (Spot(ALTAR, *tile),)
    if role == "start" or roll(TOOTH_ODDS):
        return ()
    return (Spot(TOOTH, *take(roll, free)),)


def room_foes(roll: Roll, free: list[Tile], number: int) -> tuple[Spot, ...]:
    kinds = LADDER[: min(len(LADDER), 2 + number // 2)]
    count = 1 + roll(min(FOE_CAP, 2 + number // 2))
    return tuple(Spot(kinds[roll(len(kinds))], *take(roll, free)) for _ in range(min(count, len(free))))


def build_room(roll: Roll, number: int, role: str) -> RoomPlan:
    shape = ENDLESS_SHAPES[roll(len(ENDLESS_SHAPES))]
    free = list(spawn_tiles(shape))
    items = room_items(roll, free, role)
    if role == "start":
        return RoomPlan(shape, (), items, False, False)
    trap = roll(TRAP_ODDS) < min(TRAP_CAP, 1 + number // LOCKS_EVERY)
    return RoomPlan(shape, room_foes(roll, free, number), items, trap, False)


def dead_end(chosen: list[int], doors: dict[int, int], taken: set[int]) -> int | None:
    for index in sorted(chosen):
        links = [d for d in DIRECTIONS if neighbor(index, d) in chosen and required_edge(index, d) in doors]
        if len(links) == 1 and index not in taken:
            return index
    return None


def lock_doors(roll: Roll, doors: dict[int, int], start: int, rooms: tuple[RoomPlan | None, ...], number: int) -> None:
    edges = sorted(doors)
    for _ in range(min(len(edges), LOCK_CAP, 1 + number // LOCKS_EVERY)):
        doors[edges.pop(roll(len(edges)))] = LOCKED
    for edge in sorted(edge for edge, kind in doors.items() if kind == LOCKED):
        plan = FloorPlan("", "", 0, rooms, door_table(doors), start, (0, 0), (0, 0))
        needed = locks_needed(plan, 0)
        if needed is not None and needed <= LOCK_BUDGET:
            return
        doors[edge] = OPEN


def roles(start: int, stairs: int, altar: int | None) -> dict[int, str]:
    found = {start: "start", stairs: "stairs"}
    if altar is not None:
        found[altar] = "altar"
    return found


@lru_cache(maxsize=LEVEL_CACHE)
def endless_floor(seed: int, number: int) -> FloorPlan:
    roll = roller(seed, number)
    side = LARGE_SIDE if number >= LARGE_FROM else SMALL_SIDE
    count = min(side * side, MAX_ROOMS, FIRST_ROOMS + number // ROOMS_EVERY)
    start, chosen, doors = grow(roll, side, count)
    add_loops(roll, chosen, doors, 1 + roll(2))
    stairs = farthest(start, chosen, doors)
    altar = dead_end(chosen, doors, {start, stairs}) if number % ALTAR_EVERY == ALTAR_EVERY - 1 else None
    jobs = roles(start, stairs, altar)
    built = {index: build_room(roll, number, jobs[index] if index in jobs else "plain") for index in sorted(chosen)}
    rooms = tuple(built[index] if index in built else None for index in range(ROOM_SLOTS))
    lock_doors(roll, doors, start, rooms, number)
    first = roll(RELIC_COUNT)
    relics = (first, (first + 1 + roll(RELIC_COUNT - 1)) % RELIC_COUNT)
    entry = nearest_center(spawn_tiles(built[start].shape))
    theme = number % THEMES
    return FloorPlan(NAMES[theme], HINT, theme, rooms, door_table(doors), start, entry, relics)
