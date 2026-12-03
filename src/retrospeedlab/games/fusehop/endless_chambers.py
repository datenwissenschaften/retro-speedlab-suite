from functools import lru_cache

from retrospeedlab.games.fusehop.chambers import Chamber
from retrospeedlab.games.fusehop.tuning import COLUMNS, ROWS
from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word

WALL, OPEN, CRATE_MARK, PIT_MARK, SPIKE_MARK, PIN_MARK = "#", ".", "%", "o", "^", "P"
START_MARK, LIFT_MARK, CRAWLER_MARK, DARTER_MARK = "S", "L", "c", "d"
CELL_COLUMNS = range(1, COLUMNS, 2)
CELL_ROWS = range(1, ROWS, 2)
CORNERS = ((1, 1), (1, COLUMNS - 2), (ROWS - 2, 1), (ROWS - 2, COLUMNS - 2))
STATE = 0
WORD_BYTES = 2
LEVEL_CACHE = 64
CAPPED_FROM = 16
LEVELS_PER_STEP = 4
FIRST_LOOPS, MOST_LOOPS = 6, 10
FIRST_WALL_CRATES, MOST_WALL_CRATES = 6, 12
FIRST_PATH_CRATES, MOST_PATH_CRATES = 1, 4
FIRST_PITS, MOST_PITS = 0, 4
FIRST_SPIKES, MOST_SPIKES = 1, 6
FIRST_FOES, MOST_FOES = 1, 5
DARTERS_FROM = 8
SAFE_START = 6
FIRST_PINS, MOST_PINS = 2, 4
HAZARD_MARKS = (PIT_MARK, SPIKE_MARK)

Grid = list[list[str]]
Spot = tuple[int, int]


def pick[T](state: bytearray, choices: list[T]) -> T:
    return choices[next_random(state, STATE) % len(choices)]


def cell_neighbors(spot: Spot) -> list[Spot]:
    row, column = spot
    around = ((row - 2, column), (row + 2, column), (row, column - 2), (row, column + 2))
    return [(r, c) for r, c in around if r in CELL_ROWS and c in CELL_COLUMNS]


def carve(state: bytearray) -> Grid:
    grid = [[WALL] * COLUMNS for _ in range(ROWS)]
    first = pick(state, list(CORNERS))
    grid[first[0]][first[1]] = OPEN
    stack = [first]
    while stack:
        here = stack[-1]
        fresh = [spot for spot in cell_neighbors(here) if grid[spot[0]][spot[1]] == WALL]
        if not fresh:
            stack.pop()
            continue
        there = pick(state, fresh)
        grid[there[0]][there[1]] = OPEN
        grid[(here[0] + there[0]) // 2][(here[1] + there[1]) // 2] = OPEN
        stack.append(there)
    return grid


def inner_walls(grid: Grid) -> list[Spot]:
    return [
        (row, column)
        for row in range(1, ROWS - 1)
        for column in range(1, COLUMNS - 1)
        if (row + column) % 2 and grid[row][column] == WALL
    ]


def open_walls(grid: Grid, state: bytearray, count: int, mark: str) -> None:
    for _ in range(count):
        walls = inner_walls(grid)
        if walls:
            row, column = pick(state, walls)
            grid[row][column] = mark


def around(spot: Spot) -> list[Spot]:
    row, column = spot
    return [(row - 1, column), (row + 1, column), (row, column - 1), (row, column + 1)]


def walk_tree(grid: Grid, start: Spot) -> dict[Spot, Spot | None]:
    parents: dict[Spot, Spot | None] = {start: None}
    frontier = [start]
    for spot in frontier:
        for there in around(spot):
            if grid[there[0]][there[1]] == OPEN and there not in parents:
                parents[there] = spot
                frontier.append(there)
    return parents


def path_to(parents: dict[Spot, Spot | None], goal: Spot) -> list[Spot]:
    path: list[Spot] = []
    spot: Spot | None = goal
    while spot is not None:
        path.append(spot)
        spot = parents[spot]
    return path[::-1]


def ring(spot: Spot) -> list[Spot]:
    return [(spot[0] + dy, spot[1] + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]


def scatter(grid: Grid, state: bytearray, spots: list[Spot], count: int, mark: str) -> None:
    for _ in range(count):
        free = [spot for spot in spots if grid[spot[0]][spot[1]] == OPEN]
        if not free:
            return
        row, column = pick(state, free)
        grid[row][column] = mark


def isolated(grid: Grid, spot: Spot) -> bool:
    return all(grid[row][column] != PIT_MARK for row, column in around(spot))


def place_pins(grid: Grid, state: bytearray, path: list[Spot], parents: dict[Spot, Spot | None], number: int) -> None:
    keep = set(path) | set(around(path[0]))
    spots = [
        spot
        for spot in parents
        if spot not in keep and all(grid[row][column] not in HAZARD_MARKS for row, column in ring(spot))
    ]
    scatter(grid, state, spots, ramp(FIRST_PINS, MOST_PINS, number), PIN_MARK)


def ramp(first: int, cap: int, number: int) -> int:
    return min(cap, first + number // LEVELS_PER_STEP)


def place_hazards(grid: Grid, state: bytearray, path: list[Spot], number: int) -> None:
    keep = set(path) | set(around(path[0]))
    off_path = [
        (row, column)
        for row in range(1, ROWS - 1)
        for column in range(1, COLUMNS - 1)
        if grid[row][column] == OPEN and (row, column) not in keep
    ]
    for _ in range(ramp(FIRST_PITS, MOST_PITS, number)):
        scatter(grid, state, [spot for spot in off_path if isolated(grid, spot)], 1, PIT_MARK)
    scatter(grid, state, off_path, ramp(FIRST_SPIKES, MOST_SPIKES, number), SPIKE_MARK)


def place_foes(grid: Grid, state: bytearray, parents: dict[Spot, Spot | None], number: int) -> None:
    far = [spot for spot in parents if len(path_to(parents, spot)) > SAFE_START]
    for index in range(ramp(FIRST_FOES, MOST_FOES, number)):
        darter = number >= DARTERS_FROM and index % 2
        scatter(grid, state, far, 1, DARTER_MARK if darter else CRAWLER_MARK)


@lru_cache(maxsize=LEVEL_CACHE)
def endless_chamber(seed: int, number: int) -> Chamber:
    state = bytearray(WORD_BYTES)
    set_word(state, STATE, level_seed(seed, number))
    grid = carve(state)
    open_walls(grid, state, ramp(FIRST_LOOPS, MOST_LOOPS, number), OPEN)
    open_walls(grid, state, ramp(FIRST_WALL_CRATES, MOST_WALL_CRATES, number), CRATE_MARK)
    start = pick(state, list(CORNERS))
    parents = walk_tree(grid, start)
    cells = [spot for spot in parents if spot[0] in CELL_ROWS and spot[1] in CELL_COLUMNS]
    lift = max(cells, key=lambda spot: (len(path_to(parents, spot)), spot))
    path = path_to(parents, lift)
    place_hazards(grid, state, path, number)
    place_foes(grid, state, parents, number)
    place_pins(grid, state, path, parents, number)
    scatter(grid, state, path[2:-1], ramp(FIRST_PATH_CRATES, MOST_PATH_CRATES, number), CRATE_MARK)
    grid[start[0]][start[1]], grid[lift[0]][lift[1]] = START_MARK, LIFT_MARK
    return Chamber(tuple("".join(row) for row in grid), ())
