from functools import cache

import pyxel

from retrospeedlab.games.tiltknight import layout as at
from retrospeedlab.games.tiltknight.actorsview import draw_actors
from retrospeedlab.games.tiltknight.ball import place_ball
from retrospeedlab.games.tiltknight.cast import PROP, blit
from retrospeedlab.games.tiltknight.codes import PLAY, PLUNGE
from retrospeedlab.games.tiltknight.flippers import TOP_ANGLE
from retrospeedlab.games.tiltknight.palette import WHITE
from retrospeedlab.games.tiltknight.tableview import draw_table
from retrospeedlab.games.tiltknight.transitions import begin_floor
from retrospeedlab.games.tiltknight.tuning import PLUNGE_CHARGE, PLUNGER_X, PLUNGER_Y

LIFT = 40
CURLS, PULLS, LETS_GO = 56, 70, 120
FLICK = (178, 190)
TRAIL = ((6, 0.3), (3, 0.6))
# The ball's flight after the plunger lets go: (frame, x, y) on the real Root Cellar table.
FLIGHT = (
    (LETS_GO, PLUNGER_X, PLUNGER_Y),
    (138, 206, 70),
    (150, 186, 44),
    (160, 140, 48),
    (182, 96, 200),
    (200, 132, 120),
)


@cache
def cellar() -> bytes:
    ram = bytearray(at.RAM_SIZE)
    begin_floor(ram)
    return bytes(ram)


def flight(clock: int) -> tuple[int, int]:
    for (begin, x1, y1), (end, x2, y2) in zip(FLIGHT, FLIGHT[1:]):
        if clock < end:
            done = max(0, clock - begin)
            return x1 + (x2 - x1) * done // (end - begin), y1 + (y2 - y1) * done // (end - begin)
    return FLIGHT[-1][1], FLIGHT[-1][2]


def table_at(clock: int) -> bytes:
    ram = bytearray(cellar())
    ram[at.FRAME] = clock & 0xFF
    ram[at.MODE] = PLUNGE if clock < LETS_GO else PLAY
    ram[at.PLUNGER] = max(0, min(PLUNGE_CHARGE, (clock - PULLS) * PLUNGE_CHARGE // (LETS_GO - PULLS)))
    place_ball(ram, flight(clock), (0, 0))
    ram[at.LEFT_ANGLE] = TOP_ANGLE if FLICK[0] <= clock < FLICK[1] else 0
    return bytes(ram)


def launcher(clock: int) -> None:
    ram = table_at(clock)
    pyxel.camera(0, LIFT)
    draw_table(ram)
    if clock > LETS_GO:
        for back, shade in TRAIL:
            pyxel.dither(shade)
            pyxel.circ(*flight(clock - back), 3, WHITE)
        pyxel.dither(1.0)
    draw_actors(ram)
    if clock < CURLS:
        blit("Sir Tatu", PLUNGER_X - 2, PLUNGER_Y + 4, True, PROP)
    elif clock < CURLS + 8:
        pyxel.dither(1 - (clock - CURLS) / 8)
        pyxel.circ(PLUNGER_X, PLUNGER_Y, 4 + clock - CURLS, WHITE)
        pyxel.dither(1.0)
    pyxel.camera()
