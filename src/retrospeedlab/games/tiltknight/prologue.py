import pyxel

from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Move, Shot
from retrospeedlab.games.shared.lab import FLOOR_Y, PIPE_Y, draw_lab_room
from retrospeedlab.games.tiltknight.bakery import baking
from retrospeedlab.games.tiltknight.belfry import tower_top
from retrospeedlab.games.tiltknight.cast import CLOSE, STRIDE, STRUM, WALK, notes
from retrospeedlab.games.tiltknight.dough import dough
from retrospeedlab.games.tiltknight.launch import launcher
from retrospeedlab.games.tiltknight.palette import BROWN, RED
from retrospeedlab.games.tiltknight.scenery import LAB_INK
from retrospeedlab.games.tiltknight.street import promise
from retrospeedlab.games.tiltknight.tower import tower
from retrospeedlab.games.tiltknight.tyrant import ASLEEP, draw_tyrant

ROOM = 22
BELL_X, BELL_Y = 112, 62
SITS = 50

ROOM_MOVES = (
    Move(WALK, STRIDE, (176, FLOOR_Y), (112, FLOOR_Y), 0, SITS, 0, True, CLOSE),
    Move(STRUM, STRIDE * 2, (112, FLOOR_Y), (112, FLOOR_Y), SITS, 255, 0, False, CLOSE),
)


def room(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    sway = round(pyxel.sin(clock * 3) * 3)
    pyxel.line(BELL_X, PIPE_Y + 6, BELL_X + sway, BELL_Y - 16, BROWN)
    draw_tyrant(BELL_X + sway, BELL_Y, 1, ASLEEP, 0)
    pyxel.elli(80, FLOOR_Y - 4, 64, 9, RED)
    notes(134, 112, clock - SITS - 6, 20)


INTRO = Cutscene(
    (
        Shot(
            190,
            room,
            ROOM_MOVES,
            ("ROOM 22, THE BELL TOWER.", "SIR TATU, SMALL KNIGHT, TINY LUTE."),
            "T140 Q60 @2 V64 @ENV1{127,12,20} O4 L8 R2 D4. F A4 >D4",
        ),
        Shot(
            190,
            tower_top,
            (),
            ("BONG. EVERY HOUR. ALL NIGHT.", "THE BELL TYRANT: A BELL WITH A TEMPER."),
            "T90 Q100 @2 V120 O2 @ENV1{127,60,0} L2 C R4 C",
        ),
        Shot(
            190,
            baking,
            (),
            ("MRS PUDDICK BAKES AT FOUR.", "SHE HAS NOT SLEPT IN A WEEK."),
            "T160 Q90 @1 V44 O6 L8 C R C R C R C",
        ),
        Shot(
            200,
            dough,
            (),
            ("SHE NODDED OFF IN THE DOUGH.", "TWICE. THE BUNS CAME OUT FLAT."),
            "T120 Q100 @1 V56 O5 @GLI1{-1600,40} L4 C2",
        ),
        Shot(
            200,
            promise,
            (),
            ("SHE ALWAYS SAVES SIR TATU A CRUST.", "HE PROMISED HER ONE QUIET NIGHT."),
            "T150 Q90 @0 V60 O5 L8 D F A >D4",
        ),
        Shot(
            200,
            launcher,
            (),
            ("SIR TATU IS SMALL. BUT HE ROLLS.", "CURL UP. GET FLIPPED. CLIMB."),
            "T240 Q100 @2 V80 O3 @GLI1{1800,10} L32 C8",
        ),
        Shot(
            190,
            tower,
            (),
            ("SEVEN FLOORS UP: THE BELL TYRANT.", "DRAIN A BALL? DROP A FLOOR."),
            "T120 Q100 @3 V120 O1 @ENV1{127,90,30} C1",
        ),
    ),
    CAPTIONS_BELOW,
)
