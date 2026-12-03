from functools import lru_cache

from retrospeedlab.games.blinkwisp.blueprint import Chamber, compile_room
from retrospeedlab.games.blinkwisp.codes import EAST, NEXT_AREA
from retrospeedlab.games.blinkwisp.dice import Dice
from retrospeedlab.games.blinkwisp.looks import room_looks
from retrospeedlab.games.blinkwisp.plans import RoomPlan
from retrospeedlab.games.blinkwisp.tuning import COLUMNS, ROWS
from retrospeedlab.games.shared.endless import level_seed

DIFFICULTY_CAP = 12
CHUNK_COUNT = 3
CHUNK_WIDTH = 4
FIRST_CHUNK = 3
EXIT_COLUMN = COLUMNS - 1
START_COLUMN = 1
TOP, BOTTOM = 2, 10
MIDDLE = 6
POCKET_ROWS = {True: (1, 2), False: (11, 10)}
BARRIER_EVERY = 4
POCKET_LEVEL = 1
TIMBER_LEVEL = 2
ISLAND_LEVEL = 3
WIDE_PIT_LEVEL = 6
FIRE_ROWS = range(TOP + 1, BOTTOM)
ISLAND_ROWS = (3, 4, 8, 9)
MOTH_ROWS = range(TOP + 1, BOTTOM)
WALL_BRAZIER_EVERY = 3
WALL_BRAZIER_CAP = 4
MOTH_CAP = 6
CACHED_LEVELS = 8

OPEN, POCKET, PIT, WIDE_PIT, GRATE, TIMBER_WALL = range(6)
BARRIERS = frozenset({PIT, WIDE_PIT, GRATE, TIMBER_WALL})

Grid = list[list[str]]


def blank() -> Grid:
    grid = [["#"] * COLUMNS for _ in range(ROWS)]
    for row in range(TOP, BOTTOM + 1):
        grid[row][START_COLUMN:EXIT_COLUMN] = ["."] * (EXIT_COLUMN - START_COLUMN)
    grid[MIDDLE][START_COLUMN] = "S"
    grid[MIDDLE][EXIT_COLUMN] = "D"
    return grid


def fill(grid: Grid, columns: range, mark: str) -> None:
    for row in range(TOP, BOTTOM + 1):
        for column in columns:
            grid[row][column] = mark


def barrier_kind(dice: Dice, difficulty: int, timber_free: bool) -> int:
    pool = [PIT, GRATE]
    if difficulty >= WIDE_PIT_LEVEL:
        pool.append(WIDE_PIT)
    if timber_free:
        pool.append(TIMBER_WALL)
    return dice.pick(pool)


def chunk_kinds(dice: Dice, difficulty: int) -> list[int]:
    barriers = dice.shuffled(list(range(CHUNK_COUNT)))[: min(CHUNK_COUNT, 1 + difficulty // BARRIER_EVERY)]
    timber_free = difficulty >= TIMBER_LEVEL
    kinds: list[int] = []
    for index in range(CHUNK_COUNT):
        if index in barriers:
            kind = barrier_kind(dice, difficulty, timber_free)
            timber_free = timber_free and kind != TIMBER_WALL
        else:
            kind = POCKET if difficulty >= POCKET_LEVEL and dice.chance() else OPEN
        kinds.append(kind)
    return kinds


def carve_pocket(grid: Grid, left: int, dice: Dice) -> None:
    top, brazier_left = dice.chance(), dice.chance()
    nook, neck = POCKET_ROWS[top]
    brazier, mirror = (left + 1, left + 2) if brazier_left else (left + 2, left + 1)
    grid[nook][brazier] = "B"
    grid[nook][mirror] = "\\" if brazier_left == top else "/"
    grid[neck][left : left + CHUNK_WIDTH] = ["#"] * CHUNK_WIDTH
    grid[neck][mirror] = "."


def carve_pit(grid: Grid, columns: range, dice: Dice, difficulty: int) -> None:
    fill(grid, columns, "o")
    if difficulty >= ISLAND_LEVEL and dice.chance():
        grid[dice.pick(list(ISLAND_ROWS))][columns[-1]] = "B"


def carve(grid: Grid, kind: int, left: int, dice: Dice, difficulty: int) -> None:
    if kind == POCKET:
        carve_pocket(grid, left, dice)
    elif kind == PIT:
        carve_pit(grid, range(left + 1, left + 3), dice, difficulty)
    elif kind == WIDE_PIT:
        carve_pit(grid, range(left, left + 3), dice, difficulty)
    elif kind == GRATE:
        fill(grid, range(left + 1, left + 2), "=")
    elif kind == TIMBER_WALL:
        fill(grid, range(left + 2, left + 3), "T")
        grid[dice.pick(list(FIRE_ROWS))][left] = "B"


def wall_spots(grid: Grid) -> list[tuple[int, int]]:
    return [
        (row, column)
        for row, inward in ((TOP, TOP + 1), (BOTTOM, BOTTOM - 1))
        for column in range(FIRST_CHUNK, EXIT_COLUMN)
        if grid[row][column] == "."
        and grid[inward][column] == "."
        and "#" not in (grid[row][column - 1], grid[row][column + 1])
    ]


def place(grid: Grid, spots: list[tuple[int, int]], count: int, mark: str, dice: Dice) -> None:
    for row, column in dice.shuffled(spots)[:count]:
        grid[row][column] = mark


def moth_spots(grid: Grid, first_column: int) -> list[tuple[int, int]]:
    return [
        (row, column) for row in MOTH_ROWS for column in range(first_column, EXIT_COLUMN) if grid[row][column] == "."
    ]


def moth_column(kinds: list[int]) -> int:
    if TIMBER_WALL not in kinds:
        return FIRST_CHUNK
    return FIRST_CHUNK + kinds.index(TIMBER_WALL) * CHUNK_WIDTH + CHUNK_WIDTH - 1


def layout(dice: Dice, difficulty: int) -> tuple[str, ...]:
    grid = blank()
    kinds = chunk_kinds(dice, difficulty)
    for index, kind in enumerate(kinds):
        carve(grid, kind, FIRST_CHUNK + index * CHUNK_WIDTH, dice, difficulty)
    place(grid, wall_spots(grid), min(WALL_BRAZIER_CAP, 1 + difficulty // WALL_BRAZIER_EVERY), "B", dice)
    place(grid, moth_spots(grid, moth_column(kinds)), min(MOTH_CAP, (difficulty + 1) // 2), "m", dice)
    return tuple("".join(line) for line in grid)


@lru_cache(maxsize=CACHED_LEVELS)
def chamber(seed: int, number: int) -> Chamber:
    rows = layout(Dice(level_seed(seed, number)), min(DIFFICULTY_CAP, number))
    room = compile_room(RoomPlan(rows, ((EAST, MIDDLE, NEXT_AREA),)))
    if not room.braziers:
        raise ValueError(f"Endless level {number} of seed {seed} has no brazier: {rows}")
    return Chamber(room, room_looks(room))
