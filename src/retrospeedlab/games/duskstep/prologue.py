import pyxel

from retrospeedlab.games.duskstep.cast import (
    HERO,
    SITTING,
    SOCKS,
    STRIDE,
    carried,
    vesper,
)
from retrospeedlab.games.duskstep.hall import SHUT, draw_hall
from retrospeedlab.games.duskstep.lodge import (
    BOX_SPOT,
    LAB_INK,
    lodge,
    shoebox,
)
from retrospeedlab.games.duskstep.palette import INK, SUN
from retrospeedlab.games.shared.cutscene import Move, Shot
from retrospeedlab.games.shared.lab import DOOR_WIDTH, DOOR_X, DOOR_Y, FLOOR_Y

ARRIVES, PEEKS, HOPS = 64, 100, 124
CARRY = (-12, -14)
HALL_STOP = 130


def glint(x: int, y: int, clock: int) -> None:
    if clock % 30 < 12:
        pyxel.line(x - 2, y, x + 2, y, SUN)
        pyxel.line(x, y - 2, x, y + 2, SUN)


WALK_IN = vesper(SOCKS, (DOOR_X + DOOR_WIDTH // 2, FLOOR_Y), (BOX_SPOT[0] + 22, FLOOR_Y), (8, ARRIVES))
MOVING_MOVES = (
    WALK_IN,
    carried(WALK_IN, "Shoebox", CARRY),
    Move(("Vesper striding",), STRIDE, WALK_IN.end, WALK_IN.end, ARRIVES, PEEKS, 0, True, HERO),
    Move(("Vesper socks jumping",), STRIDE, WALK_IN.end, WALK_IN.end, PEEKS, HOPS, 22, True, HERO),
    Move(SITTING, 20, WALK_IN.end, WALK_IN.end, HOPS, 180, 0, True, HERO),
)


def moving_in(clock: int) -> None:
    lodge(clock, LAB_INK, False)
    if clock < ARRIVES:
        pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, FLOOR_Y - DOOR_Y, INK)
    if clock >= ARRIVES:
        shoebox(*BOX_SPOT, clock >= PEEKS)
    if clock >= PEEKS:
        glint(BOX_SPOT[0] + 6, BOX_SPOT[1] - 14, clock)


HALL_MOVES = (
    vesper(SOCKS, (40, FLOOR_Y), (128, FLOOR_Y), (0, HALL_STOP)),
    Move(("Vesper striding",), STRIDE, (128, FLOOR_Y), (128, FLOOR_Y), HALL_STOP, 180, 0, False, HERO),
)


def corridor(clock: int) -> None:
    draw_hall(min(clock, HALL_STOP) * 2, SHUT, LAB_INK, clock)


OPENING = (
    Shot(
        180,
        moving_in,
        MOVING_MOVES,
        ("ROOM 24, THE PORTER'S LODGE.", "VESPER MOVED IN TODAY. THE LAST."),
        "T150 Q100 @1 V40 O5 L16 E R G R B4",
    ),
    Shot(
        180,
        corridor,
        HALL_MOVES,
        ("23 DOORS. 23 LODGERS.", "NOT ONE OF THEM KNOWS HER YET."),
        "T200 Q60 @3 V30 O4 L16 [C R8]4",
    ),
)
