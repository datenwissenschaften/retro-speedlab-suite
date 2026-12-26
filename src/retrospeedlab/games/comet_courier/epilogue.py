import pyxel

from retrospeedlab.games.comet_courier.cast import (
    CARRY,
    HELD_HIGH,
    HERO,
    PROP,
    act,
    blit,
    hero,
    notes,
    showing,
    with_parcel,
)
from retrospeedlab.games.comet_courier.hero import RUN_CYCLE
from retrospeedlab.games.comet_courier.palette import BLACK, BROWN, CLEAR_KEY, WHITE
from retrospeedlab.games.comet_courier.parlour import CHAIRS, TABLE_TOP, draw_parlour, seat, table, tea_steam
from retrospeedlab.games.comet_courier.prologue import DUSK_THEME, MAW_X, MAW_Y, ROOM, skyline
from retrospeedlab.games.comet_courier.props import LAB_INK, STREET_Y, flames, forge_room, house, street
from retrospeedlab.games.comet_courier.sheet import spot
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, Cutscene, Move, Shot
from retrospeedlab.games.shared.lab import FLOOR_Y, FRONT_DOOR_WIDTH, FRONT_DOOR_X, FRONT_DOOR_Y, QUAY_Y, draw_lab_front

COOLS, SLUMPS, RAISED = 60, 30, 70
SMOKE_TRIP = 48
CLOSE, TABLEWARE = 3, 2
ODD_SEAT, PIP_SEAT = (CHAIRS[0] + 4, 152), (CHAIRS[1] - 2, 160)
POT_LIFT, SPOUT = (118, 118), (130, 125)
CHIME = 12
HER_CUP, POT_SPOT, GUEST_CUP, BOX_SPOT, PUSHED_CUP = 94, 118, 140, 164, 190
KNOCKS, KNOCK_FRAMES = (0, 9, 36, 45), 5
DOOR_OPENS, HANDED, BOX_OPENS = 56, 84, 96
ODD_DOOR = (190, STREET_Y)
HANDS = (178, 152)
NOTE_EVERY = 18
READ, SET_CUP, POUR, POURED, PUSH, PUSHED, ARRIVES, SITS, SAT = 70, 80, 100, 124, 160, 180, 96, 136, 148
LIGHT_ON, FRONT_DOOR_OPENS = 109, 84


def heat(clock: int) -> float:
    return max(0.0, 1 - clock / COOLS)


HIGH_MOVES = (
    *with_parcel((hero(("Pip idle", "Pip idle 2"), (96, FLOOR_Y), (96, FLOOR_Y), (0, RAISED), 0),), CARRY),
    *with_parcel(
        (
            hero(("Pip jump",), (96, FLOOR_Y), (96, FLOOR_Y), (RAISED, 90), 20),
            hero(("Pip idle",), (96, FLOOR_Y), (96, FLOOR_Y), (90, 110), 0),
            hero(("Pip jump",), (96, FLOOR_Y), (96, FLOOR_Y), (110, 130), 20),
            hero(("Pip idle", "Pip idle 2"), (96, FLOOR_Y), (96, FLOOR_Y), (130, 170), 0),
        ),
        HELD_HIGH,
    ),
)


def smoke(clock: int) -> None:
    if clock < SLUMPS:
        return
    for puff in range(3):
        rise = (clock + puff * SMOKE_TRIP // 3) % SMOKE_TRIP
        blit("Smoke", 186 + puff * 12, FLOOR_Y - 20 - rise, False, PROP)


def cold_forge(clock: int) -> None:
    forge_room(heat(clock), clock)
    slumped = clock >= SLUMPS
    maw = spot("Ironmaw stunned" if slumped else "Ironmaw stomp 1")
    sink = min(6, (clock - SLUMPS) // 4) if slumped else 0
    pyxel.blt(MAW_X, MAW_Y + sink, maw.bank, maw.x, maw.y, 32, 32, CLEAR_KEY)
    flames(heat(clock), clock)
    smoke(clock)
    move = showing(HIGH_MOVES, clock)
    if move is None or clock < RAISED:
        return
    x, y = move.place(clock)
    sparkle = "Sparkle" if clock // 6 % 2 else "Sparkle fading"
    for dx, dy in ((-14, -44), (-16, -26), (12, -42), (10, -24)):
        blit(sparkle, x + dx, y + dy, False, PROP)


def waiting(clock: int) -> None:
    draw_parlour(False, 7 if clock >= CHIME else 6, 0 if clock >= CHIME else 59, clock)
    sigh = 1 if clock // 60 % 3 == 2 else 0
    blit("Mrs Odd sad", ODD_SEAT[0], ODD_SEAT[1] + sigh, False, CLOSE)
    seat(CHAIRS[0])
    table()
    blit("Teacup", HER_CUP, TABLE_TOP + 1, False, TABLEWARE)
    tea_steam(HER_CUP - 3, TABLE_TOP - 14, clock)
    blit("Teapot", POT_SPOT, TABLE_TOP + 5, False, TABLEWARE)


def knocks(clock: int) -> None:
    for knock in KNOCKS:
        if knock <= clock < knock + KNOCK_FRAMES:
            for line in range(3):
                pyxel.line(168, 122 + line * 8, 162 - (clock - knock), 118 + line * 10, WHITE)


DOORSTEP_MOVES = (
    *with_parcel((hero(("Pip idle", "Pip idle 2"), (150, STREET_Y), (150, STREET_Y), (0, 64), 0),), CARRY),
    hero(("Pip idle",), (150, STREET_Y), (150, STREET_Y), (64, 230), 0),
)
PARCEL_ARC = Move(("Parcel",), 4, (160, STREET_Y - 5), HANDS, 64, HANDED, 14, False, PROP)


def doorstep(clock: int) -> None:
    skyline(DUSK_THEME, 40, clock)
    street()
    house(clock >= DOOR_OPENS, clock)
    knocks(clock)
    if clock >= DOOR_OPENS:
        face = "Mrs Odd glad" if clock >= BOX_OPENS + 30 else "Mrs Odd reach" if clock >= 64 else "Mrs Odd"
        blit(face, *ODD_DOOR, True, HERO)
    for move in DOORSTEP_MOVES:
        act(move, clock)
    act(PARCEL_ARC, clock)
    if HANDED <= clock < BOX_OPENS:
        blit("Parcel", *HANDS, False, PROP)
    if clock >= BOX_OPENS:
        blit("Music box" if clock // 8 % 2 else "Music box turn", HANDS[0], HANDS[1] + 2, False, PROP)
        notes(HANDS[0], HANDS[1] - 14, clock - BOX_OPENS - 6, NOTE_EVERY)
    if BOX_OPENS <= clock < BOX_OPENS + 16:
        for dx, dy in ((-12, -20), (10, -22), (-14, -4), (12, -6)):
            blit("Sparkle", HANDS[0] + dx, HANDS[1] + dy, False, PROP)


PIP_ARRIVES = Move(RUN_CYCLE, 4, (290, 176), (222, 176), ARRIVES, SITS, 0, True, CLOSE)
PIP_SITS = Move(("Pip jump",), 4, (222, 176), PIP_SEAT, SITS, SAT, 10, True, CLOSE)
GUEST_SETS = Move(("Teacup",), 4, (108, 132), (GUEST_CUP, TABLE_TOP + 1), SET_CUP, SET_CUP + 12, 12, False, TABLEWARE)
CUP_SLIDES = Move(
    ("Teacup",), 4, (GUEST_CUP, TABLE_TOP + 1), (PUSHED_CUP, TABLE_TOP + 1), PUSH, PUSHED, 30, False, TABLEWARE
)


def teapot(clock: int) -> None:
    if not POUR - 8 <= clock < POURED + 8:
        blit("Teapot", POT_SPOT, TABLE_TOP + 5, False, TABLEWARE)
        return
    pot = spot("Teapot")
    pouring = POUR <= clock < POURED
    x, y = POT_LIFT
    pyxel.blt(x - 8, y - 8, pot.bank, pot.x, pot.y, 16, 16, CLEAR_KEY, rotate=30 if pouring else 0, scale=TABLEWARE)
    if pouring:
        pyxel.line(SPOUT[0], SPOUT[1], GUEST_CUP, TABLE_TOP - 9, BROWN)
        pyxel.line(SPOUT[0] + 1, SPOUT[1], GUEST_CUP + 1, TABLE_TOP - 9, BROWN)


def second_cup(clock: int) -> None:
    draw_parlour(True, 7, 3, clock)
    reaching = POUR - 8 <= clock < POURED + 8 or PUSH <= clock < PUSHED
    face = "Mrs Odd" if clock < READ else "Mrs Odd reach" if reaching else "Mrs Odd glad"
    blit(face, *ODD_SEAT, False, CLOSE)
    for move in (PIP_ARRIVES, PIP_SITS):
        act(move, clock)
    seat(CHAIRS[0])
    if clock >= SAT:
        blit("Pip idle", *PIP_SEAT, True, CLOSE)
        seat(CHAIRS[1])
    table()
    if clock < READ:
        blit("Card", ODD_SEAT[0] + 24, TABLE_TOP - 2, False, CLOSE)
    blit("Teacup", HER_CUP, TABLE_TOP + 1, False, TABLEWARE)
    blit("Music box" if clock // 8 % 2 else "Music box turn", BOX_SPOT, TABLE_TOP + 1, False, TABLEWARE)
    notes(BOX_SPOT, TABLE_TOP - 34, clock, NOTE_EVERY + 4)
    act(GUEST_SETS, clock)
    if clock >= SET_CUP + 12:
        cup = CUP_SLIDES.place(clock) if clock >= PUSH else (GUEST_CUP, TABLE_TOP + 1)
        blit("Teacup", *cup, False, TABLEWARE)
        if clock >= POURED:
            tea_steam(cup[0] - 3, TABLE_TOP - 14, clock)
    teapot(clock)
    heart = spot("Heart")
    for beat in range(3):
        rise = clock - PUSHED - beat * 12
        if 0 < rise < 50:
            sway = round(pyxel.sin(rise * 8) * 4)
            pyxel.blt(150 + sway, 110 - rise, heart.bank, heart.x, heart.y, 8, 8, CLEAR_KEY)


HOME_MOVES = (Move(RUN_CYCLE, 6, (-8, QUAY_Y), (128, QUAY_Y), 0, FRONT_DOOR_OPENS, 0, False, PROP),)


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    if FRONT_DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, BLACK)


KNOCK = Shot(
    230,
    doorstep,
    (),
    ("A KNOCK AT THE DOOR.", "A TUNE SHE HAS NOT HEARD IN YEARS."),
    "T200 Q100 @3 V110 O2 @ENV1{127,6,0} L16 C R C R R4 C R C",
)
HOMECOMING = Shot(
    180,
    home,
    HOME_MOVES,
    ("PROMISE KEPT.", "FURNACE COLD. PIP CLOCKS OFF."),
    "T120 Q100 @1 V40 O6 R2 R4 R8 L32 C",
)
OUTRO = Cutscene(
    (
        Shot(
            170,
            cold_forge,
            HIGH_MOVES,
            ("IRONMAW IS BEATEN. HIS FIRE IS OUT.", "THE PARCEL IS NOT EVEN SINGED."),
            "T240 Q100 @1 V80 O5 L32 CEG>CEG>C4",
        ),
        Shot(
            180,
            waiting,
            (),
            ("7:00. ONE CUP OF TEA. ONE CHAIR.", "SHE THOUGHT EVERYONE FORGOT."),
            "T150 Q100 @0 V44 O5 @ENV1{127,24,0} R8 L8 [G R]7",
        ),
        KNOCK,
        Shot(
            225,
            second_cup,
            (),
            ("LOVE, OSKAR. SEE YOU IN SPRING.", "SHE POURS A SECOND CUP."),
            "T120 Q100 @3 V24 O6 R2 R4 R8 C4",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
