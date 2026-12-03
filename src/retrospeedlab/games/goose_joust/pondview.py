import pyxel

from retrospeedlab.games.goose_joust.arenas import Arena
from retrospeedlab.games.goose_joust.body import Ledge
from retrospeedlab.games.goose_joust.draw import band, faded, glow, solid
from retrospeedlab.games.goose_joust.palette import (
    BARK,
    GOLD,
    LEAF,
    MIST,
    MOSS,
    RED,
    ROSE,
    SKY,
    STONE,
    WATER,
    WHITE,
    WOOD,
)
from retrospeedlab.games.goose_joust.pieces import WATER_LINE, pads
from retrospeedlab.games.goose_joust.props import bank, cloud, drift, flower, hung, plank, reeds, water
from retrospeedlab.games.goose_joust.trig import UNIT, cosine, sine
from retrospeedlab.games.goose_joust.tuning import ARENA_HEIGHT, ARENA_WIDTH

HILLS = ((0, 150), (40, 136), (90, 146), (140, 128), (190, 142), (230, 132), (256, 140))
TREES = ((30, 140), (62, 137), (120, 134), (150, 130), (214, 136))
MILL_X, MILL_TOP = 196, 112
WHEEL_X, WHEEL_Y, WHEEL_RADIUS = 186, 176, 18
SPOKES = 8
REED_SPOTS = (4, 26, 214, 240)
JETTY_LINE = 130


def hills() -> None:
    for (x0, y0), (x1, y1) in zip(HILLS, HILLS[1:]):
        for x in range(x0, x1):
            top = y0 + (y1 - y0) * (x - x0) // (x1 - x0)
            pyxel.line(x, top, x, WATER_LINE, LEAF)
            pyxel.pset(x, top, MOSS)
    for x, y in TREES:
        pyxel.rect(x, y - 2, 2, 6, BARK)
        pyxel.circ(x + 1, y - 6, 6, MOSS)
        pyxel.circ(x - 1, y - 8, 3, LEAF)


def mill() -> None:
    pyxel.rect(MILL_X, MILL_TOP, 52, WATER_LINE - MILL_TOP, STONE)
    for row in range(MILL_TOP + 6, WATER_LINE, 7):
        pyxel.line(MILL_X, row, MILL_X + 51, row, MIST)
    pyxel.tri(MILL_X - 6, MILL_TOP, MILL_X + 58, MILL_TOP, MILL_X + 26, MILL_TOP - 26, RED)
    pyxel.line(MILL_X - 6, MILL_TOP, MILL_X + 26, MILL_TOP - 26, BARK)
    pyxel.rect(MILL_X + 20, MILL_TOP + 14, 10, 14, GOLD)
    pyxel.rect(MILL_X + 24, MILL_TOP + 14, 2, 14, BARK)


def wheel(time: int) -> None:
    pyxel.circb(WHEEL_X, WHEEL_Y, WHEEL_RADIUS, BARK)
    pyxel.circb(WHEEL_X, WHEEL_Y, WHEEL_RADIUS - 1, WOOD)
    for spoke in range(SPOKES):
        angle = time // 2 + spoke * 256 // SPOKES
        tip_x = WHEEL_X + cosine(angle) * WHEEL_RADIUS // UNIT
        tip_y = WHEEL_Y + sine(angle) * WHEEL_RADIUS // UNIT
        pyxel.line(WHEEL_X, WHEEL_Y, tip_x, tip_y, WOOD)
        pyxel.rect(tip_x - 2, tip_y - 2, 4, 4, BARK)
    pyxel.circ(WHEEL_X, WHEEL_Y, 3, BARK)


def lily(ledge: Ledge) -> None:
    middle = ledge.left + ledge.width // 2
    for x in (middle, middle - ARENA_WIDTH, middle + ARENA_WIDTH):
        pyxel.elli(x - 13, ledge.top - 1, 26, 7, MOSS)
        pyxel.elli(x - 12, ledge.top - 2, 24, 6, LEAF)
        pyxel.tri(x, ledge.top + 1, x + 8, ledge.top + 4, x + 10, ledge.top - 1, MOSS)
        flower(x - 5, ledge.top - 2)


def draw_pond_back(arena: Arena, time: int) -> None:
    band(0, 60, SKY, 4)
    band(60, WATER_LINE, WHITE, 0)
    faded(0.5)
    pyxel.rect(0, 56, ARENA_WIDTH, 8, SKY)
    solid()
    glow(44, 44, 22, GOLD, 0.25)
    pyxel.circ(44, 44, 12, GOLD)
    pyxel.circ(44, 44, 8, WHITE)
    for origin, y, size, slowness in ((20, 30, 6, 9), (150, 46, 8, 6), (90, 74, 5, 12)):
        cloud(drift(origin, time, slowness, size), y, size, WHITE)
    hills()
    mill()
    bank(arena.ledges[0])
    for ledge in arena.ledges[1:]:
        if ledge.top >= JETTY_LINE:
            plank(ledge, ARENA_HEIGHT - ledge.top)
        else:
            hung(ledge)


def draw_pond_front(arena: Arena, time: int) -> None:
    water(WATER_LINE, time, WATER, SKY)
    wheel(time)
    for pad in pads(time):
        lily(pad)
    for x in REED_SPOTS:
        reeds(x, WATER_LINE + 2, 18, time)
    faded(0.4)
    pyxel.line(0, WATER_LINE + 1, ARENA_WIDTH, WATER_LINE + 1, ROSE)
    solid()
