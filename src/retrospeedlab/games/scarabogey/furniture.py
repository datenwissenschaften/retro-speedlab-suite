import pyxel

from retrospeedlab.games.scarabogey.greenhouse import ROOM_FLOOR
from retrospeedlab.games.scarabogey.palette import BARK, CREAM, INK, SAND, SKY, SOIL, STONE

DRESSER_LEFT, DRESSER_TOP, DRESSER_RIGHT = 124, 112, 216
DRAWER_TOP, DRAWER_HEIGHT, DRAWER_PULL = 126, 20, 10
SHELF_LEFT, SHELF_Y, SHELF_WIDTH = 150, 76, 72
SEAT_Y = 150
DOOR_LEFT, DOOR_TOP, DOOR_WIDTH = 226, 52, 30


def stool(x: int) -> None:
    pyxel.tri(x - 12, SEAT_Y, x + 12, SEAT_Y, x + 20, ROOM_FLOOR, BARK)
    pyxel.tri(x - 12, SEAT_Y, x - 20, ROOM_FLOOR, x + 20, ROOM_FLOOR, BARK)
    pyxel.rect(x - 22, ROOM_FLOOR - 6, 44, 6, BARK)
    pyxel.line(x - 22, ROOM_FLOOR - 6, x + 21, ROOM_FLOOR - 6, SAND)
    pyxel.line(x - 12, SEAT_Y, x + 11, SEAT_Y, SAND)
    pyxel.line(x - 6, SEAT_Y + 4, x - 12, ROOM_FLOOR - 8, SAND)


def dresser(opened: float, dusty: int) -> None:
    width = DRESSER_RIGHT - DRESSER_LEFT
    pyxel.rect(DRESSER_LEFT, DRESSER_TOP, width, ROOM_FLOOR - DRESSER_TOP, BARK)
    pyxel.rect(DRESSER_LEFT - 4, DRESSER_TOP - 4, width + 8, 5, SOIL)
    pyxel.line(DRESSER_LEFT - 4, DRESSER_TOP - 4, DRESSER_RIGHT + 3, DRESSER_TOP - 4, SAND)
    for dust in range(dusty):
        pyxel.pset(DRESSER_LEFT - 2 + dust * 37 % (width + 4), DRESSER_TOP - 5 - dust % 2, STONE)
    pyxel.rect(DRESSER_LEFT + 8, DRAWER_TOP + DRAWER_HEIGHT + 6, width - 16, 18, SOIL)
    pull = round(opened * DRAWER_PULL)
    if pull:
        pyxel.rect(DRESSER_LEFT + 8, DRAWER_TOP, width - 16, pull, INK)
    front = (DRESSER_LEFT + 8 - pull // 2, DRAWER_TOP + pull, width - 16 + pull, DRAWER_HEIGHT)
    pyxel.rect(*front, SOIL)
    pyxel.rectb(*front, INK)
    pyxel.circ(front[0] + front[2] // 2, front[1] + DRAWER_HEIGHT // 2, 2, SAND)


def shelf() -> None:
    pyxel.rect(SHELF_LEFT, SHELF_Y, SHELF_WIDTH, 4, BARK)
    pyxel.line(SHELF_LEFT, SHELF_Y, SHELF_LEFT + SHELF_WIDTH - 1, SHELF_Y, SAND)
    for bracket in (SHELF_LEFT + 6, SHELF_LEFT + SHELF_WIDTH - 8):
        pyxel.tri(bracket, SHELF_Y + 4, bracket + 3, SHELF_Y + 4, bracket, SHELF_Y + 12, BARK)
    cup = SHELF_LEFT + 22
    pyxel.circ(cup, SHELF_Y - 12, 6, STONE)
    pyxel.rect(cup - 6, SHELF_Y - 18, 13, 6, STONE)
    pyxel.rect(cup - 1, SHELF_Y - 6, 3, 4, STONE)
    pyxel.rect(cup - 4, SHELF_Y - 3, 9, 3, SOIL)
    pyxel.circb(cup - 8, SHELF_Y - 14, 3, STONE)
    pyxel.circb(cup + 8, SHELF_Y - 14, 3, STONE)
    pyxel.pset(cup - 3, SHELF_Y - 15, CREAM)


def glass_door(opened: bool, light: int) -> None:
    height = ROOM_FLOOR - DOOR_TOP
    pyxel.rect(DOOR_LEFT - 3, DOOR_TOP - 3, DOOR_WIDTH + 6, height + 3, SOIL)
    pyxel.rect(DOOR_LEFT, DOOR_TOP, DOOR_WIDTH, height, light if opened else SKY)
    if opened:
        pyxel.rect(DOOR_LEFT, DOOR_TOP, 4, height, BARK)
        pyxel.dither(0.3)
        pyxel.tri(DOOR_LEFT, ROOM_FLOOR, DOOR_LEFT + DOOR_WIDTH, ROOM_FLOOR, DOOR_LEFT - 60, pyxel.height, light)
        pyxel.dither(1.0)
        return
    pyxel.line(DOOR_LEFT, DOOR_TOP + height // 2, DOOR_LEFT + DOOR_WIDTH - 1, DOOR_TOP + height // 2, BARK)
    pyxel.line(DOOR_LEFT + 4, DOOR_TOP + 8, DOOR_LEFT + 14, DOOR_TOP + 3, CREAM)
    pyxel.circ(DOOR_LEFT + 5, DOOR_TOP + height // 2 + 8, 2, SAND)
