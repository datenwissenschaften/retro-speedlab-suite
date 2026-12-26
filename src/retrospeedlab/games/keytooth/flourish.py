import pyxel

from retrospeedlab.games.keytooth.palette import BONE, INK, MIST
from retrospeedlab.games.keytooth.sheet import FONT
from retrospeedlab.games.shared.font import write_shadowed

NOTE_RISE, NOTE_SWAY = 60, 6
FLAKES = 64


def snow(clock: int, top: int, bottom: int, color: int) -> None:
    for flake in range(FLAKES):
        fall = bottom - top
        x = (flake * 53 + round(pyxel.sin(clock * 3 + flake * 40) * 4)) % pyxel.width
        y = top + (flake * 37 + clock * (1 + flake % 3) // 2) % fall
        pyxel.pset(x, y, color)
        if flake % 3 == 0:
            pyxel.rect(x, y, 2, 2, color)


def heart(x: int, y: int, color: int) -> None:
    pyxel.circ(x - 2, y, 2, color)
    pyxel.circ(x + 2, y, 2, color)
    pyxel.tri(x - 4, y + 1, x + 4, y + 1, x, y + 5, color)


def hearts(x: int, y: int, since: int, color: int) -> None:
    for beat in range(3):
        rise = since - beat * 14
        if 0 < rise < 60:
            heart(x + round(pyxel.sin(rise * 8 + beat * 90) * 4), y - rise, color)


def note(x: int, y: int, color: int) -> None:
    pyxel.circ(x, y, 2, color)
    pyxel.line(x + 2, y, x + 2, y - 7, color)
    pyxel.line(x + 2, y - 7, x + 5, y - 5, color)


def notes(x: int, y: int, since: int, every: int, color: int) -> None:
    if since < 0:
        return
    for count in range(since // every + 1):
        rise = since - count * every
        if rise < NOTE_RISE:
            note(x + round(pyxel.sin(rise * 6 + count * 70) * NOTE_SWAY) + (count % 3 - 1) * 8, y - rise, color)


def sleepy(x: int, y: int, clock: int) -> None:
    for z in range(3):
        rise = (clock + z * 20) % 60
        write_shadowed(FONT, x + rise // 6 + z * 2, y - rise // 2, "Z", (BONE if rise < 40 else MIST, INK), 1)


def breath(x: int, y: int, clock: int, color: int) -> None:
    for puff in range(2):
        rise = (clock + puff * 30) % 60
        if rise < 36:
            pyxel.dither(1 - rise / 40)
            pyxel.circ(x - rise // 3, y - rise // 2, 1 + rise // 12, color)
    pyxel.dither(1.0)
