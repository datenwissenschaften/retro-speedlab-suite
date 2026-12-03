import pyxel

from retrospeedlab.games.goose_joust.arenas import Arena
from retrospeedlab.games.goose_joust.draw import band, faded, glow, solid
from retrospeedlab.games.goose_joust.palette import BEAK, GOLD, INK, NIGHT, PLUM, RED, ROSE, STONE, WATER, WHITE
from retrospeedlab.games.goose_joust.pieces import WATER_LINE
from retrospeedlab.games.goose_joust.props import stone, water
from retrospeedlab.games.goose_joust.trig import swing
from retrospeedlab.games.goose_joust.tuning import ARENA_HEIGHT, ARENA_WIDTH

SUN_X, SUN_Y = 128, 150
TOWERS = ((20, 70, 22), (70, 100, 16), (118, 40, 24), (176, 92, 18), (222, 60, 22))


def tower(x: int, top: int, width: int) -> None:
    pyxel.rect(x, top, width, WATER_LINE - top, PLUM)
    for notch in range(x, x + width, 6):
        pyxel.rect(notch, top - 4, 3, 4, PLUM)
    pyxel.rect(x + width // 2 - 1, top + 12, 3, 6, GOLD)


def flag(x: int, top: int, time: int) -> None:
    pyxel.line(x, top - 4, x, top - 18, INK)
    for column in range(10):
        lift = swing(time * 3 + column * 20, 256, 2)
        pyxel.line(x + 1 + column, top - 17 + lift, x + 1 + column, top - 13 + lift, RED if column < 8 else BEAK)


def draw_keep_back(arena: Arena, time: int) -> None:
    band(0, 50, PLUM, 4)
    band(50, 100, RED, 4)
    band(100, 140, BEAK, 4)
    band(140, WATER_LINE, ROSE, 0)
    glow(SUN_X, SUN_Y, 34, GOLD, 0.3)
    pyxel.circ(SUN_X, SUN_Y, 22, GOLD)
    pyxel.circ(SUN_X, SUN_Y, 16, WHITE)
    for x, top, width in TOWERS:
        tower(x, top, width)
        flag(x + width // 2, top, time)
    faded(0.4)
    pyxel.rect(0, 186, ARENA_WIDTH, WATER_LINE - 186, NIGHT)
    solid()
    for ledge in arena.ledges:
        stone(ledge, True)


def draw_keep_front(arena: Arena, time: int) -> None:
    water(WATER_LINE, time, WATER, ROSE)
    faded(0.5)
    pyxel.rect(SUN_X - 20, WATER_LINE + 4, 40, 2, GOLD)
    pyxel.rect(SUN_X - 12, WATER_LINE + 9, 24, 2, GOLD)
    solid()
    pyxel.rect(0, ARENA_HEIGHT - 3, ARENA_WIDTH, 3, STONE)
