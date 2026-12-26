import pyxel

from retrospeedlab.games.milkhop.cast import blit
from retrospeedlab.games.milkhop.palette import (
    INK,
    LEAF,
    MILK,
    MUSTARD,
    PLANK,
    ROSE,
    STONE,
    WOOD,
)
from retrospeedlab.games.milkhop.sheet import FONT
from retrospeedlab.games.shared.font import text_width, write

STALL_WIDTH, AWNING_Y, COUNTER_Y, GROUND_Y = 64, 104, 146, 166


BUNTING = (ROSE, MUSTARD, MILK, LEAF)


BOTTLES, WARES = 5, 3


def goods(x: int, kind: str, count: int) -> None:
    for item in range(count):
        left = x + 8 + item * 12
        if kind == "CHEESE":
            pyxel.circ(left, COUNTER_Y - 5, 5, MUSTARD)
            pyxel.line(left, COUNTER_Y - 5, left + 4, COUNTER_Y - 8, WOOD)
        elif kind == "BREAD":
            pyxel.elli(left - 5, COUNTER_Y - 7, 11, 7, WOOD)
            pyxel.line(left - 2, COUNTER_Y - 5, left + 2, COUNTER_Y - 6, PLANK)


def bottles(x: int, count: int) -> None:
    for bottle in range(count):
        blit("Bottle", x + STALL_WIDTH - 9 - bottle * 9, COUNTER_Y, False, 1)


def stall(x: int, stripe: int, kind: str, milk: int, clock: int) -> None:
    for post in (x + 2, x + STALL_WIDTH - 5):
        pyxel.rect(post, AWNING_Y, 3, GROUND_Y - AWNING_Y + 10, WOOD)
    for stripe_x in range(0, STALL_WIDTH, 8):
        color = stripe if stripe_x // 8 % 2 else MILK
        pyxel.rect(x + stripe_x, AWNING_Y - 10, 8, 10, color)
        flap = round(pyxel.sin(clock * 9 + stripe_x * 20) * 1.5) if kind == "DAIRY" and not milk else 0
        pyxel.tri(x + stripe_x, AWNING_Y, x + stripe_x + 7, AWNING_Y, x + stripe_x + 4, AWNING_Y + 4 + flap, color)
    sign_width = text_width(kind, 1) + 8
    pyxel.rect(x + (STALL_WIDTH - sign_width) // 2, AWNING_Y - 22, sign_width, 11, WOOD)
    write(FONT, x + (STALL_WIDTH - sign_width) // 2 + 4, AWNING_Y - 20, kind, MILK, 1)
    pyxel.rect(x, COUNTER_Y, STALL_WIDTH, 5, PLANK)
    pyxel.rect(x + 2, COUNTER_Y + 5, STALL_WIDTH - 4, GROUND_Y - COUNTER_Y + 4, WOOD)
    for plank in range(x + 10, x + STALL_WIDTH - 4, 12):
        pyxel.line(plank, COUNTER_Y + 6, plank, GROUND_Y + 8, INK)
    goods(x, kind, 0 if kind == "DAIRY" else WARES)
    bottles(x, milk)


def bunting(clock: int) -> None:
    for x in range(0, pyxel.width, 12):
        sag = round(pyxel.sin(x * 2.8) * 6 + pyxel.sin(clock * 5 + x) * 1.5)
        pyxel.tri(x, 66 + sag, x + 9, 66 + sag, x + 4, 74 + sag, BUNTING[x // 12 % len(BUNTING)])


def pigeon(x: int, clock: int) -> None:
    peck = 2 if (clock + x) // 9 % 4 == 0 else 0
    pyxel.elli(x - 5, 184, 10, 6, STONE)
    pyxel.circ(x + 4, 183 + peck, 2, STONE)
    pyxel.pset(x + 5, 182 + peck, INK)
    pyxel.pset(x + 7, 183 + peck, MUSTARD)
    pyxel.line(x - 1, 190, x - 1, 192, ROSE)
