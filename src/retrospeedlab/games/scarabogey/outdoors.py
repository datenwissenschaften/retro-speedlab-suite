import pyxel

from retrospeedlab.games.scarabogey.palette import (
    CREAM,
    GOLD,
    GRASS,
    INK,
    LEAF,
    LIME,
    MOSS,
    RED,
    SAND,
    SKY,
)

HORIZON_Y, STRIPE = 112, 10
DAY, SUNSET = (SKY, SKY, SKY, CREAM), (SKY, SAND, GOLD, GOLD)
FLOWERS = 14


def garden(sky: tuple[int, ...], clock: int) -> None:
    band = HORIZON_Y // len(sky) + 1
    for index, color in enumerate(sky):
        pyxel.rect(0, index * band, pyxel.width, band, color)
    for cloud in range(2):
        x = (cloud * 140 + clock // 4) % (pyxel.width + 60) - 30
        pyxel.elli(x, 50 + cloud * 22, 40, 10, CREAM)
        pyxel.elli(x + 10, 46 + cloud * 22, 22, 8, CREAM)
    for x in range(-8, pyxel.width + 8, 12):
        pyxel.circ(x, HORIZON_Y - 2 - x * 7 % 5, 8, MOSS)
        pyxel.circ(x - 2, HORIZON_Y - 5 - x * 7 % 5, 3, LEAF)
    pyxel.rect(0, HORIZON_Y, pyxel.width, 8, MOSS)
    for row, y in enumerate(range(HORIZON_Y + 8, pyxel.height, STRIPE)):
        pyxel.rect(0, y, pyxel.width, STRIPE, GRASS if row % 2 else LEAF)
    for flower in range(FLOWERS):
        x, y = flower * 19 + 6, HORIZON_Y + 4 + flower * 5 % 7
        color = (CREAM, RED, GOLD)[flower % 3]
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            pyxel.pset(x + dx, y + dy, color)
        pyxel.pset(x, y, GOLD if color != GOLD else CREAM)


def sun(x: int, y: int) -> None:
    pyxel.dither(0.4)
    pyxel.circ(x, y, 16, CREAM)
    pyxel.dither(1.0)
    pyxel.circ(x, y, 10, CREAM)


def hedge(x: int, width: int, top: int, ground: int) -> None:
    pyxel.elli(x - 6, ground - 4, width + 12, 8, INK)
    pyxel.rect(x, top + 12, width, ground - top - 12, MOSS)
    pyxel.elli(x - 4, top, width + 8, 28, MOSS)
    for bump in range(x + 2, x + width, 9):
        pyxel.circ(bump, top + 6 + bump % 4, 4, LEAF)
        pyxel.pset(bump - 1, top + 4 + bump % 4, LIME)
    for row in range(top + 20, ground - 6, 9):
        for leaf in range(x + 3 + row % 2 * 4, x + width - 2, 8):
            pyxel.pset(leaf, row, LEAF)
            pyxel.pset(leaf + 1, row + 1, GRASS)


def speed_lines(x: int, y: int, clock: int) -> None:
    for line in range(3):
        reach = 16 + line * 6 + clock % 3 * 2
        pyxel.line(x - 22 - reach, y - 6 - line * 7, x - 22, y - 6 - line * 7, (CREAM, SAND)[line % 2])
