import pyxel

from retrospeedlab.games.drumfort.backdrop import scatter
from retrospeedlab.games.drumfort.palette import (
    BRONZE,
    CREAM,
    GOLD,
    INK,
    IRON,
    LEAF,
    MAROON,
    MOSS,
    NIGHT,
    ORANGE,
    PLUM,
    RUST,
    STEEL,
)
from retrospeedlab.games.drumfort.sheet import FONT
from retrospeedlab.games.drumfort.stagehand import blit
from retrospeedlab.games.shared.lab import LabInk, draw_bricks

GROUND_Y = 170
WALL_INK = LabInk(FONT, INK, IRON, NIGHT, GOLD, STEEL, CREAM, STEEL, NIGHT, GOLD, BRONZE)
TUFTS = 24
CANOPY = ((0, -46, 26), (-22, -34, 18), (22, -34, 18), (-10, -60, 16), (14, -58, 15))
APPLES = ((-14, -44), (10, -52), (24, -32), (-26, -28), (2, -30), (-4, -62))
DAWN = (PLUM, MAROON, RUST, ORANGE)
FLIES = 7


def grass(top: int, light: int, dark: int) -> None:
    pyxel.rect(0, top, pyxel.width, pyxel.height - top, dark)
    pyxel.line(0, top, pyxel.width, top, light)
    for tuft in range(TUFTS):
        x, y = scatter(tuft, 5) % pyxel.width, top + 3 + scatter(tuft, 6) % 24
        pyxel.line(x, y, x - 1, y - 2, light)
        pyxel.line(x + 2, y, x + 3, y - 2, light)


def tree(x: int, clock: int) -> None:
    pyxel.rect(x - 5, GROUND_Y - 40, 10, 40, BRONZE)
    pyxel.line(x - 3, GROUND_Y - 38, x - 3, GROUND_Y - 2, MAROON)
    pyxel.tri(x - 9, GROUND_Y, x + 9, GROUND_Y, x, GROUND_Y - 8, BRONZE)
    for dx, dy, radius in CANOPY:
        pyxel.circ(x + dx, GROUND_Y + dy, radius, MOSS)
    for dx, dy, radius in CANOPY:
        pyxel.circ(x + dx - 3, GROUND_Y + dy - 3, radius - 6, LEAF)
    for index, (dx, dy) in enumerate(APPLES):
        sway = round(pyxel.sin(clock * 3 + index * 60))
        blit("Apple", x + dx + sway, GROUND_Y + dy, False, 1)


def wall(top: int, bottom: int) -> None:
    draw_bricks(WALL_INK, 0, top, pyxel.width, bottom)
    pyxel.rect(0, top - 4, pyxel.width, 5, STEEL)
    pyxel.line(0, top - 4, pyxel.width, top - 4, CREAM)


def nest(x: int, width: int) -> None:
    pyxel.elli(x - width // 2, GROUND_Y - 16, width, 18, MAROON)
    pyxel.elli(x - width // 2 + 4, GROUND_Y - 15, width - 8, 10, NIGHT)


def nest_rim(x: int, width: int) -> None:
    pyxel.elli(x - width // 2, GROUND_Y - 8, width, 12, BRONZE)
    for leaf in range(width // 6):
        lx = x - width // 2 + 3 + leaf * 6
        pyxel.line(lx, GROUND_Y - 4 - leaf % 3 * 2, lx + 5, GROUND_Y - 7 - leaf % 2 * 3, GOLD if leaf % 2 else ORANGE)


def bush(x: int, rustle: int) -> None:
    for index, (dx, dy, radius) in enumerate(((0, -14, 16), (-16, -8, 11), (16, -8, 12), (4, -26, 10))):
        shake = rustle * (index % 2 * 2 - 1)
        pyxel.circ(x + dx + shake, GROUND_Y + dy, radius, MOSS)
        pyxel.circ(x + dx + shake - 2, GROUND_Y + dy - 3, radius - 5, LEAF)


def dawn(rise: int) -> None:
    band = 34
    for index, colour in enumerate(DAWN):
        pyxel.rect(0, 40 + index * band, pyxel.width, band, colour)
    pyxel.dither(0.5)
    for index, colour in enumerate(DAWN[1:]):
        pyxel.rect(0, 40 + (index + 1) * band - 4, pyxel.width, 4, colour)
    pyxel.dither(1.0)
    pyxel.circ(186, GROUND_Y + 6 - rise, 14, GOLD)
    pyxel.circ(186, GROUND_Y + 6 - rise, 11, CREAM)


def fireflies(clock: int) -> None:
    for fly in range(FLIES):
        if (clock // 6 + fly * 5) % 11 < 7:
            x = scatter(fly, 8) % pyxel.width + round(pyxel.sin(clock * 2 + fly * 50) * 6)
            y = 70 + scatter(fly, 9) % 80 + round(pyxel.cos(clock * 3 + fly * 40) * 4)
            pyxel.pset(x, y, GOLD)
            pyxel.pset(x + 1, y, PLUM)
