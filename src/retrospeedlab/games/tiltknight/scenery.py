from dataclasses import replace

import pyxel

from retrospeedlab.games.shared.lab import LabInk, draw_bricks, draw_stars
from retrospeedlab.games.tiltknight.palette import (
    BRASS,
    BROWN,
    GOLD,
    INK,
    MIST,
    NIGHT,
    ORANGE,
    RED,
    SLATE,
    STONE,
    TAN,
    WHITE,
)
from retrospeedlab.games.tiltknight.sheet import FONT

LAB_INK = LabInk(FONT, INK, BROWN, NIGHT, GOLD, BRASS, WHITE, MIST, NIGHT, GOLD, SLATE)
STONE_INK = replace(LAB_INK, brick=STONE, mortar=SLATE, rust=MIST)
BAKERY_INK = replace(LAB_INK, brick=RED, mortar=BROWN, rust=ORANGE)
MOON = (36, 28)
STREET_Y = 176
HOUSES = ((0, 34, 30), (34, 26, 42), (60, 40, 24), (100, 30, 36), (130, 36, 28), (166, 28, 44), (194, 34, 32))
DAWN = (NIGHT, SLATE, BROWN, ORANGE, GOLD)


def night_sky(top: int, height: int, clock: int) -> None:
    pyxel.rect(0, top, pyxel.width, height, NIGHT)
    draw_stars(LAB_INK, 0, top, pyxel.width, height, clock)
    pyxel.circ(*MOON, 9, GOLD)
    pyxel.circ(MOON[0] + 4, MOON[1] - 2, 8, NIGHT)


def dawn_sky(top: int, height: int, level: int) -> None:
    band = height // len(DAWN) + 1
    shades = [DAWN[max(0, index + level - len(DAWN) + 1)] for index in range(len(DAWN))]
    for index, color in enumerate(shades):
        pyxel.rect(0, top + index * band, pyxel.width, band, color)
        if index + 1 < len(shades):
            pyxel.dither(0.5)
            pyxel.rect(0, top + index * band + band * 2 // 3, pyxel.width, band // 3, shades[index + 1])
            pyxel.dither(1.0)


def roofs(bottom: int, lit: int) -> None:
    for index, (left, width, height) in enumerate((*HOUSES, *((x + 228, w, h) for x, w, h in HOUSES[:1]))):
        top = bottom - height
        pyxel.rect(left, top, width, height, SLATE)
        pyxel.tri(left - 2, top, left + width + 1, top, left + width // 2, top - 12, INK)
        for window in range(left + 6, left + width - 8, 12):
            pyxel.rect(window, top + 8, 5, 7, GOLD if (index * 3 + window) % 7 < lit else INK)


def street(top: int) -> None:
    pyxel.rect(0, top, pyxel.width, pyxel.height - top, STONE)
    pyxel.line(0, top, pyxel.width, top, MIST)
    for row, y in enumerate(range(top + 6, pyxel.height, 6)):
        for x in range(row % 2 * 8, pyxel.width, 16):
            pyxel.line(x, y, x + 10, y, SLATE)


def shopfront(left: int, top: int, bottom: int) -> None:
    draw_bricks(BAKERY_INK, left, top, pyxel.width, bottom)
    pyxel.rect(left - 4, top - 6, pyxel.width - left + 4, 7, BROWN)
    pyxel.line(left - 4, top - 6, pyxel.width, top - 6, TAN)


def pane(x: int, y: int, width: int, height: int, glow: float) -> None:
    pyxel.rect(x - 4, y - 4, width + 8, height + 8, BROWN)
    pyxel.rect(x, y, width, height, NIGHT)
    if glow:
        pyxel.dither(glow)
        pyxel.rect(x, y, width, height, GOLD)
        pyxel.dither(1.0)


def mullions(x: int, y: int, width: int, height: int) -> None:
    pyxel.rect(x + width // 2 - 1, y, 3, height, BROWN)
    pyxel.rect(x, y + height // 2 - 1, width, 3, BROWN)
    pyxel.rect(x - 8, y + height + 4, width + 16, 5, TAN)
    pyxel.line(x - 8, y + height + 8, x + width + 8, y + height + 8, BROWN)
