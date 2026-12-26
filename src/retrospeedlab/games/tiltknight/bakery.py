import pyxel

from retrospeedlab.games.shared.lab import draw_bricks, draw_stars
from retrospeedlab.games.tiltknight.cast import CLOSE, blit
from retrospeedlab.games.tiltknight.draw import label
from retrospeedlab.games.tiltknight.palette import BROWN, GOLD, INK, MIST, NIGHT, ORANGE, SLATE, STONE, TAN, WHITE
from retrospeedlab.games.tiltknight.scenery import BAKERY_INK, LAB_INK
from retrospeedlab.games.tiltknight.tyrant import rings

TABLE_TOP, TABLE_LEFT, TABLE_RIGHT = 150, 64, 192
KNEAD = 12
YAWN_FROM, YAWN_TO = 96, 132
BONGS = (30, 160)
CLOCK_X, CLOCK_Y = 128, 40


def wall_clock(x: int, y: int) -> None:
    pyxel.circ(x, y, 11, BROWN)
    pyxel.circ(x, y, 9, WHITE)
    pyxel.line(x, y, x, y - 7, INK)
    pyxel.line(x, y, x + 5, y + 3, INK)
    pyxel.pset(x, y, BROWN)


def oven(clock: int) -> None:
    pyxel.circ(222, 120, 40, BROWN)
    pyxel.rect(182, 120, 80, 80, BROWN)
    pyxel.circ(222, 132, 18, INK)
    pyxel.rect(204, 132, 37, 20, INK)
    for flame in range(4):
        height = 10 + (clock // 4 + flame * 3) % 7
        pyxel.tri(208 + flame * 9, 152, 216 + flame * 9, 152, 212 + flame * 9, 152 - height, (ORANGE, GOLD)[flame % 2])
    pyxel.rect(198, 152, 48, 4, TAN)


def kitchen(clock: int) -> None:
    pyxel.cls(INK)
    draw_bricks(BAKERY_INK, 0, 0, pyxel.width, TABLE_TOP)
    pyxel.rect(0, TABLE_TOP, pyxel.width, 200 - TABLE_TOP, SLATE)
    for row, y in enumerate(range(TABLE_TOP, 200, 10)):
        for x in range(row % 2 * 10, pyxel.width, 20):
            pyxel.rect(x, y, 10, 10, STONE)
    pyxel.rect(10, 30, 46, 40, BROWN)
    pyxel.rect(13, 33, 40, 34, NIGHT)
    draw_stars(LAB_INK, 13, 33, 40, 34, clock)
    pyxel.rect(31, 33, 3, 34, BROWN)
    for x in (14, 26, 38):
        blit("Loaf", x + 4, 96, False, 1)
    pyxel.rect(8, 96, 52, 3, TAN)
    wall_clock(CLOCK_X, CLOCK_Y)
    oven(clock)
    for bong in BONGS:
        rings(33, 50, clock - bong)


def table(lump: int) -> None:
    pyxel.rect(TABLE_LEFT, TABLE_TOP + 4, TABLE_RIGHT - TABLE_LEFT, 200 - TABLE_TOP, BROWN)
    for plank in range(TABLE_LEFT + 16, TABLE_RIGHT, 16):
        pyxel.line(plank, TABLE_TOP + 8, plank, 199, INK)
    pyxel.rect(TABLE_LEFT - 4, TABLE_TOP, TABLE_RIGHT - TABLE_LEFT + 8, 5, TAN)
    pyxel.elli(100 - lump, TABLE_TOP - 12 + lump // 2, 56 + lump * 2, 14 - lump // 2, TAN)
    pyxel.elli(110 - lump, TABLE_TOP - 10 + lump // 2, 20, 4, WHITE)


def baking(clock: int) -> None:
    kitchen(clock)
    yawning = YAWN_FROM <= clock < YAWN_TO
    pressing = not yawning and clock // KNEAD % 2 == 1
    pose = "Mrs Puddick yawns" if yawning else "Mrs Puddick kneads" if pressing else "Mrs Puddick"
    blit(pose, 128, 163 - (3 if yawning else 0), False, CLOSE)
    table(4 if pressing else 0)
    if pressing:
        for puff in range(3):
            pyxel.pset(100 + puff * 14 + clock % 5, TABLE_TOP - 14 - clock % KNEAD, WHITE)
    if yawning:
        label(156 + (clock - YAWN_FROM) // 6, 104 - (clock - YAWN_FROM) // 3, "Z", MIST, 1 + clock // 20 % 2)
