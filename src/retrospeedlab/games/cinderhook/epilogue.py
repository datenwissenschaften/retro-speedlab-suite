import pyxel

from retrospeedlab.games.cinderhook.actors import fuse
from retrospeedlab.games.cinderhook.cast import HERO, LAB_INK, PROP, WALK, act, blit, flick, flick_move, kid
from retrospeedlab.games.cinderhook.midnight import ARLO, STREET_Y, WALL_Y, wall_scene
from retrospeedlab.games.cinderhook.palette import BONE, CYAN, GOLD, GREEN, INK
from retrospeedlab.games.cinderhook.sparkle import bloom
from retrospeedlab.games.cinderhook.workshop import ROOM
from retrospeedlab.games.shared.cutscene import Move, Shot
from retrospeedlab.games.shared.lab import FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front

KID_RUNS = (
    Move(("Arlo run", "Arlo cheer"), 6, (-20, STREET_Y), (88, STREET_Y), 0, 50, 0, False, HERO),
    Move(("Arlo run", "Arlo cheer"), 6, (280, STREET_Y), (176, STREET_Y), 6, 56, 0, True, HERO),
    Move(("Arlo run", "Arlo cheer"), 6, (-40, STREET_Y), (60, STREET_Y), 14, 60, 0, False, HERO),
)
SWINGS_IN, LANDS, SHIFTS, SITS = 90, 130, 140, 152
ROPE_TOP = (60, 0)
FLICK_SWING = Move(("Flick swing",), 6, (-10, 100), (152, WALL_Y + 10), SWINGS_IN, LANDS, 30, False, HERO)
ARLO_SHIFT = Move(("Arlo glad",), 6, ARLO, (114, ARLO[1]), SHIFTS, SITS, 0, False, HERO)
FLICK_SEAT = Move(("Flick air",), 6, (152, WALL_Y + 10), (140, WALL_Y + 10), SITS, SITS + 14, 10, True, HERO)


def crowd(clock: int) -> None:
    wall_scene(clock, 60)
    for ember in range(16):
        pyxel.pset(ember * 37 % pyxel.width, 40 + (clock + ember * 23) % 110, GREEN if ember % 2 else CYAN)
    for look, move in enumerate(KID_RUNS):
        if move.shown(clock) or clock >= move.finish:
            kid(move.name(clock) if clock < move.finish else "Arlo cheer", move.place(clock), move.flip, look)
    if SWINGS_IN <= clock < LANDS:
        hand = FLICK_SWING.place(clock)
        fuse((hand[0], hand[1] - 20), ROPE_TOP, clock)
    flick_move(FLICK_SWING, clock, 3)
    if LANDS <= clock < SITS:
        flick("Flick stand", (152, WALL_Y + 10), True, HERO, clock, 3)
    flick_move(FLICK_SEAT, clock, 3)
    if clock >= SITS + 14:
        flick("Flick stand", (140, WALL_Y + 10), True, HERO, clock, 4)
    if clock < SHIFTS:
        blit("Arlo cheer", ARLO[0], ARLO[1], False, HERO)
    act(ARLO_SHIFT, clock)
    if clock >= SITS:
        blit("Arlo glad", 114, ARLO[1], False, HERO)


STEPS_IN, DOOR_OPENS, LIGHT_ON = 20, 96, 112
HOME_WALK = Move(
    WALK, 5, (-10, QUAY_Y), (FRONT_DOOR_X + FRONT_DOOR_WIDTH // 2, QUAY_Y), STEPS_IN, DOOR_OPENS + 8, 0, False, PROP
)
SHOWS = ((0, 60, 50), (30, 200, 46), (64, 128, 52), (96, 36, 56), (128, 220, 50))


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    for at, x, y in SHOWS:
        bloom((x, y), clock - at, 24, (GREEN, CYAN) if at % 64 == 0 else (GOLD, BONE))
    if DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)
    flick_move(HOME_WALK, clock, 1)


HOMECOMING = Shot(
    180,
    home,
    (),
    ("FLICK, FOR ONCE, RIGHT ON TIME.", "THE FESTIVAL BURNS BRIGHT."),
    "T120 Q100 @1 V40 O6 R2 R4 L32 C",
)
