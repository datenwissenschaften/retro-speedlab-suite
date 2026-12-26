import pyxel

from retrospeedlab.games.goose_joust.cast import SMALL
from retrospeedlab.games.goose_joust.palette import INK
from retrospeedlab.games.goose_joust.pond import floats, unseated
from retrospeedlab.games.goose_joust.tub import LAB_INK, ROOM
from retrospeedlab.games.goose_joust.yard import honk_home, waiting
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, Cutscene, Move, Shot
from retrospeedlab.games.shared.lab import FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front

LIGHT_ON, FRONT_DOOR_OPENS = 109, 84
WALK = ("Mabel", "Mabel walk")
HOME_MOVES = (
    Move(WALK, 6, (-8, QUAY_Y), (128, QUAY_Y), 0, FRONT_DOOR_OPENS, 0, False, SMALL),
    *(
        Move(
            ("Gosling hop", "Gosling"),
            4,
            (-20 - n * 10, QUAY_Y),
            (116 - n * 10, QUAY_Y),
            0,
            FRONT_DOOR_OPENS + 6 * n,
            0,
            False,
            SMALL,
        )
        for n in range(3)
    ),
)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if FRONT_DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)


HONK = Shot(
    190,
    honk_home,
    (),
    ("THEN A HONK. THREE NOTES. MUM!", "THAT MEANS: COME ON, KIDS."),
    "T200 Q100 @3 V30 O6 L32 C",
)
HOMECOMING = Shot(
    180,
    home,
    HOME_MOVES,
    ("THE NO GEESE SIGN IS GONE.", "THE POND IS FOR EVERYONE."),
    "T120 Q100 @1 V40 O6 R2 R4 R8 R16 L32 G",
)
OUTRO = Cutscene(
    (
        Shot(
            180,
            unseated,
            (),
            ("QUEEN UNSEATED!", "THE SWANS PADDLE OFF IN A HUFF."),
            "T240 Q100 @2 V110 O5 @GLI1{-900,10} L16 E @3 V100 O3 R8 @ENV1{127,20,0} C4",
        ),
        Shot(
            200,
            waiting,
            (),
            ("BACK IN THE YARD, THREE GOSLINGS", "WAIT IN A TIN BATH. AND WAIT."),
            "T100 Q100 @1 V30 O6 R2 R2 L16 E R4 R2 R2 R2 E",
        ),
        HONK,
        Shot(
            220,
            floats,
            (),
            ("WONK PADDLES. WONK FLOATS!", "HE BRINGS MUM A LILY PAD."),
            "T200 Q100 @1 V56 O5 L16 C E G >C",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
