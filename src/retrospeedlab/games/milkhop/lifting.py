import pyxel

from retrospeedlab.games.milkhop.cast import (
    HERO,
    STANDING,
    act,
    blit,
    hops,
    still,
    with_crate,
)
from retrospeedlab.games.milkhop.dairy import CRATE_SPOT, DAWN_INK, FIVE, STAND, room
from retrospeedlab.games.milkhop.palette import CANAL
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import FLOOR_Y

CROUCH, LIFT, LIFTED = 40, 62, 96


SWEAT_FROM, SWEAT_TO = 70, 130


LIFT_MOVES = (
    still(STANDING, (STAND, FLOOR_Y), (0, CROUCH), HERO),
    still(("Mila winding up",), (STAND, FLOOR_Y), (CROUCH, LIFTED), HERO),
    *with_crate(hops(STANDING, (STAND,) * 4, FLOOR_Y, LIFTED, 28, 8, HERO), "Crate", HERO),
    *with_crate((still(STANDING, (STAND, FLOOR_Y), (LIFTED + 84, 255), HERO),), "Crate", HERO),
)


CRATE_UP = Move(("Crate",), 4, CRATE_SPOT, (STAND, FLOOR_Y - 19 * HERO), LIFT, LIFTED, 14, False, HERO)


def sweat(clock: int) -> None:
    if not SWEAT_FROM <= clock < SWEAT_TO:
        return
    for side, phase in ((-1, 0), (1, 13)):
        fall = (clock + phase) % 26
        pyxel.circ(STAND + side * (22 + fall // 4), 118 + fall, 1, CANAL)


def lift(clock: int) -> None:
    room(DAWN_INK, FIVE, clock)
    for move in LIFT_MOVES:
        act(move, clock)
    if clock < LIFT:
        blit("Crate", *CRATE_SPOT, False, HERO)
    if LIFT <= clock < LIFTED:
        x, y = CRATE_UP.place(clock)
        blit("Crate", x + round(pyxel.sin(clock * 24) * 2), y, False, HERO)
    sweat(clock)
