import pyxel

from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Move, Shot
from retrospeedlab.games.shared.lab import DOOR_WIDTH, DOOR_X, DOOR_Y, FLOOR_Y
from retrospeedlab.games.sluicewell.cast import FIGURE, PROP, STRIDE, WALK, act, stand, walk
from retrospeedlab.games.sluicewell.flood import rising, shout
from retrospeedlab.games.sluicewell.lesson import sluice
from retrospeedlab.games.sluicewell.lockside import STOVE_TOP, STOVE_X, canal_in_rain, kettle_room, millrace
from retrospeedlab.games.sluicewell.palette import INK
from retrospeedlab.games.sluicewell.staircase import staircase
from retrospeedlab.games.sluicewell.teatime import teatime

DOOR_SHUTS, ARRIVES, LIFTS, SET_DOWN = 24, 70, 78, 92
WREN_SPOT = (STOVE_X + 46, FLOOR_Y)
HAND = (-11, -12)
DOOR_SPOT = (DOOR_X + DOOR_WIDTH // 2, FLOOR_Y)
CARRIED, HELD_STILL = (DOOR_SPOT[0] + HAND[0], FLOOR_Y + HAND[1]), (WREN_SPOT[0] + HAND[0], FLOOR_Y + HAND[1])
KETTLE_ON = (STOVE_X + 14, STOVE_TOP)
WREN_MOVES = (
    walk(WALK, DOOR_SPOT, WREN_SPOT, (0, ARRIVES)),
    stand(("Keeper",), WREN_SPOT, (ARRIVES, 255), FIGURE),
)
KETTLE_MOVES = (
    Move(("Kettle",), STRIDE, CARRIED, HELD_STILL, 0, ARRIVES, 0, False, PROP),
    Move(("Kettle",), STRIDE, HELD_STILL, HELD_STILL, ARRIVES, LIFTS, 0, False, PROP),
    Move(("Kettle",), STRIDE, HELD_STILL, KETTLE_ON, LIFTS, SET_DOWN, 14, False, PROP),
    Move(("Kettle",), STRIDE, KETTLE_ON, KETTLE_ON, SET_DOWN, 255, 0, False, PROP),
)


def room(clock: int) -> None:
    kettle_room(clock)
    if clock < DOOR_SHUTS:
        pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, FLOOR_Y - DOOR_Y, INK)
    for move in KETTLE_MOVES:
        act(move, clock)


INTRO = Cutscene(
    (
        Shot(
            180,
            room,
            WREN_MOVES,
            ("ROOM 10, THE LOCK OUT BACK.", "WREN PUTS THE KETTLE ON."),
            "T200 Q100 @1 V56 O6 L32 C E R16 C R8 R16 @3 V40 O5 C",
        ),
        Shot(
            180,
            canal_in_rain,
            (),
            ("THEN THE RAIN CAME.", "THEN MORE RAIN. THEN ALL OF IT."),
            "T120 Q100 @3 V40 O6 @ENV1{40,80,90} C1",
        ),
        Shot(
            185,
            millrace,
            (),
            ("A BARGE WAITS AT THE MILLRACE.", "SKIPPER DOT AND HER DOG BISCUIT."),
            "T240 Q100 @2 V72 O4 @GLI1{-600,8} L16 C R16 C",
        ),
        Shot(
            185,
            teatime,
            (),
            ("EVERY TRIP, DOT STOPS FOR TEA.", "THE BARGE IS HER ONLY HOME."),
            "T180 Q100 @0 V56 O6 L16 G >C E8",
        ),
        Shot(
            180,
            rising,
            (),
            ("THE FLOOD IS COMING DOWN FAST.", "A STUCK BARGE WILL BE SWAMPED."),
            "T120 Q100 @2 V44 O2 @GLI1{1200,120} C1",
        ),
        Shot(
            178,
            staircase,
            (),
            ("SIX LOCKS STAND BETWEEN DOT AND HOME.", "THE LAST, THE FLOOD GATE, IS JAMMED."),
            "T160 Q100 @2 V64 O2 @ENV1{127,30,0} L16 C R16 C R8 C",
        ),
        Shot(
            195,
            shout,
            (),
            ("WREN SHOUTED: HOLD ON, DOT!", "WHEN MY KETTLE SINGS, COME THROUGH."),
            "T200 Q100 @1 V64 O4 L16 G >C8 R16 <G >C8",
        ),
        Shot(
            200,
            sluice,
            (),
            ("STONE SINKS. WATER RISES.", "THREE ROWS AT ONCE OPEN THE SLUICE."),
            "T240 Q100 @3 V72 O5 @ENV1{96,12,0} L16 C8",
        ),
    ),
    CAPTIONS_BELOW,
)
