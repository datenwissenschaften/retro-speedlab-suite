from dataclasses import replace
from functools import lru_cache

from retrospeedlab.games.saltskid.codes import BRINE, DUNE, RAMP
from retrospeedlab.games.saltskid.course import Band, Course, Point, Rival, Rock
from retrospeedlab.games.saltskid.courses import COBB, RUSK, VELL
from retrospeedlab.games.saltskid.dice import Dice, dice_for
from retrospeedlab.games.saltskid.geometry import Track, track_of
from retrospeedlab.games.saltskid.ramp import ENDLESS_LAPS, Ramp, ramp_for
from retrospeedlab.games.saltskid.trig import wrapped

COLUMNS, ROWS = 6, 5
SPACING = 104
MARGIN = 60
WIDTH = 2 * MARGIN + (COLUMNS - 1) * SPACING
HEIGHT = 2 * MARGIN + (ROWS - 1) * SPACING
JITTER = 10
TRIES_PER_BUMP = 8
STRAIGHT_NODES = 14
STRAIGHT_TOLERANCE = 1200
CLEAR_OF_START = 16
WINDOW_GAP = 24
DUNE_REACH = 60
SCENERY_ROCKS = 3
SCENERY_SIDE = 30
THEMES = 6
LANE_SPREAD = 9
LANE_BASE = 24
CACHED_COURSES = 4

Cell = tuple[int, int]


def seed_loop(dice: Dice) -> list[Cell]:
    column, row = dice.roll(COLUMNS - 1), dice.roll(ROWS - 1)
    return [(column, row), (column + 1, row), (column + 1, row + 1), (column, row + 1)]


def inside(cell: Cell) -> bool:
    return 0 <= cell[0] < COLUMNS and 0 <= cell[1] < ROWS


def bumped(loop: list[Cell], dice: Dice) -> list[Cell]:
    index = dice.roll(len(loop))
    first, second = loop[index], loop[(index + 1) % len(loop)]
    dx, dy = second[0] - first[0], second[1] - first[1]
    push = dice.pick(((-dy, dx), (dy, -dx)))
    outer = [(first[0] + push[0], first[1] + push[1]), (second[0] + push[0], second[1] + push[1])]
    if not all(inside(cell) and cell not in loop for cell in outer):
        return loop
    return [*loop[: index + 1], *outer, *loop[index + 1 :]]


def grown_loop(dice: Dice, bumps: int) -> list[Cell]:
    loop = seed_loop(dice)
    for _ in range(bumps * TRIES_PER_BUMP):
        if len(loop) >= 4 + 2 * bumps:
            break
        loop = bumped(loop, dice)
    return loop


def straight_at(loop: list[Cell], index: int) -> bool:
    before, here, after = loop[index - 1], loop[index], loop[(index + 1) % len(loop)]
    return (here[0] - before[0], here[1] - before[1]) == (after[0] - here[0], after[1] - here[1])


def waypoints(loop: list[Cell], dice: Dice) -> tuple[Point, ...]:
    start = next((index for index in range(len(loop)) if straight_at(loop, index)), 0)
    turned = loop[start:] + loop[:start]
    return tuple(
        (
            MARGIN + column * SPACING + dice.between(-JITTER, JITTER),
            MARGIN + row * SPACING + dice.between(-JITTER, JITTER),
        )
        for column, row in turned
    )


def straight_windows(track: Track) -> list[int]:
    windows: list[int] = []
    index = CLEAR_OF_START
    while index + STRAIGHT_NODES < track.count - CLEAR_OF_START:
        steps = range(1, STRAIGHT_NODES)
        if all(
            abs(wrapped(track.headings[index + step] - track.headings[index])) < STRAIGHT_TOLERANCE for step in steps
        ):
            windows.append(index)
            index += WINDOW_GAP
        else:
            index += 2
    return windows


def features(track: Track, ramp: Ramp, half_width: int, dice: Dice) -> tuple[tuple[Band, ...], tuple[Rock, ...]]:
    windows = straight_windows(track)
    bands: list[Band] = []
    rocks: list[Rock] = []
    for _ in range(min(ramp.dunes, len(windows))):
        at = windows.pop(dice.roll(len(windows)))
        bands += [
            Band(RAMP, at + 2, at + 4, -half_width, half_width),
            Band(DUNE, at + 4, at + 10, -DUNE_REACH, DUNE_REACH),
        ]
    for _ in range(min(ramp.slicks, len(windows))):
        at = windows.pop(dice.roll(len(windows)))
        left = dice.pick((-half_width, -4))
        bands.append(Band(BRINE, at + 2, at + 12, left, left + half_width + 4))
    for _ in range(min(ramp.pillars, len(windows))):
        at = windows.pop(dice.roll(len(windows)))
        rocks.append(Rock(at + 6, dice.pick((-half_width // 2, half_width // 2)), 6))
    for _ in range(SCENERY_ROCKS):
        side = dice.pick((-1, 1)) * (half_width + SCENERY_SIDE)
        rocks.append(Rock(dice.roll(track.count), side, dice.between(6, 10)))
    return tuple(bands), tuple(rocks)


def rivals(ramp: Ramp, half_width: int) -> tuple[Rival, ...]:
    lane = LANE_SPREAD * half_width // LANE_BASE
    return (
        Rival("RUSK", RUSK, ramp.paces[0], -lane, False),
        Rival("VELL", VELL, ramp.paces[1], lane, False),
        Rival("COBB", COBB, ramp.paces[2], 0, False),
    )


@lru_cache(maxsize=CACHED_COURSES)
def endless_course(seed: int, number: int) -> Course:
    dice, ramp = dice_for(seed, number), ramp_for(number)
    points = waypoints(grown_loop(dice, ramp.bumps), dice)
    theme = number % THEMES
    base = Course(
        f"CIRCUIT {number + 1}",
        "A FRESH LOOP ON THE OPEN FLAT",
        WIDTH,
        HEIGHT,
        points,
        ramp.half_width,
        ENDLESS_LAPS,
        ramp.wind,
        theme,
        theme + 1,
        rivals(ramp, ramp.half_width),
        (),
        (),
    )
    bands, rocks = features(track_of(base), ramp, ramp.half_width, dice)
    return replace(base, bands=bands, rocks=rocks)
