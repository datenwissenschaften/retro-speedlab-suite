import pyxel

from retrospeedlab.games.windrung.palette import (
    BRICK,
    EARTH,
    GOLD,
    INK,
    MIST,
    NIGHT,
    SLATE,
    STEEL,
    STRAW,
)

CURTAIN_WIDTH, VALANCE = 34, 16
FOLD_EVERY = 6
HAIR = (EARTH, STRAW, INK, BRICK, GOLD, STEEL, MIST)
SEAT_PITCH = 26
ROWS_Y = (112, 146, 182)
EMPTY = (1, 4)
LIT = 0.35


def curtains(clock: int) -> None:
    sway = round(pyxel.sin(clock * 3) * 2)
    for left in (0, pyxel.width - CURTAIN_WIDTH):
        pyxel.rect(left, 0, CURTAIN_WIDTH, pyxel.height, BRICK)
        for x in range(left + 2, left + CURTAIN_WIDTH, FOLD_EVERY):
            pyxel.line(x + sway, VALANCE, x, pyxel.height, EARTH)
    pyxel.rect(0, 0, pyxel.width, VALANCE, BRICK)
    for x in range(0, pyxel.width, 8):
        pyxel.tri(x, VALANCE, x + 8, VALANCE, x + 4, VALANCE + 5, GOLD)


def spotlight(x: int, floor: int, spread: int, color: int) -> None:
    pyxel.dither(LIT)
    pyxel.tri(x - 8, 0, x + 8, 0, x - spread, floor, color)
    pyxel.tri(x + 8, 0, x + spread, floor, x - spread, floor, color)
    pyxel.elli(x - spread, floor - 6, spread * 2, 14, color)
    pyxel.dither(1.0)


def head(x: int, y: int, seat: int, clock: int) -> None:
    bob = 1 if (clock // 20 + seat) % 7 == 0 else 0
    pyxel.circ(x, y - 10 - bob, 7, HAIR[(seat + y // 9) % len(HAIR)])
    pyxel.rect(x - 6, y - 4, 13, 6, (SLATE, STEEL, EARTH)[seat % 3])


def chair(x: int, y: int) -> None:
    pyxel.rect(x - 10, y - 8, 21, 14, NIGHT)
    pyxel.rectb(x - 10, y - 8, 21, 14, SLATE)


def audience(y: int, clock: int, empty: int) -> None:
    for seat, x in enumerate(range(12, pyxel.width, SEAT_PITCH)):
        chair(x, y + 8)
        if seat != empty:
            head(x, y + 8, seat, clock)
