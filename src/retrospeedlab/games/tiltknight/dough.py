import pyxel

from retrospeedlab.games.shared.lab import draw_bricks
from retrospeedlab.games.tiltknight.bakery import wall_clock
from retrospeedlab.games.tiltknight.cast import bust
from retrospeedlab.games.tiltknight.draw import label
from retrospeedlab.games.tiltknight.palette import BROWN, GOLD, MIST, TAN, WHITE
from retrospeedlab.games.tiltknight.scenery import BAKERY_INK

SNAP, FACE_DOWN, TRAY_IN = 60, 112, 136
CLOSE_UP, FACE_Y, COUNTER_TOP = 6, 170, 150


def nod(clock: int) -> int:
    if clock < 30:
        return 0
    if clock < SNAP:
        return (clock - 30) // 2
    if clock < 80:
        return 0
    return min(40, clock - 80)


def tray(clock: int) -> None:
    slide = max(0, 90 - (clock - TRAY_IN) * 4)
    pyxel.rect(28 + slide, 166, 200, 10, MIST)
    pyxel.line(28 + slide, 166, 227 + slide, 166, WHITE)
    for bun in range(5):
        pyxel.elli(34 + slide + bun * 38, 158, 34, 9, TAN)
        pyxel.line(40 + slide + bun * 38, 160, 60 + slide + bun * 38, 160, GOLD)


def counter() -> None:
    pyxel.cls(BROWN)
    draw_bricks(BAKERY_INK, 0, 0, pyxel.width, COUNTER_TOP)
    pyxel.rect(0, COUNTER_TOP, pyxel.width, 5, TAN)
    wall_clock(220, 36)


def dough(clock: int) -> None:
    counter()
    if clock >= TRAY_IN:
        bust("Mrs Puddick dozes" if clock < TRAY_IN + 30 else "Mrs Puddick", 128, FACE_Y, 12, CLOSE_UP)
        for speck in range(7):
            pyxel.rect(108 + speck * 7, 122 + speck % 3 * 7, 2, 2, WHITE)
        tray(clock)
        return
    sink = nod(clock)
    bust("Mrs Puddick dozes" if sink else "Mrs Puddick", 128, FACE_Y + sink, 12, CLOSE_UP)
    pyxel.elli(36, 148, 184, 44, TAN)
    pyxel.elli(60, 154, 80, 12, WHITE)
    if SNAP <= clock < SNAP + 10:
        label(184, 96, "!", GOLD, 2)
    if clock >= FACE_DOWN:
        pyxel.dither(max(0.0, 1 - (clock - FACE_DOWN) / 24))
        for puff in range(6):
            pyxel.circ(78 + puff * 20, 150 - (clock - FACE_DOWN) - puff % 2 * 6, 6 + puff % 3 * 2, WHITE)
        pyxel.dither(1.0)
