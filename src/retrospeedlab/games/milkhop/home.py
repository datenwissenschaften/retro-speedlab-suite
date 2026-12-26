import pyxel

from retrospeedlab.games.milkhop.cast import blit
from retrospeedlab.games.milkhop.palette import (
    BRICK,
    CANAL,
    INK,
    MILK,
    MUSTARD,
    NIGHT,
    PLANK,
    RIPPLE,
    ROOF,
    ROSE,
    WOOD,
)
from retrospeedlab.games.milkhop.sheet import FONT
from retrospeedlab.games.shared.font import text_width, write

WAINSCOT, FLOOR = 136, 176
WINDOW_LEFT, WINDOW_TOP, WINDOW_WIDTH, WINDOW_HEIGHT = 18, 48, 44, 52
NIGHT_SKY, DAWN_SKY, MORNING_SKY = (NIGHT, NIGHT, CANAL), (NIGHT, CANAL, ROSE), (CANAL, RIPPLE, RIPPLE)
PLAQUE_X, PLAQUE_Y = 82, 56


def wall() -> None:
    pyxel.cls(ROOF)
    for x in range(6, pyxel.width, 14):
        pyxel.rect(x, 0, 3, WAINSCOT, BRICK)
    pyxel.rect(0, WAINSCOT, pyxel.width, FLOOR - WAINSCOT, WOOD)
    pyxel.line(0, WAINSCOT, pyxel.width, WAINSCOT, PLANK)
    pyxel.rect(0, FLOOR, pyxel.width, pyxel.height - FLOOR, PLANK)
    for y in range(FLOOR + 8, pyxel.height, 8):
        pyxel.line(0, y, pyxel.width, y, WOOD)


def window(sky: tuple[int, int, int], clock: int) -> None:
    pyxel.rect(WINDOW_LEFT - 4, WINDOW_TOP - 4, WINDOW_WIDTH + 8, WINDOW_HEIGHT + 8, WOOD)
    band = WINDOW_HEIGHT // 3
    for index, color in enumerate(sky):
        pyxel.rect(WINDOW_LEFT, WINDOW_TOP + index * band, WINDOW_WIDTH, band + 1, color)
    for x, rise in ((0, 10), (10, 16), (24, 8), (32, 14)):
        pyxel.rect(WINDOW_LEFT + x, WINDOW_TOP + WINDOW_HEIGHT - rise, 10, rise, INK)
    if sky != NIGHT_SKY:
        pyxel.circ(WINDOW_LEFT + 30, WINDOW_TOP + WINDOW_HEIGHT - 18 - clock // 40, 5, MUSTARD)
    pyxel.rect(WINDOW_LEFT + WINDOW_WIDTH // 2 - 1, WINDOW_TOP, 3, WINDOW_HEIGHT, WOOD)
    pyxel.rect(WINDOW_LEFT, WINDOW_TOP + WINDOW_HEIGHT // 2 - 1, WINDOW_WIDTH, 3, WOOD)
    for side in (WINDOW_LEFT - 10, WINDOW_LEFT + WINDOW_WIDTH + 2):
        pyxel.rect(side, WINDOW_TOP - 8, 8, WINDOW_HEIGHT + 14, ROSE)
        pyxel.line(side + 2, WINDOW_TOP - 8, side + 2, WINDOW_TOP + WINDOW_HEIGHT + 5, MILK)


def plaque() -> None:
    label = "30 YEARS"
    width = text_width(label, 1) + 10
    pyxel.rect(PLAQUE_X, PLAQUE_Y, width, 26, WOOD)
    pyxel.rect(PLAQUE_X + 2, PLAQUE_Y + 2, width - 4, 22, MUSTARD)
    blit("Bottle", PLAQUE_X + width // 2, PLAQUE_Y + 14, False, 1)
    write(FONT, PLAQUE_X + 5, PLAQUE_Y + 16, label, INK, 1)
