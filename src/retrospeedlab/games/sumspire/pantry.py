import pyxel

from retrospeedlab.games.shared.lab import draw_bricks, draw_stars
from retrospeedlab.games.sumspire.cast import LAB_INK, pile
from retrospeedlab.games.sumspire.palette import BLUE, BROWN, DUSK, GOLD, INK, MIST, NIGHT, STONE, WHITE

ROOM_FLOOR = 176
WINDOW_LEFT, WINDOW_TOP, WINDOW_WIDTH, WINDOW_HEIGHT = 18, 52, 44, 40
SHELVES = (88, 128)
SHELF_LEFT, SHELF_RIGHT = 76, 188
PILES = (116, 162)
PER_PILE = 9
STOCK = PER_PILE * len(PILES) * len(SHELVES)
JAR_X = 85
DOOR_LEFT, DOOR_TOP, DOOR_WIDTH = 204, 92, 40
TABLE_LEFT, TABLE_RIGHT, TABLE_TOP = 30, 82, 158
TABLE_MIDDLE = (TABLE_LEFT + TABLE_RIGHT) // 2
FROST_SPIKES = 9


def floorboards() -> None:
    pyxel.rect(0, ROOM_FLOOR, pyxel.width, pyxel.height - ROOM_FLOOR, BROWN)
    pyxel.line(0, ROOM_FLOOR, pyxel.width, ROOM_FLOOR, GOLD)
    for row, y in enumerate(range(ROOM_FLOOR + 8, pyxel.height, 8)):
        pyxel.line(0, y, pyxel.width, y, NIGHT)
        for x in range(row % 2 * 20, pyxel.width, 40):
            pyxel.line(x, y - 7, x, y - 1, NIGHT)


def sky(morning: bool, clock: int) -> None:
    pyxel.rect(WINDOW_LEFT, WINDOW_TOP, WINDOW_WIDTH, WINDOW_HEIGHT, BLUE if morning else NIGHT)
    if morning:
        pyxel.circ(WINDOW_LEFT + 12, WINDOW_TOP + 28, 7, GOLD)
        pyxel.circ(WINDOW_LEFT + 30 + clock // 20, WINDOW_TOP + 10, 4, WHITE)
        pyxel.circ(WINDOW_LEFT + 35 + clock // 20, WINDOW_TOP + 11, 3, WHITE)
        return
    draw_stars(LAB_INK, WINDOW_LEFT, WINDOW_TOP, WINDOW_WIDTH, WINDOW_HEIGHT // 2, clock)
    pyxel.circ(WINDOW_LEFT + 32, WINDOW_TOP + 11, 5, GOLD)
    pyxel.circ(WINDOW_LEFT + 35, WINDOW_TOP + 9, 4, NIGHT)


def window(morning: bool, frost: int, clock: int) -> None:
    pyxel.rect(WINDOW_LEFT - 4, WINDOW_TOP - 4, WINDOW_WIDTH + 8, WINDOW_HEIGHT + 8, BROWN)
    sky(morning, clock)
    for spike in range(min(frost, FROST_SPIKES)):
        x, sill = WINDOW_LEFT + spike * WINDOW_WIDTH // FROST_SPIKES, WINDOW_TOP + WINDOW_HEIGHT
        pyxel.tri(x, sill, x + 5, sill, x + 2, sill - 6 - spike % 3 * 4, WHITE)
    pyxel.rect(WINDOW_LEFT + WINDOW_WIDTH // 2 - 1, WINDOW_TOP, 3, WINDOW_HEIGHT, BROWN)
    pyxel.rect(WINDOW_LEFT, WINDOW_TOP + WINDOW_HEIGHT // 2 - 1, WINDOW_WIDTH, 3, BROWN)
    pyxel.rect(WINDOW_LEFT - 6, WINDOW_TOP + WINDOW_HEIGHT + 4, WINDOW_WIDTH + 12, 3, GOLD)


def jar(x: int, y: int, fill: int) -> None:
    pyxel.rect(x - 6, y - 16, 12, 16, NIGHT)
    pyxel.rect(x - 6, y - fill, 12, fill, GOLD)
    pyxel.rectb(x - 6, y - 16, 12, 16, MIST)
    pyxel.line(x - 4, y - 14, x - 4, y - 4, WHITE)
    pyxel.rect(x - 7, y - 19, 14, 4, BROWN)
    pyxel.line(x - 7, y - 19, x + 6, y - 19, GOLD)


def shelf(y: int) -> None:
    pyxel.rect(SHELF_LEFT, y, SHELF_RIGHT - SHELF_LEFT, 5, BROWN)
    pyxel.line(SHELF_LEFT, y, SHELF_RIGHT - 1, y, GOLD)
    for x in (SHELF_LEFT + 8, SHELF_RIGHT - 12):
        pyxel.tri(x, y + 5, x + 4, y + 5, x + 2, y + 13, BROWN)


def door(opened: int) -> None:
    pyxel.rect(DOOR_LEFT - 3, DOOR_TOP - 3, DOOR_WIDTH + 6, ROOM_FLOOR - DOOR_TOP + 3, INK)
    pyxel.rect(DOOR_LEFT, DOOR_TOP, DOOR_WIDTH, ROOM_FLOOR - DOOR_TOP, GOLD if opened else BROWN)
    left = DOOR_LEFT + opened
    pyxel.rect(left, DOOR_TOP, DOOR_WIDTH - opened, ROOM_FLOOR - DOOR_TOP, BROWN)
    for plank in range(left + 9, DOOR_LEFT + DOOR_WIDTH, 10):
        pyxel.line(plank, DOOR_TOP + 2, plank, ROOM_FLOOR - 2, NIGHT)
    pyxel.circ(left + 6, DOOR_TOP + 46, 2, GOLD)


def draw_pantry(stock: int, opened: int, frost: int, morning: bool, clock: int) -> None:
    pyxel.cls(INK)
    draw_bricks(LAB_INK, 0, 0, pyxel.width, ROOM_FLOOR)
    window(morning, frost, clock)
    door(opened)
    for index, y in enumerate(SHELVES):
        shelf(y)
        for column, x in enumerate(PILES):
            first = (index * len(PILES) + column) * PER_PILE
            pile(x, y + 1, max(0, min(PER_PILE, stock - first)), 2)
        jar(JAR_X, y, 14 * stock // STOCK)
    floorboards()


def glow(x: int, y: int, clock: int) -> None:
    pyxel.dither(0.25)
    pyxel.circ(x, y, 26 + clock // 9 % 2, GOLD)
    pyxel.dither(1.0)


def table() -> None:
    pyxel.rect(TABLE_LEFT, TABLE_TOP, TABLE_RIGHT - TABLE_LEFT, 4, BROWN)
    pyxel.line(TABLE_LEFT, TABLE_TOP, TABLE_RIGHT - 1, TABLE_TOP, GOLD)
    pyxel.rect(TABLE_LEFT + 2, TABLE_TOP + 4, TABLE_RIGHT - TABLE_LEFT - 4, 3, DUSK)
    for leg in (TABLE_LEFT + 4, TABLE_RIGHT - 7):
        pyxel.rect(leg, TABLE_TOP + 4, 3, ROOM_FLOOR - TABLE_TOP - 4, BROWN)
    pyxel.line(TABLE_LEFT + 2, TABLE_TOP + 7, TABLE_RIGHT - 3, TABLE_TOP + 7, STONE)
