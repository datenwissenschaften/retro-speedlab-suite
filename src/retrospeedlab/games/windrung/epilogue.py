import pyxel

from retrospeedlab.games.shared.cutscene import Move, Shot
from retrospeedlab.games.shared.lab import FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front
from retrospeedlab.games.windrung.aloft import EYE, spiral
from retrospeedlab.games.windrung.cast import HERO, LAB_INK, PROP, WALK, act, balloon, blit
from retrospeedlab.games.windrung.palette import GOLD, INK, NIGHT, PALE, PEACH, WHITE
from retrospeedlab.games.windrung.prologue import ROOM
from retrospeedlab.games.windrung.station import outpost, sea

SPIRAL_IN, CALMS = 120, 70
WIDEST = 84
LANDS, STEPS_OUT, DOOR_OPENS, LIGHT_ON = 80, 92, 124, 140
LANDING = (96, QUAY_Y)
RAYS = 12
SUN = (EYE[0] + 64, EYE[1] - 26)


def calm(clock: int) -> int:
    return min(WIDEST, max(0, clock - CALMS) * 2)


def into_eye(clock: int) -> None:
    pyxel.cls(NIGHT)
    open_sky = 22 + calm(clock)
    pyxel.elli(
        EYE[0] - open_sky * 17 // 10, EYE[1] - open_sky * 6 // 10, open_sky * 34 // 10, open_sky * 12 // 10, PALE
    )
    if clock >= CALMS:
        for ray in range(RAYS):
            turn = ray * 360 / RAYS + clock
            reach = calm(clock) // 2
            pyxel.line(
                SUN[0], SUN[1], SUN[0] + pyxel.cos(turn) * reach, SUN[1] + pyxel.sin(turn) * reach, PEACH
            )
        pyxel.circ(*SUN, 8, GOLD)
    spiral(clock if clock < CALMS else CALMS + (clock - CALMS) // 4, 18 + calm(clock))
    sea(170, clock if clock < CALMS else CALMS)
    outpost(EYE[0], 170, 1, True, clock)
    turn = clock * 4
    reach = max(0, SPIRAL_IN - clock)
    x = EYE[0] + round(pyxel.cos(turn) * reach * 0.9)
    y = EYE[1] + 10 + round(pyxel.sin(turn) * reach * 0.4)
    balloon(x, y, PROP if reach > 40 else HERO, clock, clock % 24 < 8)
    if clock >= SPIRAL_IN:
        for spark in range(4):
            angle = spark * 90 + clock * 6
            pyxel.pset(x + pyxel.cos(angle) * 22, y - 30 + pyxel.sin(angle) * 10, WHITE)


FLIGHT = Move(("Balloon",), 6, (-20, 120), LANDING, 0, LANDS, 20, False, PROP)
HOME_MOVES = (
    Move(
        WALK,
        6,
        (LANDING[0] + 12, QUAY_Y),
        (FRONT_DOOR_X + FRONT_DOOR_WIDTH // 2, QUAY_Y),
        STEPS_OUT,
        DOOR_OPENS + 6,
        0,
        True,
        PROP,
    ),
)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)
    x, y = FLIGHT.place(clock)
    balloon(x, y, PROP, clock, clock < LANDS and clock % 20 < 8)
    for move in HOME_MOVES:
        act(move, clock)
    if STEPS_OUT <= clock < DOOR_OPENS + 6:
        bx, by = HOME_MOVES[0].place(clock)
        blit("Letter", bx + 6, by - 8, False, PROP)


HOMECOMING = Shot(
    200,
    home,
    (),
    ("A REPLY FOR NINA, IN BRISA'S BAG.", "POSTMARKED: THE EYE OF THE STORM."),
    "T120 Q100 @1 V40 O6 R2 R4 L32 C",
)
