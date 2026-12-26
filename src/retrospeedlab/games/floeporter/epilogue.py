import pyxel

from retrospeedlab.games.floeporter.cast import SMALL
from retrospeedlab.games.floeporter.coldstore import LAB_INK, ROOM
from retrospeedlab.games.floeporter.cottage import doorstep, first_song
from retrospeedlab.games.floeporter.palette import INK
from retrospeedlab.games.floeporter.skerry import looking_out
from retrospeedlab.games.floeporter.slides import ashore
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, Cutscene, Move, Shot
from retrospeedlab.games.shared.lab import FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front

LIGHT_ON, FRONT_DOOR_OPENS = 109, 84
HOME_MOVES = (Move(("Ilka side", "Ilka walk"), 6, (-8, QUAY_Y), (128, QUAY_Y), 0, FRONT_DOOR_OPENS, 0, False, SMALL),)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if FRONT_DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)


SONG = Shot(
    230,
    first_song,
    (),
    ("SAMI TUNES UP. HIS FIRST SONG", "IS FOR ILKA. A BIT SQUEAKY."),
    "T240 Q100 @2 V40 O6 L32 B >C <B",
)
HOMECOMING = Shot(
    180,
    home,
    HOME_MOVES,
    ("NOT ONE CRATE IN THE SEA.", "THE SEA GOT NOTHING."),
    "T120 Q100 @1 V40 O6 R2 R4 R8 R16 L32 E",
)
OUTRO = Cutscene(
    (
        Shot(
            180,
            ashore,
            (),
            ("THE FLOE HOLDS!", "THE LAST CRATE SLIDES ASHORE."),
            "T240 Q100 @1 V72 O5 R4 R8 L32 CEG>CEG>C4",
        ),
        Shot(
            200,
            looking_out,
            (),
            ("SAMI WATCHES THE DARK ICE.", "HE HAS STOPPED HOPING. ALMOST."),
            "T120 Q100 @0 V36 O5 @ENV1{127,24,0} R4 L4 E R2 R4 D+ R2 R4 E",
        ),
        Shot(
            190,
            doorstep,
            (),
            ("A KNOCK. CRATE 12.", "NOT EVEN A SCRATCH."),
            "T200 Q100 @3 V110 O2 @ENV1{127,6,0} L16 C R C R R4 C R C",
        ),
        SONG,
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
