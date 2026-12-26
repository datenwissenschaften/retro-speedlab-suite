import pyxel

from retrospeedlab.games.scarabogey.palette import BARK, CREAM, GOLD, INK, LIME, RED, SAND, SOIL

HEAP_X, HEAP_LAYERS = 128, 6
CLUMPS = 14
FLIES = 4
STINKS = 6
STINK_TRIP = 70
# Scraps on the heap, placed as fractions of its width and height: x/16 of the half width, y/16 of the height.
SCRAPS = ((-9, 9), (6, 6), (-3, 12), (10, 12), (-12, 14), (2, 3), (4, 10))


def heap(top: int, half: int, ground: int, clock: int) -> None:
    height = ground - top
    for layer in range(HEAP_LAYERS):
        width = 2 * half - layer * 4 * half // 13
        middle = ground - layer * height // HEAP_LAYERS
        pyxel.elli(HEAP_X - width // 2, middle - height // HEAP_LAYERS, width, 2 * height // HEAP_LAYERS + 1, SOIL)
    for clump in range(CLUMPS):
        cx = HEAP_X - half * 3 // 4 + clump * half * 3 // 28
        cy = ground - (clump * 37 % 7 + 1) * height // 10
        if cy > top + abs(cx - HEAP_X) * height // half + 4:
            pyxel.circ(cx, cy, 3 + clump % 3, BARK)
    for index, (fx, fy) in enumerate(SCRAPS):
        scrap(index, HEAP_X + fx * half // 16, top + fy * height // 16)
    stink(top, half, clock)


def scrap(kind: int, x: int, y: int) -> None:
    if kind % 4 == 0:
        pyxel.line(x - 6, y, x, y - 4, GOLD)
        pyxel.line(x, y - 4, x + 5, y + 1, GOLD)
        pyxel.line(x - 6, y + 1, x, y - 3, GOLD)
    elif kind % 4 == 1:
        pyxel.circ(x, y, 3, RED)
        pyxel.rect(x + 1, y - 2, 2, 4, CREAM)
        pyxel.pset(x, y - 4, BARK)
    elif kind % 4 == 2:
        pyxel.tri(x - 4, y + 2, x + 4, y + 2, x, y - 3, CREAM)
        pyxel.pset(x, y + 1, SAND)
    else:
        pyxel.rect(x - 3, y - 2, 6, 5, SAND)
        pyxel.line(x, y - 2, x + 2, y - 7, CREAM)


def stink(top: int, half: int, clock: int) -> None:
    for wave in range(STINKS):
        rise = (clock + wave * STINK_TRIP // STINKS) % STINK_TRIP
        x = HEAP_X - half // 2 + wave * half // (STINKS - 1)
        pyxel.dither(1 - rise / STINK_TRIP)
        for step in range(8):
            wobble = round(pyxel.sin((rise + step * 6) * 12) * 3)
            pyxel.rect(x + wobble, top + 30 - rise - step * 3, 2, 2, LIME)
        pyxel.dither(1.0)


def flies(x: int, y: int, clock: int) -> None:
    for fly in range(FLIES):
        turn = clock * (6 + fly) + fly * 90
        fx, fy = x + pyxel.cos(turn) * (16 + fly * 5), y + pyxel.sin(turn * 2) * 7
        pyxel.rect(fx, fy, 3, 2, INK)
        flap = clock // 2 % 2
        pyxel.pset(fx, fy - 1 - flap, CREAM)
        pyxel.pset(fx + 2, fy - 1 - flap, CREAM)
