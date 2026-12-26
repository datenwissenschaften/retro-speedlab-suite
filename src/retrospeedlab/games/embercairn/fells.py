import pyxel

from retrospeedlab.games.embercairn.draw import big_sprite, glow, recolor, solid_tile, sprite
from retrospeedlab.games.embercairn.kitchen import LAB_INK
from retrospeedlab.games.embercairn.palette import DUSK, EMBER, FLAME, FROST, INK, MIST, NIGHT, SLATE
from retrospeedlab.games.embercairn.themes import THEMES
from retrospeedlab.games.embercairn.tuning import TILE
from retrospeedlab.games.embercairn.winter import snow
from retrospeedlab.games.shared.lab import draw_stars

SEA_Y, QUAY_Y, QUAY_FLOOR = 116, 140, 200
POSTS = (40, 104, 168, 232)
LANTERN_Y = 120
MOON = (206, 34)
HILLS = ((-20, 60), (40, 44), (110, 70), (190, 50), (240, 64))
MOOR_Y = 128


def sky(horizon: int, clock: int) -> None:
    pyxel.cls(NIGHT)
    draw_stars(LAB_INK, 0, 0, pyxel.width, horizon - 30, clock)
    pyxel.circ(*MOON, 9, MIST)
    pyxel.circ(MOON[0] + 4, MOON[1] - 2, 8, NIGHT)
    for x, rise in HILLS:
        pyxel.tri(x - rise, horizon, x + rise, horizon, x, horizon - rise // 2, DUSK)


def lantern(x: int, lit: bool, clock: int) -> None:
    pyxel.rect(x - 1, LANTERN_Y + 8, 3, QUAY_Y + 24 - LANTERN_Y - 8, INK)
    if lit:
        glow(x, LANTERN_Y + 4, 18 + clock // 6 % 2, FLAME, 0.15)
    pyxel.rect(x - 4, LANTERN_Y, 9, 10, INK)
    pyxel.rect(x - 2, LANTERN_Y + 2, 5, 6, FLAME if lit else DUSK)
    pyxel.tri(x - 5, LANTERN_Y, x + 5, LANTERN_Y, x, LANTERN_Y - 5, INK)


def quay(lit: tuple[bool, ...], clock: int) -> None:
    sky(SEA_Y, clock)
    pyxel.rect(0, SEA_Y, pyxel.width, QUAY_Y - SEA_Y, DUSK)
    for y in range(SEA_Y + 3, QUAY_Y, 4):
        drift = (clock // 3 + y * 5) % 32
        for x in range(-drift, pyxel.width, 32):
            pyxel.line(x, y, x + 9, y, SLATE)
    for x, on in zip(POSTS, lit, strict=True):
        if on:
            for y in range(SEA_Y + 2, QUAY_Y, 3):
                wobble = round(pyxel.sin(clock * 6 + y * 25) * 2)
                pyxel.line(x - 3 + wobble, y, x + 3 + wobble, y, EMBER)
    pyxel.rect(0, QUAY_Y, pyxel.width, QUAY_FLOOR - QUAY_Y, SLATE)
    for row, y in enumerate(range(QUAY_Y + 8, QUAY_FLOOR, 10)):
        pyxel.line(0, y, pyxel.width, y, INK)
        for x in range(row % 2 * 12, pyxel.width, 24):
            pyxel.line(x, y - 9, x, y - 1, INK)
    pyxel.line(0, QUAY_Y, pyxel.width, QUAY_Y, FROST)
    for x in range(6, pyxel.width, 17):
        pyxel.pset(x, QUAY_Y + 3 + x % 5, FROST)
    for x, on in zip(POSTS, lit, strict=True):
        lantern(x, on, clock)
    snow(0, 0, pyxel.width, QUAY_FLOOR, clock, 40)


def moor(theme: int, clock: int) -> None:
    sky(MOOR_Y, clock)
    recolor(THEMES[theme].ground)
    for y in range(MOOR_Y, QUAY_FLOOR, TILE):
        for x in range(0, pyxel.width, TILE):
            solid_tile("Ground tufted" if (x // TILE * 7 + y) % 5 == 0 else "Ground", x, y)
    for x, y in ((20, MOOR_Y - 14), (222, MOOR_Y - 12)):
        sprite("Menhir", x, y, False)
    pyxel.pal()


def cairn(x: int, y: int, lit: bool, clock: int) -> None:
    if lit:
        glow(x, y - 10, 28 + clock // 8 % 3, EMBER, 0.1)
    big_sprite("Cairn" if lit else "Cold cairn", x - 16, y - 32, 2)
