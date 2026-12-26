import pyxel

from retrospeedlab.games.fusehop.birdsong import candle, finger, sunrise
from retrospeedlab.games.fusehop.cast import SMALL
from retrospeedlab.games.fusehop.cellar import LAB_INK, ROOM
from retrospeedlab.games.fusehop.mine import scrap
from retrospeedlab.games.fusehop.palette import INK
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, Cutscene, Move, Shot
from retrospeedlab.games.shared.lab import FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front

LIGHT_ON, FRONT_DOOR_OPENS = 109, 84
HOME_MOVES = (
    Move(("Ottie sooty", "Ottie walk"), 6, (-8, QUAY_Y), (128, QUAY_Y), 0, FRONT_DOOR_OPENS, 0, False, SMALL),
    Move(("Ottie sooty",), 6, (128, QUAY_Y), (128, QUAY_Y), FRONT_DOOR_OPENS, LIGHT_ON, 0, False, SMALL),
)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if FRONT_DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)


SINGS = Shot(
    220,
    finger,
    (),
    ("THEN SHE SINGS. THE SAME TUNE.", "AND HOPS ONTO OTTIE'S FINGER."),
    "T240 Q100 @1 V30 O7 L64 C",
)
HOMECOMING = Shot(
    180,
    home,
    HOME_MOVES,
    ("UP TOP, SOOTY AND GRINNING.", "THE TEACUPS STOP RATTLING."),
    "T120 Q100 @1 V40 O6 R2 R4 R8 R16 L32 E",
)
OUTRO = Cutscene(
    (
        Shot(
            170,
            scrap,
            (),
            ("THE TUNNEL BORER IS SCRAP.", "THE DEEP IS QUIET!"),
            "T120 Q100 @3 V90 O2 R4 R16 @ENV1{127,40,0} C2",
        ),
        Shot(
            200,
            candle,
            (),
            ("THE CELLAR IS STILL. SO IS SUNNY.", "ONE CANDLE. ONE SILENT CAGE."),
            "T80 Q100 @1 V24 O5 R2 L4 C R1 R2 <A",
        ),
        Shot(
            200,
            sunrise,
            (),
            ("SUNRISE. NOT ONE TEACUP RATTLES.", "SUNNY OPENS ONE EYE."),
            "T100 Q100 @0 V30 O5 L8 C E G >C2",
        ),
        SINGS,
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
