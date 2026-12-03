from dataclasses import dataclass
from functools import lru_cache

from retrospeedlab.games.windrung.codes import BOLT, GULL_MARK, MAILBOX, OPEN, ROCK, START_MARK
from retrospeedlab.games.windrung.courses import Course
from retrospeedlab.games.windrung.tuning import (
    BOLT_PERIOD,
    BOLT_STAGGER,
    BOLT_STRIKE,
    BOLT_WARN,
    GULL_REACH,
    HALF_TILE,
    LAYER_ROWS,
    LAYERS,
    ROWS,
    TILE,
    VIEW_WIDTH,
)

COURSE_CACHE = 64


@dataclass(slots=True, frozen=True)
class Gull:
    y: int
    left: int
    right: int


def kind(course: Course, column: int, row: int) -> int:
    width = course.width
    if 0 <= column < width and 0 <= row < ROWS:
        return course.grid[row * width + column]
    return ROCK


def tile_center(column: int, row: int) -> tuple[int, int]:
    return column * TILE + HALF_TILE, row * TILE + HALF_TILE


def find(course: Course, mark: str) -> list[tuple[int, int]]:
    return [(column, row) for row, line in enumerate(course.rows) for column, here in enumerate(line) if here == mark]


def start_point(course: Course) -> tuple[int, int]:
    return tile_center(*find(course, START_MARK)[0])


def mailbox_tile(course: Course) -> tuple[int, int]:
    width = course.width
    spot = course.grid.index(MAILBOX)
    return spot % width, spot // width


def free_run(course: Course, column: int, row: int, step: int) -> int:
    reach = 0
    while reach < GULL_REACH and kind(course, column + step * (reach + 1), row) == OPEN:
        reach += 1
    return reach


@lru_cache(maxsize=COURSE_CACHE)
def gulls(course: Course) -> tuple[Gull, ...]:
    found: list[Gull] = []
    for column, row in find(course, GULL_MARK):
        left, right = free_run(course, column, row, -1), free_run(course, column, row, 1)
        center_x, center_y = tile_center(column, row)
        found.append(Gull(center_y, center_x - left * TILE, center_x + right * TILE))
    return tuple(found)


def gull_x(gull: Gull, clock: int) -> int:
    span = gull.right - gull.left
    if not span:
        return gull.left
    phase = clock % (2 * span)
    return gull.left + (phase if phase < span else 2 * span - phase)


def gull_heading(gull: Gull, clock: int) -> int:
    span = gull.right - gull.left
    return 1 if span and clock % (2 * span) < span else -1


@lru_cache(maxsize=COURSE_CACHE)
def bolt_curtains(course: Course) -> tuple[int, ...]:
    grid, width = course.grid, course.width
    curtains, count = [0] * width, 0
    for column in range(width):
        if BOLT in grid[column::width]:
            count += column == 0 or not curtains[column - 1]
            curtains[column] = count
    return tuple(curtains)


def bolt_phase(course: Course, column: int, clock: int) -> int:
    curtain = bolt_curtains(course)[column] if 0 <= column < course.width else 0
    return (clock + curtain * BOLT_STAGGER) % BOLT_PERIOD


def bolt_lit(course: Course, column: int, clock: int) -> bool:
    return bolt_phase(course, column, clock) >= BOLT_PERIOD - BOLT_STRIKE


def bolt_warning(course: Course, column: int, clock: int) -> bool:
    phase = bolt_phase(course, column, clock)
    return BOLT_PERIOD - BOLT_STRIKE - BOLT_WARN <= phase < BOLT_PERIOD - BOLT_STRIKE


def layer_of(y: int) -> int:
    return max(0, min(LAYERS - 1, y // (TILE * LAYER_ROWS)))


def camera_x(course: Course, x: int) -> int:
    return max(0, min(course.width * TILE - VIEW_WIDTH, x - VIEW_WIDTH // 2))
