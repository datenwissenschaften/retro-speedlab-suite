import pyxel

from retrospeedlab.games.hailward.cast import LAB_INK, MEG_RUN, PROP, STRIDE, act, blit, pose
from retrospeedlab.games.hailward.harbour import smack
from retrospeedlab.games.hailward.lamp import ROOM, lens
from retrospeedlab.games.hailward.palette import FOAM, INK, MIST, NIGHT, RUST, TIMBER
from retrospeedlab.games.shared.cutscene import Move, Shot
from retrospeedlab.games.shared.lab import FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front

WALL_LEFT, WALL_RIGHT = 64, 192
FLOOR, TOP = 176, 80
FLIGHTS = (((76, 176), (180, 144)), ((180, 144), (76, 112)), ((76, 112), (180, 80)))
CLIMB, STEPS = 36, 12
MAUD_TOP = (160, TOP)
MEG_TOP = (MAUD_TOP[0] - 12, TOP)
MEETS, GIVES, LIFTS = 120, 140, 166
TOP_LENS = (110, TOP - 20)
CLIMB_MOVES = (
    *(
        Move(MEG_RUN, 4, start, end, flight * CLIMB, (flight + 1) * CLIMB, 0, start[0] < end[0], PROP)
        for flight, (start, end) in enumerate(FLIGHTS)
    ),
    Move(MEG_RUN, 4, FLIGHTS[-1][1], MEG_TOP, len(FLIGHTS) * CLIMB, MEETS, 0, False, PROP),
    pose(("Meg",), MEG_TOP, (MEETS, 255), PROP),
    pose(("Maud",), MAUD_TOP, (0, LIFTS), PROP),
    pose(("Maud wave",), MAUD_TOP, (LIFTS, 255), PROP),
)
HELD, TAKEN = (MEG_TOP[0] + 4, TOP - 9), (MAUD_TOP[0] - 2, TOP - 9)
HERRING_MOVE = Move(("Herring",), STRIDE, HELD, TAKEN, GIVES, LIFTS, 6, False, PROP)


def stairs(clock: int) -> None:
    pyxel.cls(INK)
    pyxel.rect(WALL_LEFT, 44, WALL_RIGHT - WALL_LEFT, FLOOR - 44, MIST)
    for band in range(52, FLOOR, 32):
        pyxel.rect(WALL_LEFT, band, WALL_RIGHT - WALL_LEFT, 10, FOAM)
    lens(*TOP_LENS, 12, TOP, True, clock)
    for (x0, y0), (x1, y1) in FLIGHTS:
        for step in range(STEPS):
            pyxel.rect(x0 + (x1 - x0) * step // STEPS - 3, y0 + (y1 - y0) * step // STEPS, 7, 2, TIMBER)
        pyxel.rect(WALL_LEFT, y1, WALL_RIGHT - WALL_LEFT, 2, RUST)
    pyxel.rect(WALL_LEFT, FLOOR, WALL_RIGHT - WALL_LEFT, 2, RUST)
    for move in CLIMB_MOVES:
        act(move, clock)
    if MEETS <= clock < GIVES:
        blit("Herring", *HELD, False, PROP)
    act(HERRING_MOVE, clock)
    if clock >= LIFTS:
        blit("Herring", TAKEN[0] + 6, TOP - 18 - clock // 10 % 2, False, PROP)


SAILS_IN, MOORS = 0, 70
LANDING = (FRONT_DOOR_X + 40, QUAY_Y)
DOOR_OPENS, LIGHT_ON = 120, 136
FRONT_SAIL = Move(("Smack",), STRIDE, (300, 196), (FRONT_DOOR_X + 50, 196), SAILS_IN, MOORS, 0, False, PROP)
DOOR = FRONT_DOOR_X + FRONT_DOOR_WIDTH // 2
WALK_MOVES = (
    Move(MEG_RUN, STRIDE, LANDING, (DOOR, QUAY_Y), MOORS + 10, DOOR_OPENS + 6, 0, False, PROP),
    Move(("Maud",), STRIDE, (LANDING[0] + 12, QUAY_Y), (DOOR + 4, QUAY_Y), MOORS + 20, DOOR_OPENS + 10, 0, False, PROP),
)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, NIGHT)
    x, y = FRONT_SAIL.place(clock)
    if clock < MOORS:
        smack(x, y, PROP)
    else:
        blit("Smack", x, y, False, PROP)
    for move in WALK_MOVES:
        act(move, clock)


HOMECOMING = Shot(
    210,
    home,
    (),
    ("ALL HANDS HOME. MEG TOO.", "MORNING, KEEPER. KETTLE'S ON."),
    "T120 Q100 @1 V40 O6 R2 R4 L32 D",
)
