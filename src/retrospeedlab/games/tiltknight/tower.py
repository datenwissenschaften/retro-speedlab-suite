import pyxel

from retrospeedlab.games.tiltknight.draw import centered, curled_tatu, label
from retrospeedlab.games.tiltknight.palette import (
    BROWN,
    FLOOR_TINTS,
    GOLD,
    INK,
    MIST,
    RED,
    STONE,
    WHITE,
)
from retrospeedlab.games.tiltknight.scenery import night_sky
from retrospeedlab.games.tiltknight.tables import FLOOR_NAMES
from retrospeedlab.games.tiltknight.tyrant import ANGRY, draw_tyrant, rings

LEFT, RIGHT, BOTTOM, STOREY = 64, 192, 196, 20
RING_EVERY = 90
CLIMB = 15
DROPS_AT, CLIMBS_AGAIN = 116, 146
ZIGZAG = RIGHT - LEFT - 24


def storey_top(storey: int) -> int:
    return BOTTOM - (storey + 1) * STOREY


def storey_of(clock: int) -> int:
    if clock < DROPS_AT:
        return min(len(FLOOR_NAMES) - 2, clock // CLIMB)
    if clock < CLIMBS_AGAIN:
        return len(FLOOR_NAMES) - 3
    return len(FLOOR_NAMES) - 3 + min(1, (clock - CLIMBS_AGAIN) // CLIMB)


def ball_spot(clock: int) -> tuple[int, int]:
    storey = storey_of(clock)
    phase = clock * 5 % (2 * ZIGZAG)
    x = LEFT + 12 + (phase if phase < ZIGZAG else 2 * ZIGZAG - phase)
    y = storey_top(storey) + STOREY - 6 - abs(round(pyxel.sin(clock * 12) * 8))
    if DROPS_AT <= clock < DROPS_AT + 12:
        y = storey_top(storey + 1) + (clock - DROPS_AT) * 2
    return x, y


def storeys(clock: int) -> None:
    for storey, name in enumerate(FLOOR_NAMES):
        top = storey_top(storey)
        base, trim = FLOOR_TINTS[storey]
        pyxel.rect(LEFT, top, RIGHT - LEFT, STOREY, base)
        pyxel.rectb(LEFT, top, RIGHT - LEFT, STOREY + 1, STONE)
        pyxel.line(LEFT + 30, top + STOREY - 3, LEFT + 44, top + STOREY - 1, trim)
        pyxel.line(RIGHT - 30, top + STOREY - 3, RIGHT - 44, top + STOREY - 1, trim)
        dropped = DROPS_AT <= clock < CLIMBS_AGAIN and storey == storey_of(clock) + 1
        centered((LEFT + RIGHT) // 2, top + 4, name.upper(), RED if dropped else MIST, 1)
        label(LEFT - 14, top + 7, str(storey + 1), GOLD if storey <= storey_of(clock) else STONE, 1)


def tower(clock: int) -> None:
    night_sky(0, 200, clock)
    pyxel.rect(LEFT - 6, storey_top(len(FLOOR_NAMES) - 1) - 4, RIGHT - LEFT + 12, BOTTOM, INK)
    storeys(clock)
    top = storey_top(len(FLOOR_NAMES) - 1)
    middle = (LEFT + RIGHT) // 2
    pyxel.tri(LEFT - 10, top - 2, RIGHT + 10, top - 2, middle, top - 50, RED)
    pyxel.rect(middle - 16, top - 20, 33, 18, INK)
    pyxel.circ(middle, top - 20, 16, INK)
    pyxel.rect(LEFT - 6, BOTTOM, RIGHT - LEFT + 12, 4, BROWN)
    sway = round(pyxel.sin(clock * 6) * 4)
    draw_tyrant(middle + sway, top - 16, 1, ANGRY, 0)
    rings(middle + sway, top - 16, clock % RING_EVERY)
    x, y = ball_spot(clock)
    curled_tatu(x, y, clock // 3)
    if DROPS_AT + 12 <= clock < DROPS_AT + 24:
        for puff in range(5):
            pyxel.pset(x - 8 + puff * 4, y + 3 - (clock - DROPS_AT - 12) // 3, MIST)
        label(x + 8, y - 12, "OOF", WHITE, 1)
