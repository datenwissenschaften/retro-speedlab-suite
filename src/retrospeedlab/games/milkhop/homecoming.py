import pyxel

from retrospeedlab.games.milkhop.cast import ONE, act, still
from retrospeedlab.games.milkhop.dairy import LAB_INK, ROOM
from retrospeedlab.games.milkhop.palette import INK
from retrospeedlab.games.milkhop.sheet import spot
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import (
    FRONT_DOOR_WIDTH,
    FRONT_DOOR_X,
    FRONT_DOOR_Y,
    QUAY_Y,
    draw_lab_front,
)

SIPS, SIPPED, INSIDE, LIGHT_ON = 70, 116, 140, 150


SIP_SPOT = (96, QUAY_Y)


DOORSTEP = (FRONT_DOOR_X + FRONT_DOOR_WIDTH // 2, QUAY_Y)


HOME_MOVES = (
    *(
        Move(("Mila capped hop",), 4, (x, QUAY_Y), (x + 26, QUAY_Y), step * 14, step * 14 + 14, 10, False, ONE)
        for step, x in enumerate(range(-8, SIP_SPOT[0], 26))
    ),
    still(("Mila capped",), SIP_SPOT, (56, SIPPED), ONE),
    Move(("Mila capped hop",), 4, SIP_SPOT, DOORSTEP, SIPPED, INSIDE, 8, False, ONE),
)


def sip(clock: int) -> None:
    if not SIPS <= clock < SIPPED:
        return
    bottle = spot("Bottle")
    tilt = min(70, (clock - SIPS) * 4)
    pyxel.blt(SIP_SPOT[0] + 3, QUAY_Y - 21, bottle.bank, bottle.x, bottle.y, 8, 8, INK, rotate=-tilt)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if SIPPED <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)
    for move in HOME_MOVES:
        act(move, clock)
    sip(clock)
