import pyxel

from retrospeedlab.games.caromfist.cast import LAB_INK, PROP, WALK, act, pose
from retrospeedlab.games.caromfist.palette import INK, WHITE
from retrospeedlab.games.shared.cutscene import Move, Shot
from retrospeedlab.games.shared.lab import (
    FLOOR_Y,
    FRONT_DOOR_WIDTH,
    FRONT_DOOR_X,
    FRONT_DOOR_Y,
    QUAY_Y,
    WINDOW_X,
    draw_lab_front,
    draw_lab_room,
)

ROOM = 17
TAPE_FROM, TAPED = 30, 140
WINDOW_SPOT = (WINDOW_X + 40, FLOOR_Y)
ROOM_MOVES = (
    pose(("Tamsin",), WINDOW_SPOT, (0, TAPE_FROM), False),
    pose(("Tamsin jab", "Tamsin"), WINDOW_SPOT, (TAPE_FROM, TAPED), False),
    pose(("Tamsin launch",), WINDOW_SPOT, (TAPED, 255), False),
)
DOOR = FRONT_DOOR_X + FRONT_DOOR_WIDTH // 2
WALK_HOME = Move(WALK, 6, (-10, QUAY_Y), (DOOR, QUAY_Y), 0, 110, 0, False, PROP)
DOOR_OPENS, LIGHT_ON = 110, 126


def room(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    for move in ROOM_MOVES:
        act(move, clock)
    if TAPE_FROM <= clock < TAPED:
        x, y = WINDOW_SPOT[0] + 14, WINDOW_SPOT[1] - 30
        pyxel.circb(x + 10, y + 10, 4, WHITE)
        pyxel.line(x, y, x + 10, y + 6 + clock // 4 % 4, WHITE)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)
    if clock < DOOR_OPENS + 6:
        act(WALK_HOME, clock)


HOMECOMING = Shot(
    200,
    home,
    (),
    ("THE HARBOR IS OPEN AGAIN.", "THE HARBOR OWES TAMSIN A DRINK."),
    "T120 Q100 @1 V40 O6 R2 R4 L32 E",
)
