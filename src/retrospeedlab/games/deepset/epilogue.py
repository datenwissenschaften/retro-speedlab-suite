import pyxel

from retrospeedlab.games.deepset.cast import HERO, LAB_INK, TAM_WALK, act, cup, person
from retrospeedlab.games.deepset.palette import INK
from retrospeedlab.games.deepset.room import ROOM
from retrospeedlab.games.shared.lab import FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front

STEPS_OUT, DOOR_OPENS, LIGHT_ON = 30, 112, 124
HOME_MOVES = (
    person(TAM_WALK, (-12, QUAY_Y), (FRONT_DOOR_X + FRONT_DOOR_WIDTH // 2, QUAY_Y), (STEPS_OUT, DOOR_OPENS), HERO),
)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)
    for move in HOME_MOVES:
        act(move, clock)
        if move.shown(clock):
            x, y = move.place(clock)
            cup(x + 12, y - 10)
