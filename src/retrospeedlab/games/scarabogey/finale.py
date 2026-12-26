import pyxel

from retrospeedlab.games.scarabogey.cast import CLOSE, HERO, SMALL, WALK, ball, blit, carried
from retrospeedlab.games.scarabogey.heap import HEAP_X, heap
from retrospeedlab.games.scarabogey.keepsake import glint
from retrospeedlab.games.scarabogey.opening import LAB_INK, ROOM
from retrospeedlab.games.scarabogey.outdoors import DAY, garden
from retrospeedlab.games.scarabogey.overlays import draw_confetti
from retrospeedlab.games.scarabogey.palette import INK
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front

HILL_TOP, HILL_HALF, HILL_FOOT = 118, 180, 230
APEX = (HEAP_X, HILL_TOP + 4)
SUNK, CLIMBED, LIFT, CHEER = 34, 76, 92, 110
BALL_ARC = Move(("Kessa",), 4, (-10, 60), (APEX[0], APEX[1] - 16), 0, SUNK, 30, False, HERO)
PERCH = (152, HILL_TOP + 4)
HELD = (0, -40)
CUP_MOVES = (
    Move(WALK, 6, (262, HILL_FOOT - 30), PERCH, SUNK, CLIMBED, 0, True, CLOSE),
    Move(("Kessa",), 6, PERCH, PERCH, CLIMBED, LIFT, 0, True, CLOSE),
    *carried(
        (
            Move(("KessaHop",), 6, PERCH, PERCH, LIFT, CHEER, 24, True, CLOSE),
            Move(("Kessa",), 6, PERCH, PERCH, CHEER, CHEER + 20, 0, True, CLOSE),
            Move(("KessaHop",), 6, PERCH, PERCH, CHEER + 20, CHEER + 40, 24, True, CLOSE),
            Move(("Kessa",), 6, PERCH, PERCH, CHEER + 40, 171, 0, True, CLOSE),
        ),
        (("Trophy", HELD, HERO),),
    ),
)
FRONT_DOOR_OPENS, LIGHT_ON = 88, 112
ROLL_HOME = Move(WALK, 6, (-20, QUAY_Y), (FRONT_DOOR_X - 2, QUAY_Y), 0, FRONT_DOOR_OPENS, 0, False, SMALL)


def hilltop(clock: int) -> None:
    garden(DAY, clock)
    heap(HILL_TOP, HILL_HALF, HILL_FOOT, clock)
    if clock < LIFT:
        blit("Trophy", *APEX, False, HERO)
    if clock < SUNK:
        x, y = BALL_ARC.place(clock)
        ball(x, y, 5, clock)
    elif clock < SUNK + 16:
        glint(APEX[0], APEX[1] - 24, (clock - SUNK) // 4 % 3)
    if clock >= LIFT:
        draw_confetti(clock, clock - LIFT)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if FRONT_DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)
    if ROLL_HOME.shown(clock):
        x, y = ROLL_HOME.place(clock)
        ball(x + 10, y, 4, clock)
