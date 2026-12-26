import pyxel

from retrospeedlab.games.scarabogey.palette import CREAM, RED

RISE, SWAY = 60, 5


def heart(x: int, y: int) -> None:
    pyxel.circ(x - 2, y, 2, RED)
    pyxel.circ(x + 2, y, 2, RED)
    pyxel.tri(x - 4, y + 1, x + 4, y + 1, x, y + 6, RED)
    pyxel.pset(x - 2, y - 1, CREAM)


def hearts(x: int, y: int, since: int, count: int) -> None:
    for beat in range(count):
        rise = since - beat * 14
        if 0 < rise < RISE:
            heart(x + round(pyxel.sin(rise * 8 + beat * 90) * SWAY), y - rise)


def note(x: int, y: int, color: int) -> None:
    pyxel.elli(x, y, 5, 4, color)
    pyxel.line(x + 4, y + 1, x + 4, y - 6, color)
    pyxel.line(x + 4, y - 6, x + 7, y - 4, color)


def notes(x: int, y: int, since: int, every: int, colors: tuple[int, int]) -> None:
    if since < 0:
        return
    for count in range(since // every + 1):
        rise = since - count * every
        if rise < RISE:
            wobble = round(pyxel.sin(rise * 9 + count * 70) * SWAY)
            note(x + wobble + (count % 3 - 1) * 8, y - rise, colors[count % 2])
