from dataclasses import dataclass
from functools import lru_cache

from retrospeedlab.games.windrung.balloon import box, covered, strips
from retrospeedlab.games.windrung.codes import BOLT, MAILBOX, THORN
from retrospeedlab.games.windrung.courses import Course
from retrospeedlab.games.windrung.field import COURSE_CACHE, bolt_curtains, bolt_lit, bolt_phase, gull_x, gulls, kind
from retrospeedlab.games.windrung.tuning import (
    BOLT_PERIOD,
    BOLT_STRIKE,
    GULL_HALF_HEIGHT,
    GULL_HALF_WIDTH,
    HALF_HEIGHT,
    HALF_WIDTH,
    HAZARD_INSET,
    ROWS,
    SUBPIXELS,
    TILE,
)

GULL_REACH_X = GULL_HALF_WIDTH + HALF_WIDTH - HAZARD_INSET
GULL_REACH_Y = GULL_HALF_HEIGHT + HALF_HEIGHT - HAZARD_INSET
LOOKAHEAD = 120


@dataclass(slots=True, frozen=True)
class Curtain:
    left: int
    right: int
    top: int
    bottom: int


@lru_cache(maxsize=COURSE_CACHE)
def bolt_columns(course: Course) -> tuple[int, ...]:
    curtains = bolt_curtains(course)
    return tuple(
        column for column in range(course.width) if curtains[column] and (column == 0 or not curtains[column - 1])
    )


def struck(course: Course, point: tuple[int, int], clock: int) -> bool:
    found = strips(course, box(point, HAZARD_INSET))
    if found is None or not any(THORN in strip or BOLT in strip for strip in found):
        return False
    for column, _, here in covered(course, box(point, HAZARD_INSET)):
        if here == THORN or (here == BOLT and bolt_lit(course, column, clock)):
            return True
    return False


def pecked(course: Course, point: tuple[int, int], clock: int) -> bool:
    return any(
        abs(gull_x(gull, clock) - point[0]) < GULL_REACH_X and abs(gull.y - point[1]) < GULL_REACH_Y
        for gull in gulls(course)
    )


def popped(course: Course, point: tuple[int, int], clock: int) -> bool:
    return struck(course, point, clock) or pecked(course, point, clock)


def delivered(course: Course, point: tuple[int, int]) -> bool:
    found = strips(course, box(point, 0))
    return found is not None and any(MAILBOX in strip for strip in found)


@lru_cache(maxsize=COURSE_CACHE)
def curtains(course: Course) -> tuple[Curtain, ...]:
    marks, width = bolt_curtains(course), course.width
    found: list[Curtain] = []
    for first in bolt_columns(course):
        last = first
        while last + 1 < width and marks[last + 1] == marks[first]:
            last += 1
        rows = [row for row in range(ROWS) for column in range(first, last + 1) if kind(course, column, row) == BOLT]
        found.append(Curtain(first * TILE, (last + 1) * TILE, min(rows) * TILE, (max(rows) + 1) * TILE))
    return tuple(found)


def crossing(curtain: Curtain, x: int, velocity: int) -> tuple[int, int] | None:
    near, far = curtain.left - HALF_WIDTH, curtain.right + HALF_WIDTH
    if near < x < far and not velocity:
        return 0, LOOKAHEAD
    if not velocity:
        return None
    enter, leave = (near - x, far - x) if velocity > 0 else (x - far, x - near)
    if leave <= 0:
        return None
    speed = abs(velocity)
    return max(0, enter) * SUBPIXELS // speed, leave * SUBPIXELS // speed


def strikes(phase: int) -> tuple[tuple[int, int], ...]:
    upcoming = (BOLT_PERIOD - BOLT_STRIKE - phase) % BOLT_PERIOD
    following = (upcoming, upcoming + BOLT_STRIKE)
    if phase >= BOLT_PERIOD - BOLT_STRIKE:
        return (0, BOLT_PERIOD - phase), following
    return (following,)


def charged(course: Course, point: tuple[int, int], velocity: int, clock: int) -> bool:
    x, y = point
    for curtain in curtains(course):
        if y + HALF_HEIGHT <= curtain.top or y - HALF_HEIGHT >= curtain.bottom:
            continue
        inside = crossing(curtain, x, velocity)
        if inside is None or inside[0] > LOOKAHEAD:
            continue
        phase = bolt_phase(course, curtain.left // TILE, clock)
        if any(start < inside[1] and inside[0] < end for start, end in strikes(phase)):
            return True
    return False
