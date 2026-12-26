import pyxel

from retrospeedlab.games.floeporter.cast import CLOSE, WIDE, blit, breath
from retrospeedlab.games.floeporter.coldstore import labelled
from retrospeedlab.games.floeporter.draw import sea
from retrospeedlab.games.floeporter.palette import FROST, ICE, NIGHT, RED, ROPE, SLATE, STONE, WHITE, WOOD
from retrospeedlab.games.floeporter.screens import sky
from retrospeedlab.games.floeporter.sheet import FONT
from retrospeedlab.games.shared.font import text_width, write

QUAY_Y = 168
BIG = 5
DROP_FROM, LANDS, STAMPED = -40, 44, 76
STAMP = "FRAGILE"
BOAT_SPEED = 3
POLE_LIFT, POLE_SET, PROMISE = 50, 80, 104
POLE_UP = ((134, QUAY_Y), (140, QUAY_Y - 70))
POLE_ON = ((64, QUAY_Y - 16), (172, QUAY_Y - 60))


def quay() -> None:
    pyxel.rect(0, QUAY_Y, pyxel.width, 32, STONE)
    pyxel.line(0, QUAY_Y, pyxel.width, QUAY_Y, FROST)
    for x in range(0, pyxel.width, 24):
        pyxel.rect(x + QUAY_Y // 8 % 12, QUAY_Y + 10, 20, 8, SLATE)


def boat(x: int, clock: int) -> None:
    pyxel.tri(x, 100, x + 40, 100, x + 34, 108, NIGHT)
    pyxel.rect(x + 12, 92, 14, 8, NIGHT)
    pyxel.rect(x + 18, 84, 4, 8, RED)
    for puff in range(3):
        rise = (clock + puff * 10) % 30
        pyxel.circ(x + 20 - rise // 2, 80 - rise // 2, 1 + rise // 10, FROST)


def last_boat(clock: int) -> None:
    sea(clock)
    sky(clock)
    boat(160 + clock // BOAT_SPEED, clock)
    quay()
    top = min(QUAY_Y, DROP_FROM + clock * (QUAY_Y - DROP_FROM) // LANDS)
    if clock < LANDS + 20:
        pyxel.line(128, 0, 128, top - 16 * BIG, ROPE)
    if LANDS <= clock < LANDS + 6:
        pyxel.camera(0, clock % 2 * 2)
    labelled(128, top, BIG, "12")
    if clock >= STAMPED:
        punch = max(0, STAMPED + 4 - clock)
        width = text_width(STAMP, 1) + 8
        pyxel.rect(128 - width // 2 - punch, QUAY_Y - 22 - punch, width + punch * 2, 11 + punch * 2, WHITE)
        write(FONT, 128 - width // 2 + 4, QUAY_Y - 20, STAMP, RED, 1)
    pyxel.camera()


def floes(clock: int) -> None:
    for floe in range(5):
        x = (floe * 61 + clock // 3) % 300 - 30
        y = 128 + floe % 3 * 12 + round(pyxel.sin(clock * 3 + floe * 50) * 2)
        pyxel.elli(x, y, 26 + floe % 2 * 10, 6, ICE)
        pyxel.line(x + 2, y, x + 20, y, WHITE)


def pole(clock: int) -> None:
    done = max(0, min(POLE_SET - POLE_LIFT, clock - POLE_LIFT))
    span = POLE_SET - POLE_LIFT
    (a, b), (c, d) = POLE_UP, POLE_ON
    start = (a[0] + (c[0] - a[0]) * done // span, a[1] + (c[1] - a[1]) * done // span)
    end = (b[0] + (d[0] - b[0]) * done // span, b[1] + (d[1] - b[1]) * done // span)
    pyxel.line(start[0], start[1] - 1, end[0], end[1] - 1, ROPE)
    pyxel.line(*start, *end, WOOD)
    pyxel.line(start[0], start[1] + 1, end[0], end[1] + 1, WOOD)
    pyxel.circb(end[0] + 2, end[1] - 3, 3, SLATE)


def shoulders(clock: int) -> None:
    sea(clock)
    sky(clock)
    floes(clock)
    quay()
    blit("Crate", 28, QUAY_Y, False, WIDE)
    labelled(60, QUAY_Y, WIDE, "12")
    blit("Crate", 44, QUAY_Y - 32, False, WIDE)
    name = "Ilka promise" if clock >= PROMISE else "Ilka cheer" if POLE_LIFT <= clock < POLE_SET else "Ilka front"
    blit(name, 104, QUAY_Y, False, CLOSE)
    pole(clock)
    breath(110, QUAY_Y - 36, clock)
