import pyxel

from retrospeedlab.games.fusehop.cast import CLOSE, act, blit, hearts, notes
from retrospeedlab.games.fusehop.cellar import (
    DARK_INK,
    LAB_INK,
    cage,
    cellar_wall,
    dust,
    perch,
    rattling,
    seed_bowl,
    shelf,
)
from retrospeedlab.games.fusehop.palette import CREAM, DEEP, INK, OCHRE, SHADOW, SKY, STONE, TEAL, TIMBER
from retrospeedlab.games.shared.cutscene import Move

BIRD = 4
CAGE_X, CAGE_BOTTOM, CAGE_SIZE = 128, 176, 72
PERCH = perch(CAGE_X, CAGE_BOTTOM, CAGE_SIZE)
BOWL = (CAGE_X - 18, CAGE_BOTTOM - 4)
SHELF_X, SHELF_Y = 180, 66
GRATE_X, GRATE_Y, GRATE_WIDTH, GRATE_HEIGHT = 20, 30, 48, 22
HIDES, OPENS_EYE, HOPS, LANDS = 50, 110, 110, 140
FINGER = (188, 160)


def grate(light: int) -> None:
    pyxel.rect(GRATE_X, GRATE_Y, GRATE_WIDTH, GRATE_HEIGHT, (DEEP, STONE, CREAM)[light])
    for bar in range(GRATE_X, GRATE_X + GRATE_WIDTH + 1, 8):
        pyxel.line(bar, GRATE_Y, bar, GRATE_Y + GRATE_HEIGHT, INK)
    pyxel.rectb(GRATE_X - 1, GRATE_Y - 1, GRATE_WIDTH + 2, GRATE_HEIGHT + 2, INK)


def beam(strength: float) -> None:
    pyxel.dither(strength)
    left, right = GRATE_X, GRATE_X + GRATE_WIDTH
    pyxel.tri(left, GRATE_Y + GRATE_HEIGHT, right, GRATE_Y + GRATE_HEIGHT, CAGE_X + 40, CAGE_BOTTOM, CREAM)
    pyxel.tri(left, GRATE_Y + GRATE_HEIGHT, CAGE_X - 30, CAGE_BOTTOM, CAGE_X + 40, CAGE_BOTTOM, CREAM)
    pyxel.dither(1.0)


def room_close(light: int, shaking: bool, clock: int) -> None:
    cellar_wall(LAB_INK if light else DARK_INK, 0)
    grate(light)
    shelf(SHELF_X, SHELF_Y, 2, shaking, clock)


def bird(name: str, clock: int) -> None:
    cage(CAGE_X, CAGE_BOTTOM, CAGE_SIZE, False)
    seed_bowl(*BOWL, 2)
    blit(name, PERCH[0], PERCH[1] + 2 + (clock // 40 % 2 if "hide" in name else 0), False, BIRD)


def song(clock: int) -> None:
    room_close(2, False, clock)
    beam(0.3)
    bird("Sunny sing" if clock // 8 % 2 else "Sunny", clock)
    notes(PERCH[0] + 20, PERCH[1] - 30, clock - 10, 16)


def shaking(clock: int) -> None:
    rattle = clock >= 30 and rattling(clock)
    if rattle:
        pyxel.camera(clock % 2 * 2 - 1, clock // 2 % 2)
    room_close(1, rattle, clock)
    bird("Sunny hide" if clock >= HIDES else "Sunny", clock)
    if rattle:
        dust(clock, 0)
    pyxel.camera()


def full_bowl(clock: int) -> None:
    room_close(1, False, clock)
    bird("Sunny hide", clock)
    x, bottom = CAGE_X, 196
    pyxel.elli(x - 38, bottom - 40, 76, 18, TIMBER)
    for seed in range(40):
        pyxel.pset(x - 30 + seed * 37 % 60, bottom - 37 + seed * 7 % 10, OCHRE if seed % 3 else CREAM)
    pyxel.tri(x - 46, bottom - 30, x + 46, bottom - 30, x + 30, bottom, CREAM)
    pyxel.tri(x - 46, bottom - 30, x - 30, bottom, x + 30, bottom, CREAM)
    pyxel.line(x - 46, bottom - 30, x + 46, bottom - 30, OCHRE)
    pyxel.line(x - 40, bottom - 20, x + 40, bottom - 20, SKY)


def candle(clock: int) -> None:
    room_close(0, False, clock)
    pyxel.dither(0.25 + 0.05 * (clock // 6 % 2))
    pyxel.circ(46, 150, 30, OCHRE)
    pyxel.dither(1.0)
    pyxel.rect(30, 156, 32, 28, TIMBER)
    pyxel.rect(43, 140, 6, 16, CREAM)
    pyxel.tri(43, 140, 48, 140, 46, 132 - clock // 6 % 2, OCHRE)
    bird("Sunny hide", clock // 3)


def sunrise(clock: int) -> None:
    light = 1 if clock < 40 else 2
    room_close(light, False, clock)
    beam(min(0.5, clock / 200))
    bird("Sunny peek" if clock >= OPENS_EYE and clock // 20 % 4 else "Sunny hide", clock)


SUNNY_HOP = Move(("Sunny sing",), 4, (PERCH[0], PERCH[1] + 2), FINGER, HOPS, LANDS, 40, False, BIRD)


def finger(clock: int) -> None:
    room_close(2, False, clock)
    beam(0.4)
    cage(CAGE_X, CAGE_BOTTOM, CAGE_SIZE, True)
    seed_bowl(*BOWL, 2)
    blit("Ottie sooty", 220, CAGE_BOTTOM + 8, True, CLOSE)
    pyxel.line(FINGER[0] + 8, FINGER[1] + 3, 206, 168, TEAL)
    pyxel.line(FINGER[0] + 8, FINGER[1] + 4, 206, 169, TEAL)
    pyxel.rect(FINGER[0] - 4, FINGER[1] + 1, 14, 4, CREAM)
    pyxel.rect(FINGER[0] - 4, FINGER[1] + 1, 14, 1, SHADOW)
    if clock < HOPS:
        blit("Sunny sing" if clock // 8 % 2 else "Sunny", PERCH[0], PERCH[1] + 2, False, BIRD)
        notes(PERCH[0] + 20, PERCH[1] - 30, clock - 6, 16)
    act(SUNNY_HOP, clock)
    if clock >= LANDS:
        blit("Sunny sing" if clock // 8 % 2 else "Sunny", *FINGER, False, BIRD)
        notes(FINGER[0], FINGER[1] - 34, clock - LANDS, 16)
        hearts(FINGER[0] + 10, FINGER[1] - 40, clock - LANDS - 20)
