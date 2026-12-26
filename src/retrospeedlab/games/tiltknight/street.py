import pyxel

from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.tiltknight.cast import CLOSE, HERO, STRUM, WALK, act, blit, bust, hearts, hero, notes
from retrospeedlab.games.tiltknight.draw import label
from retrospeedlab.games.tiltknight.palette import BROWN, GOLD
from retrospeedlab.games.tiltknight.scenery import (
    STREET_Y,
    mullions,
    night_sky,
    pane,
    roofs,
    shopfront,
    street,
)

SHOP_LEFT, SHOP_TOP = 64, 40
SILL_X, SILL_Y = 170, 132
LOW_WINDOW = (130, 70, 80, 58)
HIGH_WINDOW = (124, 58, 56, 40)
GRAB, HELD = 84, (14, -14)
WAVES = 70
APPEARS, SMILES = 96, 150


def front(window: tuple[int, int, int, int], glow: float) -> None:
    shopfront(SHOP_LEFT, SHOP_TOP, STREET_Y)
    pyxel.rect(SHOP_LEFT + 10, SHOP_TOP + 6, 50, 12, BROWN)
    label(SHOP_LEFT + 13, SHOP_TOP + 9, "BAKERY", GOLD, 1)
    pyxel.rect(228, 104, 22, STREET_Y - 104, BROWN)
    pyxel.circ(232, 140, 1, GOLD)
    pane(*window, glow)
    street(STREET_Y)


def lady(window: tuple[int, int, int, int], pose: str) -> None:
    x, y, width, height = window
    mullions(*window)
    pyxel.clip(x, y, width, height)
    bust(pose, x + width // 2, y + height + 8, 15, CLOSE)
    pyxel.clip()


PROMISE_MOVES = (
    hero(WALK, (-12, STREET_Y), (SILL_X, STREET_Y), (0, 60), 0),
    hero(("Sir Tatu",), (SILL_X, STREET_Y), (SILL_X, STREET_Y), (60, GRAB - 16), 0),
    hero(("Sir Tatu",), (SILL_X, STREET_Y), (SILL_X, STREET_Y), (GRAB - 16, GRAB + 16), 40),
    hero(("Sir Tatu",), (SILL_X, STREET_Y), (SILL_X, STREET_Y), (GRAB + 16, 255), 0),
)


def holding(moves: tuple[Move, ...], clock: int, name: str) -> None:
    for move in moves:
        if move.shown(clock):
            x, y = move.place(clock)
            blit(name, x + HELD[0], y + HELD[1], False, HERO)


def promise(clock: int) -> None:
    night_sky(0, STREET_Y, clock)
    roofs(STREET_Y, 3)
    front(LOW_WINDOW, 0.5)
    lady(LOW_WINDOW, "Mrs Puddick waves" if clock >= WAVES and clock // 16 % 2 else "Mrs Puddick")
    if clock < GRAB:
        blit("Crust", SILL_X + 10, SILL_Y, False, HERO)
    for move in PROMISE_MOVES:
        act(move, clock)
    if clock >= GRAB:
        holding(PROMISE_MOVES, clock, "Crust")
    hearts(SILL_X - 30, 150, clock - GRAB - 20, 3)


def serenade(clock: int) -> None:
    night_sky(0, STREET_Y, clock)
    roofs(STREET_Y, 3)
    front(HIGH_WINDOW, 0.3 if clock >= APPEARS else 0.0)
    if clock >= APPEARS:
        lady(HIGH_WINDOW, "Mrs Puddick" if clock >= SMILES else "Mrs Puddick wide awake")
    else:
        mullions(*HIGH_WINDOW)
    act(hero(STRUM, (110, STREET_Y), (110, STREET_Y), (0, 255), 0), clock)
    notes(122, 140, clock - 10, 22)
