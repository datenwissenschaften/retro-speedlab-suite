import pyxel

from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, Cutscene, Shot
from retrospeedlab.games.shared.lab import FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front
from retrospeedlab.games.tiltknight.bedroom import asleep, awake
from retrospeedlab.games.tiltknight.belfry import cracked
from retrospeedlab.games.tiltknight.cast import PROP, roll
from retrospeedlab.games.tiltknight.palette import INK
from retrospeedlab.games.tiltknight.prologue import ROOM
from retrospeedlab.games.tiltknight.scenery import LAB_INK
from retrospeedlab.games.tiltknight.street import serenade
from retrospeedlab.games.tiltknight.sunrise import morning

SUNRISE = 96
ROLLS_IN, DOOR_OPENS, LIGHT_ON = 84, 84, 112


def dawn(clock: int) -> None:
    if clock < SUNRISE:
        asleep(clock)
    else:
        morning(clock - SUNRISE)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, INK)
    if clock < ROLLS_IN:
        roll(-8 + (FRONT_DOOR_X + 15) * clock // ROLLS_IN, QUAY_Y, clock, PROP)


SERENADE = Shot(
    220,
    serenade,
    (),
    ("INSTEAD: HIS TINY LUTE, OUTSIDE.", "A LULLABY, JUST FOR HER."),
    "T120 Q60 @2 V40 O5 L16 D",
)
HOMECOMING = Shot(
    200,
    home,
    (),
    ("THE TOWN SLEEPS IN. ALL OF IT.", "BELL CRACKED. SIR TATU UNCURLS."),
    "T120 Q100 @1 V40 O6 R2 L32 C",
)
OUTRO = Cutscene(
    (
        Shot(
            190,
            cracked,
            (),
            ("BELL DOWN!", "THE TOWER IS FREE."),
            "T200 Q100 @3 V120 O3 @ENV1{127,30,0} L16 C<C<C4",
        ),
        Shot(
            210,
            awake,
            (),
            ("MRS PUDDICK LIES AWAKE.", "SHE WAITS FOR THE NEXT BONG."),
            "T60 Q20 @3 V16 O5 L4 C R C R C",
        ),
        SERENADE,
        Shot(
            220,
            dawn,
            (),
            ("SHE SLEEPS LIKE A LOG. AT DAWN,", "A LOAF ON THE SILL, HIS SIZE."),
            "T180 Q90 @1 V40 O6 L16 G>C<G>E8",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
