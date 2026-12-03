from collections.abc import Callable

import pyxel

from retrospeedlab.games.hailward.draw import glow, polygon, sprite
from retrospeedlab.games.hailward.land import HOUSES
from retrospeedlab.games.hailward.palette import EMBER, FOAM, GULL, ICE, INK, MIST, SLATE, STORM, SWELL, TIMBER
from retrospeedlab.games.hailward.tuning import HORIZON, SCREEN_HEIGHT

JETTY_Y = 201
JETTY_LEFT, JETTY_RIGHT = 118, 150


def jetty(clock: int) -> None:
    pyxel.rect(JETTY_LEFT, JETTY_Y, JETTY_RIGHT - JETTY_LEFT, 2, TIMBER)
    for post in range(JETTY_LEFT + 2, JETTY_RIGHT, 8):
        pyxel.rect(post, JETTY_Y - 3, 2, 10, TIMBER)
        pyxel.pset(post, JETTY_Y - 3, MIST)
    sprite("Gull", JETTY_LEFT + 9 + clock // 90 % 2, JETTY_Y - 6)
    sprite("Gull", JETTY_LEFT + 25, JETTY_Y - 6)


def needle(x: int, top: int, base: int, width: int) -> None:
    shoulders = ((x - width // 2, top + 6), (x, top), (x + width // 2, top + 4))
    polygon(((x - width, base), *shoulders, (x + width, base)), MIST)
    pyxel.line(x + width // 2, top + 4, x + width, base, GULL)
    for y in range(top + 10, base, 9):
        pyxel.line(x - width // 2, y, x + width // 2, y + 1, GULL)
    pyxel.rect(x - width - 2, base - 1, width * 2 + 4, 2, FOAM)


def stacks(clock: int) -> None:
    needle(154, 104, 182, 9)
    needle(232, 126, 180, 6)
    needle(196, 138, 178, 4)


def spire(clock: int) -> None:
    pyxel.rect(192, 112, 6, 14, STORM)
    pyxel.tri(191, 112, 198, 112, 194, 98, STORM)
    pyxel.rect(114, 203, 46, 6, SLATE)
    for x in range(114, 160, 6):
        pyxel.line(x, 203, x, 208, GULL)
    pyxel.line(114, 203, 159, 203, GULL)
    pyxel.rect(156, 194, 4, 9, FOAM)
    pyxel.rect(156, 192, 4, 2, EMBER if clock // 30 % 2 else STORM)
    glow(158, 193, 5, EMBER, 0.25 if clock // 30 % 2 else 0.0)


def stilts(clock: int) -> None:
    for house in HOUSES[1:3]:
        for x in range(house.left + 1, house.left + house.width, 5):
            pyxel.line(x, house.top + house.height, x, SCREEN_HEIGHT, TIMBER)
    for x in range(118, 160, 9):
        pyxel.line(x, 196, x, 222, TIMBER)
        pyxel.pset(x, 196, MIST)


def snow(clock: int) -> None:
    for house in HOUSES:
        right = house.left + house.width
        middle = house.left + house.width // 2
        pyxel.line(house.left - 2, house.top - 1, middle, house.peak, FOAM)
        pyxel.line(middle, house.peak, right + 1, house.top - 1, FOAM)
        for x in range(house.left, right, 3):
            pyxel.line(x, house.top, x, house.top + 1 + x % 3, ICE)
    for x in range(124, 250, 31):
        pyxel.rect(x, HORIZON + 2, 9, 2, FOAM)


def wreck(clock: int) -> None:
    polygon(((206, 152), (214, 142), (240, 146), (244, 154)), INK)
    pyxel.line(214, 142, 240, 146, TIMBER)
    pyxel.line(226, 144, 218, 118, TIMBER)
    pyxel.line(218, 124, 230, 128, TIMBER)
    pyxel.rect(200, 152, 50, 3, STORM)
    pyxel.line(200, 155, 250, 155, SWELL)


def bare(clock: int) -> None:
    for x, width in ((168, 10), (236, 14)):
        polygon(((x - width, 160), (x - width // 3, 152), (x + width // 2, 154), (x + width, 160)), STORM)
        pyxel.line(x - width, 160, x + width, 160, SWELL)


PROPS: dict[str, Callable[[int], None]] = {
    "jetty": jetty,
    "stacks": stacks,
    "spire": spire,
    "stilts": stilts,
    "snow": snow,
    "wreck": wreck,
    "bare": bare,
}


def draw_props(prop: str, clock: int) -> None:
    PROPS[prop](clock)


def draw_fog(clock: int) -> None:
    pyxel.dither(0.5)
    for index, top in enumerate(range(HORIZON - 30, SCREEN_HEIGHT, 14)):
        shift = (clock // (3 + index % 3) + index * 41) % 64
        pyxel.rect(-64 + shift, top, 384, 8, MIST if index % 2 else GULL)
    pyxel.dither(1.0)
