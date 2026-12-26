import pyxel

from retrospeedlab.games.deepset.cast import HERO, LAB_INK, TAM_WALK, act, blit, crack, cup, person
from retrospeedlab.games.deepset.palette import BONE, INK, NIGHT
from retrospeedlab.games.shared.lab import DOOR_WIDTH, DOOR_X, FLOOR_Y, draw_lab_room

ROOM = 8
CRACK_X, CRACK_TOP = 104, 112
PATCH = (40, 90)
SLOPE_FROM, SLOPE_DROP = 96, 6
CUP_START, CUP_END = 128, 228
SLIDE = (92, 138)
CATCH = 150
KNOCK_EVERY = 8
TAM_MOVES = (
    person(TAM_WALK, (DOOR_X + DOOR_WIDTH // 2, FLOOR_Y), (CRACK_X + 10, FLOOR_Y), (0, PATCH[0]), HERO),
    person(("Tam stand",), (CRACK_X + 10, FLOOR_Y), (CRACK_X + 11, FLOOR_Y), (PATCH[1], SLIDE[0] + 20), HERO),
    person(TAM_WALK, (CRACK_X + 11, FLOOR_Y), (CUP_END - 10, FLOOR_Y + 4), (SLIDE[0] + 20, CATCH), HERO),
    person(("Tam stand",), (CUP_END - 10, FLOOR_Y + 4), (CUP_END - 9, FLOOR_Y + 4), (CATCH, 255), HERO),
)


def floor_y(x: int) -> int:
    return FLOOR_Y + max(0, x - SLOPE_FROM) * SLOPE_DROP // (pyxel.width - SLOPE_FROM)


def cup_x(clock: int) -> int:
    done = max(0, min(SLIDE[1] - SLIDE[0], clock - SLIDE[0]))
    return CUP_START + (CUP_END - CUP_START) * done * done // (SLIDE[1] - SLIDE[0]) ** 2


def patching(clock: int) -> None:
    crack(CRACK_X, FLOOR_Y - 2, CRACK_TOP, INK)
    filled = max(0, min(PATCH[1], clock) - PATCH[0]) * (FLOOR_Y - CRACK_TOP) // (PATCH[1] - PATCH[0])
    if filled:
        pyxel.rect(CRACK_X - 4, FLOOR_Y - filled, 9, filled, BONE)
    if PATCH[0] <= clock < PATCH[1]:
        name = "Tam knock" if clock // KNOCK_EVERY % 2 else "Tam stand"
        blit(name, CRACK_X + 10, FLOOR_Y, True, HERO)


def room(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    pyxel.tri(SLOPE_FROM, FLOOR_Y, pyxel.width, FLOOR_Y, pyxel.width, FLOOR_Y + SLOPE_DROP, NIGHT)
    pyxel.line(SLOPE_FROM, FLOOR_Y, pyxel.width, FLOOR_Y + SLOPE_DROP, BONE)
    patching(clock)
    for move in TAM_MOVES:
        act(move, clock)
    if clock < CATCH:
        x = cup_x(clock)
        cup(x, floor_y(x))
    else:
        cup(CUP_END - 2, FLOOR_Y - 10)
