import pyxel

from retrospeedlab.games.blinkwisp.cast import blit
from retrospeedlab.games.blinkwisp.palette import (
    BONE,
    BROWN,
    CYAN,
    DUSK,
    GOLD,
    INK,
    MIST,
    NIGHT,
    ORANGE,
    PLUM,
    ROSE,
    STONE,
    TEAL,
)

PLANK = 8
CURTAIN = 14
ROOM_FLOOR = 176
BED_LEFT, BED_RIGHT, MATTRESS_TOP = 40, 156, 150
PILLOW_X = 66
STAR_DOTS = ((8, 4), (22, 9), (36, 3), (50, 10), (64, 5))


def wall(left: int, top: int, right: int, bottom: int) -> None:
    pyxel.rect(left, top, right - left, bottom - top, BROWN)
    for y in range(top + PLANK, bottom, PLANK):
        pyxel.line(left, y, right - 1, y, INK)
        for x in range(left + y * 5 % 40, right, 40):
            pyxel.pset(x, y - 3, ORANGE)


def window(left: int, top: int, size: tuple[int, int], inside: int) -> None:
    width, height = size
    pyxel.rect(left - 5, top - 5, width + 10, height + 10, STONE)
    pyxel.rectb(left - 5, top - 5, width + 10, height + 10, INK)
    pyxel.line(left - 4, top - 4, left + width + 3, top - 4, MIST)
    pyxel.rect(left, top, width, height, inside)


def curtains(left: int, top: int, size: tuple[int, int]) -> None:
    width, height = size
    for x in (left, left + width - CURTAIN):
        pyxel.rect(x, top, CURTAIN, height, ROSE)
        for fold in (x + 4, x + 9):
            pyxel.line(fold, top, fold, top + height - 1, PLUM)
    pyxel.rect(left - 4, top - 3, width + 8, 3, GOLD)


def sill(left: int, top: int, width: int) -> None:
    pyxel.rect(left - 9, top, width + 18, 6, BONE)
    pyxel.line(left - 9, top + 5, left + width + 8, top + 5, STONE)


def arms(x: int, top: int) -> None:
    for side in (x - 27, x + 1):
        pyxel.elli(side, top - 10, 26, 11, INK)
        pyxel.elli(side + 1, top - 9, 24, 9, TEAL)
        pyxel.line(side + 4, top - 6, side + 20, top - 6, CYAN)
    clutch(x, top - 10)


def clutch(x: int, top: int) -> None:
    for left in (x - 11, x + 3):
        pyxel.rect(left, top - 2, 8, 6, INK)
        pyxel.rect(left + 1, top - 1, 6, 4, BONE)
        pyxel.line(left + 3, top - 1, left + 3, top + 2, STONE)


def leaning(face: str, x: int, top: int, bob: int) -> None:
    blit(face, x, top + bob, False, 3)
    arms(x, top)


def bedroom(lamp: int) -> None:
    pyxel.cls(INK)
    pyxel.rect(0, 0, pyxel.width, ROOM_FLOOR, DUSK)
    for y in range(12, ROOM_FLOOR - 20, 24):
        for x in range(y % 48 // 2, pyxel.width, 24):
            pyxel.pset(x, y, PLUM)
    window(186, 46, (50, 56), NIGHT)
    pyxel.clip(186, 46, 50, 56)
    for x, y in STAR_DOTS:
        pyxel.pset(186 + x * 3 // 4, 48 + y * 2, MIST)
    pyxel.elli(176, 88, 80, 40, INK)
    pyxel.rect(218, 72, 7, 18, STONE)
    pyxel.rect(217, 66, 9, 6, lamp)
    pyxel.dither(0.3)
    pyxel.circ(221, 69, 9, lamp)
    pyxel.dither(1.0)
    pyxel.clip()
    pyxel.rect(0, ROOM_FLOOR, pyxel.width, 200 - ROOM_FLOOR, BROWN)
    for y in range(ROOM_FLOOR + 8, 200, 8):
        pyxel.line(0, y, pyxel.width, y, INK)
    pyxel.rect(BED_LEFT - 6, 116, 8, ROOM_FLOOR - 116, BROWN)
    pyxel.rect(BED_RIGHT, 136, 6, ROOM_FLOOR - 136, BROWN)
    pyxel.rect(BED_LEFT, MATTRESS_TOP, BED_RIGHT - BED_LEFT, 12, BONE)
    pyxel.rect(BED_LEFT, MATTRESS_TOP + 12, BED_RIGHT - BED_LEFT, 4, STONE)
    pyxel.elli(BED_LEFT + 6, 138, 40, 16, BONE)
    pyxel.rect(8, 146, 26, 4, BROWN)
    pyxel.rect(12, 150, 4, ROOM_FLOOR - 150, BROWN)
    pyxel.rect(26, 150, 4, ROOM_FLOOR - 150, BROWN)


def blanket(left: int, top: int, right: int, bottom: int) -> None:
    pyxel.rect(left, top, right - left, bottom - top, TEAL)
    pyxel.line(left, top, right - 1, top, BONE)
    pyxel.line(left, top + 1, right - 1, top + 1, CYAN)
    for x, y in STAR_DOTS:
        if left + x < right and top + y < bottom:
            pyxel.pset(left + x + 4, top + y + 2, GOLD)
