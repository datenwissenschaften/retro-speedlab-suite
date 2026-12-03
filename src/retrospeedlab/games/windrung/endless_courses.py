from functools import lru_cache

from retrospeedlab.games.shared.endless import level_seed
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word
from retrospeedlab.games.windrung.courses import Course
from retrospeedlab.games.windrung.themes import THEMES
from retrospeedlab.games.windrung.tuning import DELIVERIES_PER_SKY, LAYERS, ROWS
from retrospeedlab.games.windrung.winds import BREEZE, CALM, GALE, LIGHT, STRONG

OPEN, ROCK, THORN, BOLT, UPDRAFT, DOWNDRAFT, GULL = ".", "#", "^", "z", "u", "d", "g"
STATE = 0
WORD_BYTES = 2
LEVEL_CACHE = 64
CAPPED_FROM = 18
COAST_THEME = 2
FIRST_WIDTH, WIDTH_STEP = 30, 2
FIRST_SPACING, LEAST_SPACING = 9, 5
FIRST_HEIGHT, MOST_HEIGHT = 3, 8
CLEAR_TOP = 3
SAFE_START, SAFE_END = 5, 6
GROUND_ROW = ROWS - 1
THORNS_FROM, DRAFTS_FROM, GULLS_FROM, BOLTS_FROM, GALES_FROM = 2, 3, 4, 6, 8
GUSTS_FROM, FIRST_GUST, MOST_GUST = 3, 6, 14
CALM_FLOOR = (CALM, LIGHT)

Grid = list[list[str]]


def pick[T](state: bytearray, choices: tuple[T, ...]) -> T:
    return choices[next_random(state, STATE) % len(choices)]


def ramp(first: int, most: int, number: int) -> int:
    level = min(number, CAPPED_FROM)
    return first + (most - first) * level // CAPPED_FROM


def winds_for(state: bytearray, number: int) -> tuple[int, ...]:
    strengths = (LIGHT, BREEZE, STRONG, GALE) if number >= GALES_FROM else (LIGHT, BREEZE)
    middle = tuple(pick(state, strengths) * pick(state, (-1, 1)) for _ in range(LAYERS - 3))
    return (LIGHT, -pick(state, (LIGHT, BREEZE)), *middle, pick(state, CALM_FLOOR))


def fill(grid: Grid, columns: range, rows: range, mark: str) -> None:
    for row in rows:
        for column in columns:
            grid[row][column] = mark


def hill(state: bytearray, grid: Grid, column: int, number: int) -> None:
    height = 2 + next_random(state, STATE) % (ramp(FIRST_HEIGHT, MOST_HEIGHT, number) - 1)
    width = 2 + next_random(state, STATE) % 3
    fill(grid, range(column, column + width), range(GROUND_ROW - height, GROUND_ROW), ROCK)
    if number >= THORNS_FROM and next_random(state, STATE) % 2:
        grid[GROUND_ROW - height - 1][column + width // 2] = THORN


def floater(state: bytearray, grid: Grid, column: int, number: int) -> None:
    top = CLEAR_TOP + 1 + next_random(state, STATE) % 4
    mark = THORN if number >= THORNS_FROM and next_random(state, STATE) % 3 == 0 else ROCK
    fill(grid, range(column, column + 2 + next_random(state, STATE) % 3), range(top, top + 2), mark)


def curtain(state: bytearray, grid: Grid, column: int) -> None:
    width = 2 + next_random(state, STATE) % 3
    fill(grid, range(column, column + width), range(CLEAR_TOP, CLEAR_TOP + 1), ROCK)
    fill(grid, range(column, column + width), range(CLEAR_TOP + 1, GROUND_ROW), BOLT)


def draft(state: bytearray, grid: Grid, column: int) -> None:
    mark = pick(state, (UPDRAFT, DOWNDRAFT))
    fill(grid, range(column, column + 2), range(CLEAR_TOP + 2, GROUND_ROW), mark)


def place_piece(state: bytearray, grid: Grid, column: int, number: int) -> None:
    pieces = ["hill", "hill", "floater"]
    if number >= DRAFTS_FROM:
        pieces.append("draft")
    if number >= BOLTS_FROM:
        pieces.append("curtain")
    chosen = pick(state, tuple(pieces))
    if chosen == "hill":
        hill(state, grid, column, number)
    elif chosen == "floater":
        floater(state, grid, column, number)
    elif chosen == "draft":
        draft(state, grid, column)
    else:
        curtain(state, grid, column)


def add_gulls(state: bytearray, grid: Grid, number: int) -> None:
    if number < GULLS_FROM:
        return
    width = len(grid[0])
    for _ in range(1 + number // GULLS_FROM % 3):
        column = SAFE_START + next_random(state, STATE) % (width - SAFE_START - SAFE_END)
        row = CLEAR_TOP + 1 + next_random(state, STATE) % (GROUND_ROW - CLEAR_TOP - 2)
        if grid[row][column] == OPEN:
            grid[row][column] = GULL


def terrain(state: bytearray, number: int, theme: int) -> Grid:
    width = FIRST_WIDTH + WIDTH_STEP * min(number, CAPPED_FROM)
    grid = [[OPEN] * width for _ in range(ROWS)]
    floor = THORN if theme == COAST_THEME else ROCK
    fill(grid, range(SAFE_START, width - SAFE_END), range(GROUND_ROW, ROWS), floor)
    fill(grid, range(SAFE_START), range(GROUND_ROW, ROWS), ROCK)
    fill(grid, range(width - SAFE_END, width), range(GROUND_ROW, ROWS), ROCK)
    column = SAFE_START + 1
    spacing = FIRST_SPACING - (FIRST_SPACING - LEAST_SPACING) * min(number, CAPPED_FROM) // CAPPED_FROM
    while column < width - SAFE_END - 4:
        place_piece(state, grid, column, number)
        column += spacing + next_random(state, STATE) % 3
    add_gulls(state, grid, number)
    grid[GROUND_ROW - 1][1] = "S"
    grid[GROUND_ROW - 1][width - 2] = "M"
    return grid


@lru_cache(maxsize=LEVEL_CACHE)
def endless_course(seed: int, number: int) -> Course:
    state = bytearray(WORD_BYTES)
    set_word(state, STATE, level_seed(seed, number))
    theme = number // DELIVERIES_PER_SKY % len(THEMES)
    winds = winds_for(state, number)
    grid = terrain(state, number, theme)
    gust = 0 if number < GUSTS_FROM else ramp(FIRST_GUST, MOST_GUST, number)
    rows = tuple("".join(row) for row in grid)
    if next_random(state, STATE) % 2:
        return Course(tuple(row[::-1] for row in rows), tuple(-wind for wind in winds), theme, gust)
    return Course(rows, winds, theme, gust)
