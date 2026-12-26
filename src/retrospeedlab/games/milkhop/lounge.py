import pyxel

from retrospeedlab.games.milkhop.cast import CLOSE, blit, clock_face
from retrospeedlab.games.milkhop.home import (
    FLOOR,
    plaque,
    wall,
    window,
)
from retrospeedlab.games.milkhop.palette import (
    GRASS,
    INK,
    LEAF,
    MILK,
    MUSTARD,
    PLANK,
    ROSE,
    WOOD,
)

CLOCK_SPOT, CLOCK_INK = (232, 58), (MILK, WOOD, INK)


DOOR_LEFT, DOOR_TOP = 214, 82


SOFA_LEFT, SOFA_RIGHT, SEAT_Y = 66, 176, 148


DAD_SPOT = (112, 172)


STOOL = (118, 164, 30)


def door(open_: bool) -> None:
    pyxel.rect(DOOR_LEFT - 3, DOOR_TOP - 3, 40, FLOOR - DOOR_TOP + 3, INK)
    pyxel.rect(DOOR_LEFT, DOOR_TOP, 34, FLOOR - DOOR_TOP, INK if open_ else WOOD)
    if not open_:
        pyxel.rectb(DOOR_LEFT + 5, DOOR_TOP + 8, 24, 30, PLANK)
        pyxel.rectb(DOOR_LEFT + 5, DOOR_TOP + 46, 24, 40, PLANK)
        pyxel.circ(DOOR_LEFT + 6, DOOR_TOP + 50, 2, MUSTARD)


def sofa() -> None:
    pyxel.rect(SOFA_LEFT, 104, SOFA_RIGHT - SOFA_LEFT, SEAT_Y - 104, GRASS)
    for x in range(SOFA_LEFT + 10, SOFA_RIGHT - 6, 22):
        pyxel.circ(x, 120, 1, LEAF)
    pyxel.rect(SOFA_LEFT, SEAT_Y, SOFA_RIGHT - SOFA_LEFT, 18, LEAF)
    pyxel.line(SOFA_LEFT, SEAT_Y, SOFA_RIGHT - 1, SEAT_Y, MILK)
    for arm in (SOFA_LEFT - 8, SOFA_RIGHT - 4):
        pyxel.rect(arm, 126, 12, 44, GRASS)
        pyxel.circ(arm + 6, 126, 6, GRASS)
    for leg in (SOFA_LEFT - 6, SOFA_RIGHT + 2):
        pyxel.rect(leg, 170, 4, FLOOR - 170, INK)


def stool() -> None:
    x, top, width = STOOL
    pyxel.rect(x, top, width, 6, ROSE)
    pyxel.line(x, top, x + width - 1, top, MILK)
    for leg in (x + 2, x + width - 4):
        pyxel.rect(leg, top + 6, 2, FLOOR - top - 6, WOOD)


def parlour(sky: tuple[int, int, int], minutes: int, clock: int) -> None:
    wall()
    window(sky, clock)
    plaque()
    clock_face(*CLOCK_SPOT, 10, minutes, CLOCK_INK)
    sofa()
    stool()


def dad(name: str, lift: int) -> None:
    blit(name, DAD_SPOT[0], DAD_SPOT[1] - lift, False, CLOSE)
