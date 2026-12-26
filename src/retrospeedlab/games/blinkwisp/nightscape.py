import pyxel

from retrospeedlab.games.blinkwisp.palette import (
    BONE,
    BROWN,
    DEEP,
    DUSK,
    GOLD,
    INK,
    MIST,
    NIGHT,
    ORANGE,
    PLUM,
    STONE,
)
from retrospeedlab.games.blinkwisp.sheet import FONT
from retrospeedlab.games.shared.lab import LabInk, draw_stars

LAB_INK = LabInk(FONT, INK, BROWN, NIGHT, GOLD, ORANGE, BONE, MIST, NIGHT, GOLD, DUSK)
HOUSES = ((0, 26), (30, 34), (60, 22), (88, 40), (124, 28), (150, 36), (182, 24), (206, 32), (234, 26))
TOWER_HALF, LAMP_HALF, LAMP_HEIGHT = 12, 7, 12
RAYS, RAY_TURN = 6, 2


def night_sky(clock: int, bottom: int) -> None:
    pyxel.cls(NIGHT)
    draw_stars(LAB_INK, 0, 0, pyxel.width, bottom, clock)


def harbour(top: int, bottom: int, clock: int) -> None:
    pyxel.rect(0, top, pyxel.width, bottom - top, DUSK)
    for y in range(top + 3, bottom, 6):
        drift = (clock // 4 + y * 7) % 32
        for x in range(-drift, pyxel.width, 32):
            pyxel.line(x, y, x + 10, y, DEEP)


def shore(bottom: int, lit: int) -> None:
    for index, (x, height) in enumerate(HOUSES):
        top = bottom - height
        pyxel.rect(x, top, 26, height, INK)
        pyxel.tri(x - 2, top, x + 27, top, x + 12, top - 10, INK)
        color = GOLD if index == lit else DUSK
        pyxel.rect(x + 9, top + 8, 7, 7, color)


def lamp_glow(x: int, y: int, light: float, clock: int) -> None:
    if light <= 0:
        return
    flicker = clock // 6 % 3
    pyxel.dither(0.18)
    pyxel.circ(x, y, round(40 * light) + flicker, GOLD)
    pyxel.dither(0.35)
    pyxel.circ(x, y, round(20 * light) + flicker, ORANGE)
    pyxel.dither(0.5)
    for ray in range(RAYS):
        turn = clock * RAY_TURN + ray * 360 / RAYS
        reach = 30 + 30 * light
        pyxel.line(x, y, x + pyxel.cos(turn) * reach, y + pyxel.sin(turn) * reach, GOLD)
    pyxel.dither(1.0)


def keep(x: int, top: int, base: int, light: float, clock: int) -> None:
    pyxel.elli(x - 80, base - 18, 160, 70, INK)
    body = top + LAMP_HEIGHT + 6
    pyxel.rect(x - TOWER_HALF, body, TOWER_HALF * 2, base - body, STONE)
    for y in range(body + 6, base, 8):
        pyxel.line(x - TOWER_HALF, y, x + TOWER_HALF - 1, y, DUSK)
    for merlon in range(x - TOWER_HALF, x + TOWER_HALF, 6):
        pyxel.rect(merlon, body - 4, 4, 4, STONE)
    pyxel.rect(x - 3, body + 14, 6, 9, INK)
    pyxel.rect(x - LAMP_HALF, top + 4, LAMP_HALF * 2, LAMP_HEIGHT, GOLD if light > 0 else DUSK)
    pyxel.rectb(x - LAMP_HALF, top + 4, LAMP_HALF * 2, LAMP_HEIGHT, INK)
    pyxel.line(x, top + 4, x, top + 3 + LAMP_HEIGHT, INK)
    pyxel.tri(x - LAMP_HALF - 3, top + 5, x + LAMP_HALF + 2, top + 5, x, top - 6, PLUM)
    lamp_glow(x, top + 10, light, clock)


def darkness(amount: float) -> None:
    if amount <= 0:
        return
    pyxel.dither(min(1.0, amount))
    pyxel.rect(0, 0, pyxel.width, pyxel.height, INK)
    pyxel.dither(1.0)
