import pyxel

from retrospeedlab.games.shared.lab import LabInk, draw_steam
from retrospeedlab.games.sluicewell.palette import (
    BRICK,
    DEEP,
    FERN,
    FOAM,
    INK,
    MIST,
    MOSS,
    NIGHT,
    RIVER,
    SAND,
    SLATE,
    SPRAY,
    STEEL,
    TIMBER,
)
from retrospeedlab.games.sluicewell.sheet import FONT

LAB_INK = LabInk(FONT, INK, BRICK, NIGHT, SAND, TIMBER, FOAM, MIST, NIGHT, SAND, SLATE)
CLOUDS = 7
RAIN_SPAN = 296
SPLASHES = 9
FLASH_FRAMES = 6
HOUSE_WIDTH, HOUSE_HEIGHT = 44, 30


def storm(clock: int, horizon: int, flash: int) -> None:
    pyxel.cls(NIGHT)
    for cloud in range(CLOUDS):
        x = (cloud * 61 + clock // 3) % (pyxel.width + 80) - 40
        pyxel.dither(0.6)
        pyxel.elli(x - 30, 4 + cloud * 37 % 40, 70, 18, SLATE)
        pyxel.dither(1.0)
    if 0 <= clock - flash < FLASH_FRAMES:
        pyxel.dither(0.5 if (clock - flash) % 3 else 0.8)
        pyxel.rect(0, 0, pyxel.width, horizon, MIST)
        pyxel.dither(1.0)
        pyxel.line(150, 0, 140, 22, FOAM)
        pyxel.line(140, 22, 152, 34, FOAM)


def rain(clock: int, drops: int, bottom: int) -> None:
    for drop in range(drops):
        x = (drop * 53 + clock * 3) % RAIN_SPAN - 20
        y = (drop * 97 + clock * (9 + drop % 3)) % bottom
        pyxel.line(x, y, x - 2, y + 6 + drop % 3, MIST if drop % 4 else SPRAY)


def water(top: int, clock: int, splashes: int) -> None:
    pyxel.rect(0, top, pyxel.width, pyxel.height - top, DEEP)
    pyxel.line(0, top, pyxel.width, top, SPRAY)
    for y in range(top + 4, pyxel.height, 6):
        drift = (clock // 2 + y * 7) % 32
        for x in range(-drift, pyxel.width, 32):
            pyxel.line(x, y, x + 9, y, RIVER)
    for splash in range(splashes):
        phase = (clock + splash * 13) % 24
        x, y = (splash * 71 + (clock + splash * 13) // 24 * 37) % pyxel.width, top + 3 + splash * 11 % 30
        pyxel.ellib(x - phase // 3, y - phase // 8, phase // 3 * 2 + 1, phase // 4 + 1, SPRAY if phase < 12 else RIVER)


def bank(top: int, left: int, right: int) -> None:
    pyxel.rect(left, top, right - left, 6, MOSS)
    pyxel.rect(left, top + 6, right - left, pyxel.height - top - 6, FERN)
    for x in range(left, right, 12):
        pyxel.rect(x + 1, top + 6, 10, 5, STEEL)
        pyxel.line(x + 1, top + 6, x + 10, top + 6, MIST)


def lock_house(left: int, ground: int, lit: bool, clock: int) -> tuple[int, int]:
    top = ground - HOUSE_HEIGHT
    pyxel.rect(left + 30, top - 18, 7, 14, BRICK)
    draw_steam(left + 33, top - 20, clock, LAB_INK)
    pyxel.tri(left - 4, top, left + HOUSE_WIDTH + 3, top, left + HOUSE_WIDTH // 2, top - 16, SLATE)
    pyxel.line(left - 4, top, left + HOUSE_WIDTH // 2, top - 16, STEEL)
    pyxel.rect(left, top, HOUSE_WIDTH, HOUSE_HEIGHT, BRICK)
    for y in range(top + 4, ground, 6):
        pyxel.line(left, y, left + HOUSE_WIDTH - 1, y, TIMBER)
    pyxel.rect(left + 28, ground - 18, 10, 18, TIMBER)
    window = (left + 6, top + 8)
    pyxel.rect(window[0] - 1, window[1] - 1, 18, 14, INK)
    pyxel.rect(*window, 16, 12, SAND if lit else NIGHT)
    pyxel.line(window[0] + 8, window[1], window[0] + 8, window[1] + 11, TIMBER)
    return window


def gate(x: int, top: int, bottom: int, width: int) -> None:
    pyxel.rect(x, top, width, bottom - top, TIMBER)
    pyxel.rectb(x, top, width, bottom - top, INK)
    for y in range(top + 10, bottom - 4, 14):
        pyxel.line(x + 1, y, x + width - 2, y, INK)
    pyxel.line(x + 1, top + 2, x + width - 2, bottom - 3, INK)
    pyxel.rect(x - 2, top - 4, width + 4, 4, SLATE)
