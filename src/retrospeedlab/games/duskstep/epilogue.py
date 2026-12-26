import pyxel

from retrospeedlab.games.duskstep.bandview import backdrop
from retrospeedlab.games.duskstep.cast import FLAPS, HERO, PROP, SHOES, SOCKS, STRIDE, blit, carried, leap, vesper
from retrospeedlab.games.duskstep.codes import MIDNIGHT
from retrospeedlab.games.duskstep.draw import tile
from retrospeedlab.games.duskstep.lodge import LAB_INK, ROOM
from retrospeedlab.games.duskstep.palette import CREAM, INK, NIGHT, STONE
from retrospeedlab.games.duskstep.tuning import TILE
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import (
    FRONT_DOOR_WIDTH,
    FRONT_DOOR_X,
    FRONT_DOOR_Y,
    FRONT_TOP,
    GABLE_X,
    QUAY_Y,
    ROOMS,
    draw_lab_front,
    front_pane,
)

ROOF_Y, SKY_LIFT = 148, 52
HOVER = (184, 104)
RUN_UP, CATCH, LANDED = 50, 80, 104
HELD = (0, -38)
DOOR_OPENS, LIGHT_ON, ALL_ON, LIGHT_EVERY = 84, 104, 120, 2
MAGPIE_ROOST = (GABLE_X + 30, FRONT_TOP - 1)

RUN = vesper(SOCKS, (-12, ROOF_Y), (110, ROOF_Y), (0, RUN_UP))
JUMP = leap((110, ROOF_Y), (176, ROOF_Y), (RUN_UP, LANDED), 56, HERO)
CHEER = Move(("Vesper striding", "Vesper socks jumping"), 12, (176, ROOF_Y), (176, ROOF_Y), LANDED, 180, 0, False, HERO)
CATCH_MOVES = (
    RUN,
    JUMP,
    Move(("Parcel",), STRIDE, (176, ROOF_Y - 52), (176, ROOF_Y - 52), CATCH, LANDED, 0, False, PROP),
    CHEER,
    carried(CHEER, "Parcel", HELD),
)


def thief_flees(clock: int) -> None:
    rise = max(0, clock - CATCH)
    x, y = HOVER[0] + rise * 2, HOVER[1] - rise + round(pyxel.sin(clock * 8) * 4)
    pyxel.pal(NIGHT, STONE)
    blit(FLAPS[clock // 5 % 2], x, y, False, HERO)
    pyxel.pal()
    if clock < CATCH:
        blit("Parcel", x + 4, y + 10, False, PROP)
    for feather in range(4 if CATCH <= clock < CATCH + 40 else 0):
        fall = (clock - CATCH) * (feather + 1) // 2
        pyxel.line(
            HOVER[0] - 8 + feather * 6, HOVER[1] - 20 + fall, HOVER[0] - 6 + feather * 6, HOVER[1] - 19 + fall, CREAM
        )


def catch(clock: int) -> None:
    pyxel.cls(NIGHT)
    pyxel.camera(0, -SKY_LIFT)
    backdrop(MIDNIGHT, clock, clock)
    pyxel.camera()
    for x in range(0, pyxel.width, TILE):
        tile("Rooftop", x, ROOF_Y, True)
        tile("Bricks", x, ROOF_Y + TILE, True)
    thief_flees(clock)


HOME_MOVES = (Move(SHOES, 6, (-8, QUAY_Y), (128, QUAY_Y), 0, DOOR_OPENS, 0, False, PROP),)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    for number in range(1, ROOMS):
        if clock >= ALL_ON + number * LIGHT_EVERY:
            front_pane(LAB_INK, number, True, clock)
    if DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)
    pyxel.pal(NIGHT, STONE)
    blit("Magpie singing" if clock // 10 % 2 and clock >= ALL_ON else "Magpie perched", *MAGPIE_ROOST, True, PROP)
    pyxel.pal()
