import pyxel

from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, Cutscene, Move, Shot
from retrospeedlab.games.shared.lab import FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front
from retrospeedlab.games.zenith_rush.cast import LAB_INK, PROP, notes
from retrospeedlab.games.zenith_rush.palette import SILVER, VOID, WHITE, YELLOW
from retrospeedlab.games.zenith_rush.porch import ADA_SEAT, TABLE_TOP, TABLE_X, ada, porch, radio_table
from retrospeedlab.games.zenith_rush.prologue import ROOM
from retrospeedlab.games.zenith_rush.skies import fall
from retrospeedlab.games.zenith_rush.sprites import blit

DROOPS = 60
TUNE_FROM, LOOKS_UP = 24, 60
STANDS, SALUTES = 40, 70
STAR = (176, 56)
LANDS, DOOR_OPENS, LIGHT_ON = 100, 112, 128


def waiting(clock: int) -> None:
    porch(clock)
    radio_table(False, clock)
    ada("Ada look" if clock // DROOPS % 3 == 1 else "Ada sit", False)


def static(clock: int) -> None:
    for line in range(3):
        reach = 6 + (clock + line * 5) % 12
        y = TABLE_TOP - 18 + line * 6
        pyxel.line(TABLE_X + 14, y, TABLE_X + 14 + reach, y - 3, SILVER if clock % 2 else WHITE)


def crackle(clock: int) -> None:
    porch(clock)
    radio_table(True, clock)
    static(clock)
    ada("Ada look" if clock >= LOOKS_UP else "Ada sit", False)
    notes(TABLE_X, TABLE_TOP - 22, clock - TUNE_FROM, 18)


def star(clock: int, since: int) -> None:
    if since < 0:
        return
    size = 2 + since // 4 % 3
    pyxel.line(STAR[0] - size, STAR[1], STAR[0] + size, STAR[1], WHITE)
    pyxel.line(STAR[0], STAR[1] - size, STAR[0], STAR[1] + size, YELLOW)
    pyxel.circ(*STAR, 1, WHITE if clock % 4 else YELLOW)


def salute(clock: int) -> None:
    porch(clock)
    radio_table(True, clock)
    name = "Ada salute" if clock >= SALUTES else "Ada stand" if clock >= STANDS else "Ada look"
    ada(name, False)
    notes(ADA_SEAT[0] + 6, 116, clock - SALUTES - 20, 30)
    star(clock, clock - SALUTES - 60)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, VOID)
    if clock >= LANDS:
        return
    landing = Move(("Swiftlet",), 8, (236, 50), (FRONT_DOOR_X + 7, QUAY_Y - 6), 0, LANDS, 30, False, PROP)
    x, y = landing.place(clock)
    blit(f"Wake {clock // 4 % 2 + 1}", x, y + 11)
    blit("Swiftlet", x, y)


FALL = Shot(
    180,
    fall,
    (),
    ("THE ZENITH FALLS.", "THE SKY IS OPEN ALL THE WAY UP."),
    "T150 Q100 @3 V127 O1 @ENV1{127,90,0} C1",
)
CRACKLE = Shot(
    230,
    crackle,
    (),
    ("THEN A CRACKLE. A TIN WHISTLE.", "FROM THE VERY TOP OF THE SKY."),
    "T240 Q100 @3 V50 O6 L64 [C R]8",
)
HOMECOMING = Shot(
    190,
    home,
    (),
    ("SMALLEST SHIP. HIGHEST FLIGHT.", "NOTHING ABOVE YOU NOW BUT STARS."),
    "T240 Q100 @1 V60 O6 L32 C E G",
)
OUTRO = Cutscene(
    (
        FALL,
        Shot(
            190,
            waiting,
            (),
            ("ON HER PORCH, ADA WAITS.", "THE RADIO HAS BEEN QUIET FOR HOURS."),
            "T200 Q100 @1 V20 O7 L64 C R C R2 R4 C R C",
        ),
        CRACKLE,
        Shot(
            200,
            salute,
            (),
            ("ADA STANDS UP. SHE SALUTES.", "SHE WHISTLES THE LAST NOTE BACK."),
            "T120 Q100 @0 V90 @VIB1{10,6,30} R1 R2 O6 G2.",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
