from dataclasses import replace

import pyxel

from retrospeedlab.games.milkhop.cast import (
    HERO,
    HOPPING,
    STANDING,
    act,
    blit,
    clock_face,
    glint,
    hops,
    still,
)
from retrospeedlab.games.milkhop.palette import BRICK, CANAL, COBBLE, INK, MILK, MUSTARD, NIGHT, ROOF, ROSE, WOOD
from retrospeedlab.games.milkhop.sheet import FONT
from retrospeedlab.games.shared.font import write
from retrospeedlab.games.shared.lab import DOOR_WIDTH, DOOR_X, DOOR_Y, FLOOR_Y, LabInk, draw_lab_room

ROOM = 21
LAB_INK = LabInk(FONT, INK, BRICK, NIGHT, MUSTARD, ROOF, MILK, COBBLE, NIGHT, MUSTARD, WOOD)
DAWN_INK = replace(LAB_INK, sky=CANAL)
STACKS = ((50, 3), (86, 2))
CRATE_HEIGHT = 10
WALL_CLOCK = (122, 54)
FIVE, CLOCK_INK = 355, (MILK, WOOD, INK)
DOOR_OPENS, OUT, IDLE = 14, 24, 84
STAND, CRATE_SPOT = 128, (160, FLOOR_Y)


def stacks(clock: int) -> None:
    for x, high in STACKS:
        for level in range(high):
            blit("Crate", x, FLOOR_Y - level * CRATE_HEIGHT * HERO, False, HERO)
    top = FLOOR_Y - STACKS[0][1] * CRATE_HEIGHT * HERO
    if clock % 50 < 8:
        glint(STACKS[0][0] - 10 + clock // 50 % 4 * 8, top + 4, 2 + clock % 50 // 3 % 2)


def room(ink: LabInk, minutes: int, clock: int) -> None:
    draw_lab_room(ROOM, ink, clock)
    clock_face(*WALL_CLOCK, 9, minutes, CLOCK_INK)
    chalkboard()
    stacks(clock)


DAIRY_MOVES = (
    *hops(HOPPING, (DOOR_X + DOOR_WIDTH // 2, 150, STAND), FLOOR_Y, OUT, 30, 16, HERO),
    *hops(STANDING, (STAND,) * 5, FLOOR_Y, IDLE, 26, 4, HERO),
    still(STANDING, (STAND, FLOOR_Y), (IDLE + 104, 255), HERO),
)


def dairy(clock: int) -> None:
    room(LAB_INK, FIVE, clock)
    if DOOR_OPENS <= clock < IDLE:
        pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, FLOOR_Y - DOOR_Y, INK)
    for move in DAIRY_MOVES:
        act(move, clock)


def chalkboard() -> None:
    pyxel.rect(DOOR_X - 2, 34, DOOR_WIDTH + 4, 22, WOOD)
    pyxel.rect(DOOR_X, 36, DOOR_WIDTH, 18, INK)
    write(FONT, DOOR_X + 6, 39, "MILK", MILK, 1)
    write(FONT, DOOR_X + 6, 46, "DAY", ROSE, 1)
