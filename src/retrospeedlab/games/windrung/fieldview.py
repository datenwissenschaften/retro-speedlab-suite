import pyxel

from retrospeedlab.games.windrung.codes import BOLT, DOWNDRAFT, MAILBOX, ROCK, THORN, UPDRAFT
from retrospeedlab.games.windrung.courses import Course
from retrospeedlab.games.windrung.draw import sprite
from retrospeedlab.games.windrung.field import bolt_lit, bolt_warning, gull_heading, gull_x, gulls, kind
from retrospeedlab.games.windrung.horizons import draw_horizon
from retrospeedlab.games.windrung.palette import GOLD, STEEL, WHITE
from retrospeedlab.games.windrung.themes import SNOW, STRATA, WINDOWS, Theme
from retrospeedlab.games.windrung.tuning import BYTE_LIMIT, HALF_TILE, LAYER_ROWS, LAYERS, ROWS, TILE, VIEW_COLUMNS

STREAKS_PER_LAYER = 12
STREAK_SPREAD = 97
STREAK_ROWS = 11
STREAK_LENGTH = 8
FLAP_FRAMES = 6
BLINK = 4
BOLT_JAG = 3
CHEVRON_STEP = 8
SPECKLE = 37
BUMP_RADIUS = 5
LAYER_HEIGHT = TILE * LAYER_ROWS
SUBPIXELS = 16
CLOUDS = 4
CLOUD_SPACING = 83
CLOUD_WIDTH = 34
CLOUD_TOP = 14
CLOUD_DROP = 61
CLOUD_RANGE = 150
PARALLAX = 4


def draw_stripes(theme: Theme) -> None:
    for layer in range(LAYERS):
        pyxel.rect(0, layer * LAYER_HEIGHT, BYTE_LIMIT + 1, LAYER_HEIGHT, theme.stripes[layer % 2])


def draw_backdrop(theme: Theme, left: int, clock: int) -> None:
    draw_horizon(theme.horizon, left, clock)
    if theme.cloudy:
        return
    span = BYTE_LIMIT + CLOUD_WIDTH
    for index in range(CLOUDS):
        x = (index * CLOUD_SPACING - left // PARALLAX) % span - CLOUD_WIDTH // 2
        y = CLOUD_TOP + index * CLOUD_DROP % CLOUD_RANGE
        pyxel.elli(x, y, CLOUD_WIDTH, 9, WHITE)
        pyxel.elli(x + 8, y - 5, CLOUD_WIDTH // 2, 9, WHITE)


def draw_streaks(course: Course, winds: list[int], theme: Theme, left: int, clock: int) -> None:
    span = course.width * TILE
    for layer, wind in enumerate(winds):
        if not wind:
            continue
        length = STREAK_LENGTH + abs(wind) // 3
        for index in range(STREAKS_PER_LAYER):
            seed = (layer * STREAKS_PER_LAYER + index) * STREAK_SPREAD
            x = (seed + clock * wind // SUBPIXELS) % span
            if left - length <= x <= left + VIEW_COLUMNS * TILE:
                y = layer * LAYER_HEIGHT + 4 + seed % STREAK_ROWS * 2
                tail = length if wind < 0 else -length
                pyxel.line(x, y, x + tail, y, theme.streak)
                pyxel.line(x + tail // 2, y + 1, x + tail, y + 1, theme.streak)


def draw_detail(column: int, row: int, theme: Theme) -> None:
    x, y = column * TILE, row * TILE
    if theme.detail == WINDOWS:
        for left in (3, 10):
            lit = (column * SPECKLE + row * 7 + left) % 5 == 0
            pyxel.rect(x + left, y + 5, 3, 5, GOLD if lit else theme.shade)
        return
    if theme.detail == STRATA:
        pyxel.line(x, y + 6 + column % 3, x + TILE - 1, y + 6 + column % 3, theme.shade)
        return
    for dot in range(3):
        spot = (column * SPECKLE + row * 11 + dot * 53) % (TILE * TILE)
        pyxel.pset(x + spot % TILE, y + spot // TILE, WHITE if theme.detail == SNOW else theme.shade)


def draw_rock(course: Course, column: int, row: int, theme: Theme) -> None:
    x, y = column * TILE, row * TILE
    pyxel.rect(x, y, TILE, TILE, theme.fill)
    draw_detail(column, row, theme)
    if kind(course, column - 1, row) != ROCK:
        pyxel.line(x, y, x, y + TILE - 1, theme.shade)
    if kind(course, column + 1, row) != ROCK:
        pyxel.line(x + TILE - 1, y, x + TILE - 1, y + TILE - 1, theme.shade)
    if kind(course, column, row - 1) == ROCK:
        return
    if theme.cloudy:
        pyxel.circ(x + 4, y + 4, BUMP_RADIUS, theme.fill)
        pyxel.circ(x + 11, y + 3, BUMP_RADIUS, theme.fill)
        pyxel.line(x + 2, y, x + 6, y, theme.surface)
        pyxel.line(x + 9, y - 1, x + 13, y - 1, theme.surface)
        return
    pyxel.rect(x, y, TILE, 4, theme.surface)
    pyxel.line(x, y + 4, x + TILE - 1, y + 4, theme.shade)


def draw_draft(column: int, row: int, upward: bool, theme: Theme, clock: int) -> None:
    x, y = column * TILE, row * TILE
    lift = clock // 2 % CHEVRON_STEP
    for offset in range(0, TILE, CHEVRON_STEP):
        top = y + (offset - lift) % TILE if upward else y + (offset + lift) % TILE
        tip = -2 if upward else 2
        pyxel.line(x + 4, top - tip, x + HALF_TILE, top, theme.streak)
        pyxel.line(x + HALF_TILE, top, x + TILE - 4, top - tip, theme.streak)


def draw_bolt(course: Course, column: int, row: int, clock: int) -> None:
    x, y = column * TILE + HALF_TILE, row * TILE
    if bolt_lit(course, column, clock):
        jag = BOLT_JAG if (clock // 2 + row) % 2 else -BOLT_JAG
        pyxel.line(x - jag, y, x + jag, y + HALF_TILE, GOLD)
        pyxel.line(x + jag, y + HALF_TILE, x - jag, y + TILE, GOLD)
        pyxel.line(x - jag + 1, y, x + jag + 1, y + HALF_TILE, WHITE)
        return
    warned = bolt_warning(course, column, clock) and clock // BLINK % 2
    for dot in range(0, TILE, 4):
        pyxel.pset(x, y + dot + clock // 4 % 4, GOLD if warned else STEEL)


def draw_mailbox(column: int, row: int, frame: int) -> None:
    x, y = column * TILE, row * TILE
    sprite("Mailbox", x + 3, y + 2)
    sprite("Flag", x + 12, y + 2 + frame // 8 % 2)
    bob = frame // 6 % 4
    pyxel.tri(x + 4, y - 12 + bob, x + 12, y - 12 + bob, x + HALF_TILE, y - 6 + bob, GOLD)


def draw_tile(course: Course, column: int, row: int, theme: Theme, clock: int) -> None:
    here = kind(course, column, row)
    if here == ROCK:
        draw_rock(course, column, row, theme)
    elif here == THORN:
        sprite("Wave" if row == ROWS - 1 and theme.thorn == "Spike" else theme.thorn, column * TILE, row * TILE)
    elif here in (UPDRAFT, DOWNDRAFT):
        draw_draft(column, row, here == UPDRAFT, theme, clock)
    elif here == BOLT:
        draw_bolt(course, column, row, clock)


def draw_gulls(course: Course, clock: int) -> None:
    for gull in gulls(course):
        heading = "right" if gull_heading(gull, clock) > 0 else "left"
        flap = "Gull flap " if clock // FLAP_FRAMES % 2 else "Gull "
        sprite(f"{flap}{heading}", gull_x(gull, clock) - 6, gull.y - 3)


def draw_course(course: Course, theme: Theme, left: int, clock: int, frame: int) -> None:
    first = left // TILE
    for row in range(ROWS):
        for column in range(first, first + VIEW_COLUMNS + 1):
            draw_tile(course, column, row, theme, clock)
            if kind(course, column, row) == MAILBOX:
                draw_mailbox(column, row, frame)
    draw_gulls(course, clock)
