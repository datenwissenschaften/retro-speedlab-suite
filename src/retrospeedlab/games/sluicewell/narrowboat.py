import pyxel

from retrospeedlab.games.shared.font import write
from retrospeedlab.games.shared.lab import draw_steam
from retrospeedlab.games.sluicewell.canal import LAB_INK
from retrospeedlab.games.sluicewell.palette import (
    BRICK,
    FERN,
    FOAM,
    INK,
    MOSS,
    NIGHT,
    SAND,
    SLATE,
    TIMBER,
)
from retrospeedlab.games.sluicewell.sheet import FONT

LENGTH = 132
CABIN_LEFT, CABIN_WIDTH, CABIN_HEIGHT = 22, 86, 16
WINDOWS = (32, 52, 72, 92)
CHIMNEY_X = 100
STERN, ROOF = (10, -9), (64, -25)
LACE_EVERY = 3


def bob(clock: int) -> int:
    return round(pyxel.sin(clock * 4) * 1.5)


def rose(x: int, y: int) -> None:
    pyxel.circ(x, y, 3, BRICK)
    pyxel.circ(x, y, 1, SAND)
    pyxel.pset(x - 3, y + 3, MOSS)
    pyxel.pset(x + 3, y + 3, MOSS)


def lace(x: int, y: int, width: int) -> None:
    pyxel.rect(x, y, width, 3, FOAM)
    for scallop in range(x, x + width, LACE_EVERY):
        pyxel.pset(scallop + 1, y + 3, FOAM)


def narrowboat(left: int, waterline: int, lit: bool, clock: int) -> None:
    deck = waterline - 9
    cabin = deck - CABIN_HEIGHT
    pyxel.rect(left + CABIN_LEFT, cabin, CABIN_WIDTH, CABIN_HEIGHT, FERN)
    pyxel.rect(left + CABIN_LEFT - 2, cabin - 3, CABIN_WIDTH + 4, 3, SLATE)
    for window in WINDOWS:
        pyxel.rect(left + window - 1, cabin + 3, 10, 9, INK)
        pyxel.rect(left + window, cabin + 4, 8, 7, SAND if lit else NIGHT)
        lace(left + window, cabin + 4, 8)
    rose(left + CABIN_LEFT + 4, cabin + 8)
    chimney = left + CHIMNEY_X
    pyxel.rect(chimney, cabin - 11, 4, 8, INK)
    pyxel.rect(chimney - 1, cabin - 8, 6, 2, SAND)
    draw_steam(chimney + 2, cabin - 13, clock, LAB_INK)
    pyxel.rect(left, deck, LENGTH, 11, INK)
    pyxel.rect(left + 4, deck + 1, LENGTH - 10, 2, BRICK)
    pyxel.rect(left + 2, deck + 3, LENGTH - 8, 6, FERN)
    pyxel.tri(left + LENGTH - 6, deck, left + LENGTH + 8, deck - 2, left + LENGTH - 6, deck + 10, INK)
    pyxel.tri(left + LENGTH - 6, deck + 1, left + LENGTH + 5, deck, left + LENGTH - 6, deck + 8, FERN)
    write(FONT, left + 54, deck + 3, "DOT", SAND, 1)
    pyxel.line(left + 2, deck - 1, left - 8, deck - 10, TIMBER)


def deck_spot(left: int, waterline: int, place: tuple[int, int]) -> tuple[int, int]:
    return left + place[0], waterline + place[1]
