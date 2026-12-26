import pyxel

from retrospeedlab.games.saltskid.cast import LAB_INK
from retrospeedlab.games.saltskid.palette import (
    CREAM,
    DUSK,
    GOLD,
    HAZE,
    INK,
    NIGHT,
    OCHRE,
    SALT,
    SKY,
    SLATE,
    UMBER,
)
from retrospeedlab.games.shared.lab import draw_stars

FLOOR, TABLE_TOP, TABLE_LEFT, TABLE_RIGHT = 176, 150, 60, 206
PANE_X, PANE_Y, PANE_SIZE = 30, 52, 52
LAMP_X, LAMP_Y = 222, 60
WHEEL_X, WHEEL_Y = 192, 124
NEEDLE_X = 144
HANGING = ((96, 30), (140, 26), (178, 34))
ROSA_SEAT = (112, 160)


def walls(clock: int, night: bool, glow: float) -> None:
    pyxel.cls(UMBER)
    for x in range(0, pyxel.width, 14):
        pyxel.line(x, 0, x, FLOOR, NIGHT)
    pyxel.rect(0, 0, pyxel.width, 14, NIGHT)
    pyxel.line(0, 14, pyxel.width, 14, OCHRE)
    for x, drop in HANGING:
        pyxel.tri(x, 14, x + 26, 14, x, 14 + drop, CREAM)
        pyxel.line(x, 14, x, 14 + drop, SLATE)
    pane(clock, night)
    lamp(clock, glow)
    pyxel.rect(0, FLOOR, pyxel.width, pyxel.height - FLOOR, DUSK)
    pyxel.line(0, FLOOR, pyxel.width, FLOOR, OCHRE)


def pane(clock: int, night: bool) -> None:
    pyxel.rect(PANE_X - 4, PANE_Y - 4, PANE_SIZE + 8, PANE_SIZE + 8, OCHRE)
    pyxel.rect(PANE_X, PANE_Y, PANE_SIZE, PANE_SIZE, NIGHT if night else SKY)
    if night:
        pyxel.circ(PANE_X + 38, PANE_Y + 12, 5, CREAM)
        pyxel.circ(PANE_X + 41, PANE_Y + 10, 4, NIGHT)
    else:
        drift = clock // 6 % (PANE_SIZE + 20)
        pyxel.elli(PANE_X + drift - 20, PANE_Y + 10, 18, 7, SALT)
    pyxel.rect(PANE_X, PANE_Y + 36, PANE_SIZE, PANE_SIZE - 36, DUSK if night else HAZE)
    for x in range(PANE_X + 4, PANE_X + PANE_SIZE, 10):
        pyxel.rect(x, PANE_Y + 30 + x % 7, 6, 8, NIGHT if night else SLATE)
    if night:
        for x in range(PANE_X + 6, PANE_X + PANE_SIZE, 10):
            pyxel.pset(x + 2, PANE_Y + 34 + x % 7, GOLD)
        draw_stars(LAB_INK, PANE_X, PANE_Y, PANE_SIZE, PANE_SIZE // 2, clock)
    pyxel.rect(PANE_X + PANE_SIZE // 2 - 1, PANE_Y, 3, PANE_SIZE, OCHRE)
    pyxel.rect(PANE_X, PANE_Y + PANE_SIZE // 2 - 1, PANE_SIZE, 3, OCHRE)


def lamp(clock: int, glow: float) -> None:
    pyxel.line(LAMP_X, 14, LAMP_X, LAMP_Y - 8, NIGHT)
    if glow:
        pyxel.dither(glow)
        pyxel.circ(LAMP_X, LAMP_Y, 26 + clock // 8 % 2, GOLD)
        pyxel.dither(1.0)
    pyxel.tri(LAMP_X - 9, LAMP_Y - 2, LAMP_X + 9, LAMP_Y - 2, LAMP_X, LAMP_Y - 10, NIGHT)
    pyxel.circ(LAMP_X, LAMP_Y + 1, 3, GOLD if glow else SLATE)


def table(clock: int, speed: int) -> None:
    pyxel.rect(TABLE_LEFT, TABLE_TOP, TABLE_RIGHT - TABLE_LEFT, 5, OCHRE)
    pyxel.line(TABLE_LEFT, TABLE_TOP, TABLE_RIGHT - 1, TABLE_TOP, CREAM)
    pyxel.rect(TABLE_LEFT + 2, TABLE_TOP + 5, TABLE_RIGHT - TABLE_LEFT - 4, FLOOR - TABLE_TOP - 5, UMBER)
    pyxel.rectb(TABLE_LEFT + 6, TABLE_TOP + 9, TABLE_RIGHT - TABLE_LEFT - 12, 12, NIGHT)
    for x in range(TABLE_LEFT + 4 - clock * speed // 4 % 12, TABLE_RIGHT - 8, 12):
        pyxel.rect(max(TABLE_LEFT, x), TABLE_TOP - 3, 8, 3, SALT)
        pyxel.pset(max(TABLE_LEFT, x) + 4, TABLE_TOP - 2, SKY)
    machine(clock, speed)


def machine(clock: int, speed: int) -> None:
    pyxel.rect(132, TABLE_TOP - 6, 66, 6, NIGHT)
    pyxel.rect(184, 108, 12, TABLE_TOP - 108, NIGHT)
    pyxel.rect(136, 106, 60, 10, NIGHT)
    pyxel.rect(138, 116, 10, 16, NIGHT)
    pyxel.line(140, 108, 192, 108, GOLD)
    pyxel.line(150, 112, 180, 112, GOLD)
    bob = 3 * (clock * speed // 6 % 2)
    pyxel.line(NEEDLE_X, 132, NEEDLE_X, 138 + bob, SALT)
    pyxel.circ(WHEEL_X + 8, WHEEL_Y, 9, SLATE)
    pyxel.circb(WHEEL_X + 8, WHEEL_Y, 9, INK)
    for spoke in range(0, 180, 60):
        turn = clock * speed * 3 + spoke
        dx, dy = pyxel.cos(turn) * 8, pyxel.sin(turn) * 8
        pyxel.line(WHEEL_X + 8 - dx, WHEEL_Y - dy, WHEEL_X + 8 + dx, WHEEL_Y + dy, INK)
