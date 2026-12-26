import pyxel

from retrospeedlab.games.scarabogey.cast import sepia
from retrospeedlab.games.scarabogey.palette import BARK, CREAM, GOLD, INK, NIGHT, SAND, SOIL
from retrospeedlab.games.scarabogey.sheet import FONT
from retrospeedlab.games.shared.font import text_width, write

PHOTO_LEFT, PHOTO_TOP, PHOTO_WIDTH, PHOTO_HEIGHT, SETTLES = 58, 16, 140, 172, 24
LABEL = "SUMMER CUP"
MOTES = 12


def glint(x: int, y: int, size: int) -> None:
    reach = 2 + size * 2
    pyxel.line(x - reach, y, x + reach, y, CREAM)
    pyxel.line(x, y - reach, x, y + reach, CREAM)
    pyxel.pset(x, y, GOLD)


def held_photo(x: int, y: int) -> None:
    pyxel.rect(x, y, 18, 15, CREAM)
    pyxel.rect(x + 2, y + 2, 14, 11, SAND)
    sepia("Trophy", x + 9, y + 13, 1)


def photo(clock: int) -> None:
    pyxel.cls(BARK)
    for y in range(8, pyxel.height, 16):
        pyxel.line(0, y, pyxel.width, y + y % 3 - 1, SOIL)
    lift = max(0, SETTLES - clock)
    top = PHOTO_TOP - lift * lift // 3
    pyxel.dither(0.5)
    pyxel.rect(PHOTO_LEFT + 5, top + 5, PHOTO_WIDTH, PHOTO_HEIGHT, INK)
    pyxel.dither(1.0)
    pyxel.rect(PHOTO_LEFT, top, PHOTO_WIDTH, PHOTO_HEIGHT, CREAM)
    inner = (PHOTO_LEFT + 6, top + 6, PHOTO_WIDTH - 12, PHOTO_HEIGHT - 40)
    pyxel.rect(*inner, CREAM)
    pyxel.rect(inner[0], inner[1] + inner[3] - 36, inner[2], 36, SAND)
    pyxel.rectb(*inner, BARK)
    pyxel.line(inner[0] + 102, inner[1] + 16, inner[0] + 102, inner[1] + 60, SOIL)
    pyxel.tri(inner[0] + 103, inner[1] + 16, inner[0] + 103, inner[1] + 26, inner[0] + 116, inner[1] + 21, BARK)
    sepia("Kessa", PHOTO_LEFT + 44, top + 118, 3)
    sepia("Trophy", PHOTO_LEFT + 98, top + 118, 3)
    for corner in ((inner[0], inner[1]), (inner[0] + inner[2] - 1, inner[1])):
        pyxel.tri(corner[0] - 4, corner[1] - 4, corner[0] + 4, corner[1] - 4, corner[0], corner[1] + 4, NIGHT)
    left = PHOTO_LEFT + (PHOTO_WIDTH - text_width(LABEL, 1)) // 2
    write(FONT, left, top + PHOTO_HEIGHT - 24, LABEL, SOIL, 1)
    for mote in range(MOTES):
        x = inner[0] + (mote * 41 + clock // 3) % inner[2]
        y = inner[1] + (mote * 29 + clock // 2) % inner[3]
        pyxel.pset(x, y, SAND)
    if clock % 40 < 16:
        glint(PHOTO_LEFT + 90, top + 76, clock % 40 // 8)
