from dataclasses import replace

import pyxel

from retrospeedlab.games.embercairn.draw import glow
from retrospeedlab.games.embercairn.palette import (
    BONE,
    CLAY,
    DUSK,
    EMBER,
    FLAME,
    FROST,
    HEATH,
    INK,
    MIST,
    NIGHT,
    PEAT,
    SLATE,
)
from retrospeedlab.games.embercairn.sheet import FONT
from retrospeedlab.games.shared.lab import LabInk

LAB_INK = LabInk(FONT, INK, PEAT, DUSK, FLAME, CLAY, BONE, MIST, NIGHT, FLAME, DUSK)
DAWN_INK = replace(LAB_INK, sky=HEATH)
TONGUES = 4


def fire(x: int, y: int, width: int, height: int, heat: float, clock: int) -> None:
    if heat <= 0:
        pyxel.rect(x, y, width, height, SLATE)
        for speck in range(0, width, 3):
            pyxel.pset(x + speck, y + height - 1 - speck % 2, DUSK)
        return
    pyxel.rect(x, y, width, height, EMBER)
    tongue = width // TONGUES
    for index in range(TONGUES):
        lick = round(((clock // 3 + index * 5) % 4 + 2) * height * heat / 6)
        pyxel.rect(x + index * tongue + 1, y + height - lick, tongue - 1, lick, FLAME)
    pyxel.rect(x, y + height - 2, width, 2, BONE if heat >= 1 else FLAME)


def steam(x: int, y: int, clock: int, size: int) -> None:
    for wisp in range(2):
        for step in range(6 * size):
            sway = round(pyxel.sin((clock + step * 12) * 6 + wisp * 140) * 2 * size)
            pyxel.pset(x + wisp * 4 * size + sway, y - step * 2 - (clock // 4 + wisp * 2) % 2, BONE)


def stove(x: int, floor: int, size: int, heat: float, clock: int, pipe_top: int) -> None:
    width, height = 40 * size, 32 * size
    top = floor - height - 4 * size
    if heat > 0:
        glow(x + width // 2, top + height // 2, round(30 * size * heat), EMBER, 0.14 * heat)
    pyxel.rect(x + width - 12 * size, pipe_top, 6 * size, top - pipe_top, SLATE)
    pyxel.rect(x + width - 11 * size, pipe_top, size, top - pipe_top, MIST)
    for leg in (x + 2 * size, x + width - 6 * size):
        pyxel.rect(leg, floor - 4 * size, 4 * size, 4 * size, INK)
    pyxel.rect(x, top, width, height, DUSK)
    pyxel.rectb(x, top, width, height, INK)
    pyxel.rect(x - 2 * size, top - 3 * size, width + 4 * size, 4 * size, SLATE)
    pyxel.line(x - 2 * size, top - 3 * size, x + width + 2 * size - 1, top - 3 * size, MIST)
    door_x, door_y, door_width, door_height = x + 6 * size, top + 6 * size, 22 * size, 16 * size
    pyxel.rect(door_x, door_y, door_width, door_height, INK)
    fire(door_x + 2 * size, door_y + 2 * size, door_width - 4 * size, door_height - 4 * size, heat, clock)
    for bar in range(door_x + 5 * size, door_x + door_width - 2 * size, 5 * size):
        pyxel.rect(bar, door_y + 2 * size, size, door_height - 4 * size, INK)
    pyxel.rect(x + width - 8 * size, top + 10 * size, 3 * size, 6 * size, CLAY)
    pyxel.rect(door_x, top + height - 6 * size, door_width, 3 * size, INK)
    pot(x + 4 * size, top - 3 * size, size, heat, clock)
    if heat <= 0:
        for speck in range(0, width, 7 * size):
            pyxel.pset(x + speck + 3, top - 3 * size + 1, FROST)


def pot(x: int, base: int, size: int, heat: float, clock: int) -> None:
    pyxel.rect(x, base - 9 * size, 18 * size, 9 * size, INK)
    pyxel.rect(x + size, base - 8 * size, 16 * size, 7 * size, SLATE)
    pyxel.line(x - 2 * size, base - 8 * size, x + 18 * size + 1, base - 8 * size, MIST)
    pyxel.rect(x - 3 * size, base - 6 * size, 3 * size, size, INK)
    if heat >= 1:
        steam(x + 6 * size, base - 10 * size, clock, size)
