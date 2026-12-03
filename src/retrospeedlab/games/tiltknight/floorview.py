import pyxel

from retrospeedlab.games.tiltknight.palette import (
    BRASS,
    BROWN,
    GOLD,
    INK,
    MIST,
    NIGHT,
    ORANGE,
    RED,
    SKY,
    SLATE,
    STONE,
    WHITE,
)
from retrospeedlab.games.tiltknight.tuning import FIELD_LEFT, FIELD_MIDDLE, FIELD_RIGHT, FIELD_TOP, SCREEN_HEIGHT

TOY_Y = 150
TOY_SHADE = 0.6
TICK = 30
SECOND = 60
MINUTE_TURN = 12


def courses(height: int, width: int, pattern: int) -> None:
    for y in range(FIELD_TOP, SCREEN_HEIGHT, height):
        pyxel.line(FIELD_LEFT, y, FIELD_RIGHT, y, pattern)
        offset = width // 2 if y // height % 2 else 0
        for x in range(FIELD_LEFT + offset, FIELD_RIGHT, width):
            pyxel.line(x, y, x, y + height - 1, pattern)


def rubble(pattern: int) -> None:
    for row, y in enumerate(range(FIELD_TOP, SCREEN_HEIGHT, 10)):
        x = FIELD_LEFT - row * 7 % 13
        while x < FIELD_RIGHT:
            width = 10 + (x * 5 + row * 3) % 11
            pyxel.rectb(x, y, width, 10, pattern)
            x += width


def tiles(pattern: int) -> None:
    for y in range(FIELD_TOP, SCREEN_HEIGHT, 12):
        for x in range(FIELD_LEFT, FIELD_RIGHT, 12):
            pyxel.rectb(x, y, 13, 13, pattern)
            if (x + y) // 12 % 2:
                pyxel.pset(x + 3, y + 3, STONE)


def planks(pattern: int) -> None:
    for x in range(FIELD_LEFT, FIELD_RIGHT, 10):
        pyxel.line(x, FIELD_TOP, x, SCREEN_HEIGHT, pattern)
        for knot in range(FIELD_TOP + x * 7 % 40, SCREEN_HEIGHT, 53):
            pyxel.pset(x + 5, knot, pattern)


def beams(pattern: int) -> None:
    planks(pattern)
    for top in range(FIELD_TOP + 40, SCREEN_HEIGHT, 80):
        pyxel.rect(FIELD_LEFT, top, FIELD_RIGHT - FIELD_LEFT, 5, BROWN)
        pyxel.line(FIELD_LEFT, top, FIELD_RIGHT, top + 70, BROWN)
        pyxel.line(FIELD_RIGHT, top, FIELD_LEFT, top + 70, BROWN)


def barrel(frame: int) -> None:
    pyxel.elli(FIELD_MIDDLE - 30, TOY_Y - 18, 60, 36, BROWN)
    for hoop in (-22, -8, 8, 22):
        pyxel.line(FIELD_MIDDLE + hoop, TOY_Y - 16, FIELD_MIDDLE + hoop, TOY_Y + 16, NIGHT)
    pyxel.circ(FIELD_MIDDLE + 30, TOY_Y, 4, BRASS)
    pyxel.pset(FIELD_MIDDLE + 31, TOY_Y + 6 + frame // 8 % 8, RED)


def cauldron(frame: int) -> None:
    pyxel.tri(FIELD_MIDDLE - 14, TOY_Y + 26, FIELD_MIDDLE + 14, TOY_Y + 26, FIELD_MIDDLE, TOY_Y + 12, ORANGE)
    pyxel.elli(FIELD_MIDDLE - 26, TOY_Y - 14, 52, 36, NIGHT)
    pyxel.rect(FIELD_MIDDLE - 28, TOY_Y - 16, 57, 5, STONE)
    for bubble in range(4):
        rise = (frame // 4 + bubble * 9) % 30
        pyxel.circb(FIELD_MIDDLE - 15 + bubble * 10, TOY_Y - 18 - rise, 2, MIST)


def crest(frame: int) -> None:
    pyxel.line(FIELD_MIDDLE - 36, TOY_Y - 30, FIELD_MIDDLE + 36, TOY_Y + 30, MIST)
    pyxel.line(FIELD_MIDDLE + 36, TOY_Y - 30, FIELD_MIDDLE - 36, TOY_Y + 30, MIST)
    pyxel.rect(FIELD_MIDDLE - 16, TOY_Y - 18, 33, 24, RED)
    pyxel.tri(FIELD_MIDDLE - 16, TOY_Y + 6, FIELD_MIDDLE + 16, TOY_Y + 6, FIELD_MIDDLE, TOY_Y + 24, RED)
    pyxel.rect(FIELD_MIDDLE - 2, TOY_Y - 18, 5, 40, GOLD)
    pyxel.rect(FIELD_MIDDLE - 16, TOY_Y - 6, 33, 5, GOLD)


def chart(frame: int) -> None:
    pyxel.rect(FIELD_MIDDLE - 38, TOY_Y - 24, 77, 46, SLATE)
    pyxel.rect(FIELD_MIDDLE - 42, TOY_Y - 26, 5, 50, BRASS)
    pyxel.rect(FIELD_MIDDLE + 38, TOY_Y - 26, 5, 50, BRASS)
    for step in range(0, 60, 4):
        pyxel.pset(FIELD_MIDDLE - 30 + step, TOY_Y + 10 - step // 3 + step % 8 // 4, MIST)
    pyxel.line(FIELD_MIDDLE + 28, TOY_Y - 14, FIELD_MIDDLE + 34, TOY_Y - 8, RED)
    pyxel.line(FIELD_MIDDLE + 34, TOY_Y - 14, FIELD_MIDDLE + 28, TOY_Y - 8, RED)


def clock(frame: int) -> None:
    pyxel.circ(FIELD_MIDDLE, TOY_Y, 30, BRASS)
    pyxel.circ(FIELD_MIDDLE, TOY_Y, 26, NIGHT)
    for hour in range(12):
        dx, dy = HANDS[hour]
        pyxel.pset(FIELD_MIDDLE + dx * 22 // 10, TOY_Y + dy * 22 // 10, MIST)
    minute = HANDS[frame // SECOND % 12]
    hour = HANDS[frame // (SECOND * MINUTE_TURN) % 12]
    pyxel.line(FIELD_MIDDLE, TOY_Y, FIELD_MIDDLE + minute[0] * 2, TOY_Y + minute[1] * 2, MIST)
    pyxel.line(FIELD_MIDDLE, TOY_Y, FIELD_MIDDLE + hour[0] * 13 // 10, TOY_Y + hour[1] * 13 // 10, RED)
    pyxel.circ(FIELD_MIDDLE, TOY_Y, 2, BRASS)


def nest(frame: int) -> None:
    pyxel.elli(FIELD_MIDDLE - 34, TOY_Y, 68, 18, BROWN)
    for twig in range(0, 68, 6):
        pyxel.line(FIELD_MIDDLE - 34 + twig, TOY_Y + 4, FIELD_MIDDLE - 28 + twig, TOY_Y + 14, BRASS)
    for egg in (-12, 0, 12):
        pyxel.elli(FIELD_MIDDLE + egg - 4, TOY_Y - 6, 9, 11, MIST)
    bob = frame // TICK % 2
    pyxel.elli(FIELD_MIDDLE + 14, TOY_Y - 34 + bob, 20, 14, INK)
    pyxel.circ(FIELD_MIDDLE + 32, TOY_Y - 36 + bob, 5, INK)
    pyxel.tri(
        FIELD_MIDDLE + 36,
        TOY_Y - 37 + bob,
        FIELD_MIDDLE + 43,
        TOY_Y - 35 + bob,
        FIELD_MIDDLE + 36,
        TOY_Y - 33 + bob,
        GOLD,
    )
    pyxel.pset(FIELD_MIDDLE + 33, TOY_Y - 38 + bob, WHITE)


def belfry(frame: int) -> None:
    for left in (FIELD_LEFT + 14, FIELD_RIGHT - 44):
        pyxel.rect(left, TOY_Y - 20, 30, 40, INK)
        pyxel.circ(left + 15, TOY_Y - 20, 15, INK)
        for star in range(4):
            pyxel.pset(left + 4 + star * 7, TOY_Y - 22 + star * 11 % 30, SKY if (frame // TICK + star) % 3 else WHITE)
        pyxel.line(left + 15, TOY_Y - 34, left + 15, TOY_Y + 19, SLATE)
    sway = frame // TICK % 2
    for knot in range(FIELD_TOP + 60, TOY_Y + 40, 6):
        pyxel.line(FIELD_MIDDLE + sway, knot, FIELD_MIDDLE - sway, knot + 5, BRASS)


def ashlar(pattern: int) -> None:
    courses(12, 24, pattern)


def bricks(pattern: int) -> None:
    courses(8, 16, pattern)


def blocks(pattern: int) -> None:
    courses(16, 32, pattern)


HANDS = ((0, -10), (5, -9), (9, -5), (10, 0), (9, 5), (5, 9), (0, 10), (-5, 9), (-9, 5), (-10, 0), (-9, -5), (-5, -9))
WALLS = (rubble, tiles, ashlar, planks, bricks, beams, blocks)
TOYS = (barrel, cauldron, crest, chart, clock, nest, belfry)


def draw_floor_look(look: int, base: int, pattern: int, frame: int) -> None:
    pyxel.rect(FIELD_LEFT, FIELD_TOP, FIELD_RIGHT - FIELD_LEFT, SCREEN_HEIGHT - FIELD_TOP, base)
    WALLS[look](pattern)
    pyxel.dither(TOY_SHADE)
    TOYS[look](frame)
    pyxel.dither(1.0)
