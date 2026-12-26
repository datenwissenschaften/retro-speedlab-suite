import pyxel

from retrospeedlab.games.embercairn.draw import faded, solid
from retrospeedlab.games.embercairn.kitchen import steam, stove
from retrospeedlab.games.embercairn.palette import (
    BONE,
    CLAY,
    DUSK,
    EMBER,
    FLAME,
    HEATH,
    INK,
    MIST,
    PEAT,
    PLUM,
)

ROOM_FLOOR = 172
PLANK = 12
SHELF_Y = 58
JARS = ((168, 12, CLAY), (182, 9, BONE), (194, 14, EMBER), (210, 10, CLAY), (224, 12, MIST))
PANE_X, PANE_Y, PANE_WIDTH, PANE_HEIGHT = 112, 40, 40, 46
DAWN = (HEATH, PLUM, EMBER, FLAME)
TABLE_LEFT, TABLE_RIGHT, TABLE_TOP = 120, 252, 140
STOVE_X = 14
PUFF_TRIP = 60


def wall() -> None:
    pyxel.rect(0, 0, pyxel.width, ROOM_FLOOR, PEAT)
    for x in range(0, pyxel.width, PLANK):
        pyxel.line(x, 0, x, ROOM_FLOOR - 1, DUSK)
        pyxel.pset(x + 5, (x * 7) % ROOM_FLOOR, CLAY)
    pyxel.rect(0, ROOM_FLOOR, pyxel.width, pyxel.height - ROOM_FLOOR, CLAY)
    pyxel.line(0, ROOM_FLOOR, pyxel.width, ROOM_FLOOR, INK)
    for y in range(ROOM_FLOOR + 9, pyxel.height, 9):
        pyxel.line(0, y, pyxel.width, y, PEAT)


def pane() -> None:
    pyxel.rect(PANE_X - 3, PANE_Y - 3, PANE_WIDTH + 6, PANE_HEIGHT + 6, INK)
    band = PANE_HEIGHT // len(DAWN) + 1
    for index, color in enumerate(DAWN):
        pyxel.rect(PANE_X, PANE_Y + index * band, PANE_WIDTH, min(band, PANE_HEIGHT - index * band), color)
    pyxel.tri(PANE_X, PANE_Y + PANE_HEIGHT, PANE_X + 24, PANE_Y + 30, PANE_X + PANE_WIDTH, PANE_Y + PANE_HEIGHT, DUSK)
    pyxel.rect(PANE_X + PANE_WIDTH // 2 - 1, PANE_Y, 2, PANE_HEIGHT, INK)


def shelf() -> None:
    pyxel.rect(160, SHELF_Y, 80, 4, CLAY)
    pyxel.line(160, SHELF_Y + 4, 239, SHELF_Y + 4, INK)
    for x, height, color in JARS:
        pyxel.rect(x, SHELF_Y - height, 9, height, color)
        pyxel.rect(x + 1, SHELF_Y - height - 2, 7, 2, INK)
        pyxel.pset(x + 2, SHELF_Y - height + 2, BONE)


def table() -> None:
    pyxel.rect(TABLE_LEFT, TABLE_TOP, TABLE_RIGHT - TABLE_LEFT, 5, CLAY)
    pyxel.line(TABLE_LEFT, TABLE_TOP, TABLE_RIGHT - 1, TABLE_TOP, BONE)
    pyxel.rect(TABLE_LEFT + 2, TABLE_TOP + 5, TABLE_RIGHT - TABLE_LEFT - 4, ROOM_FLOOR - TABLE_TOP - 5, BONE)
    pyxel.line(TABLE_LEFT + 2, TABLE_TOP + 5, TABLE_RIGHT - 3, TABLE_TOP + 5, MIST)
    for x in range(TABLE_LEFT + 4, TABLE_RIGHT - 4, 8):
        pyxel.rect(x, ROOM_FLOOR - 8, 4, 4, EMBER)
        pyxel.rect(x + 4, ROOM_FLOOR - 4, 4, 4, EMBER)


def draw_hearthside(heat: float, clock: int) -> None:
    pyxel.cls(INK)
    wall()
    pane()
    shelf()
    stove(STOVE_X, ROOM_FLOOR, 2, heat, clock, 0)


def warming(x: int, y: int, clock: int) -> None:
    for puff in range(3):
        rise = (clock + puff * PUFF_TRIP // 3) % PUFF_TRIP
        faded(1 - rise / PUFF_TRIP)
        pyxel.circ(x - 12 + puff * 12, y - rise // 2, 2 + rise // 12, BONE)
    solid()


def bowl_steam(x: int, clock: int) -> None:
    steam(x - 4, TABLE_TOP - 10, clock, 1)
