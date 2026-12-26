import pyxel

from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Move, Shot
from retrospeedlab.games.shared.lab import FLOOR_Y, draw_lab_room
from retrospeedlab.games.zenith_rush.backdrop import draw_backdrop
from retrospeedlab.games.zenith_rush.cast import CLOSE, LAB_INK, STRIDE, act, blit, notes, pose
from retrospeedlab.games.zenith_rush.hangar import DASH_TOP, SHIP_SPOT, cradle, dashboard, photo, ship
from retrospeedlab.games.zenith_rush.palette import WHITE, YELLOW
from retrospeedlab.games.zenith_rush.porch import DECK_Y, ada, porch, telescope
from retrospeedlab.games.zenith_rush.skies import big_guns, zenith
from retrospeedlab.games.zenith_rush.themes import THEMES

ROOM = 3
SHINES = ((100, 112), (128, 120), (110, 140), (122, 104))
STEPS_BACK, ADMIRE = 120, 140
HANDS_OVER, HELD, PLAYS = 50, 90, 110
PARRY_SPOT = (66, DECK_Y)
SALUTES = 70
COCKPIT_SCALE = 5
WHISTLE_SCALE = 2
GIVEN, TAKEN = (108, 150), (84, 146)

POLISH_MOVES = (
    Move(("Parry polish", "Parry idle"), STRIDE, (72, FLOOR_Y), (72, FLOOR_Y), 0, STEPS_BACK, 0, False, CLOSE),
    Move(("Parry idle",), STRIDE, (72, FLOOR_Y), (56, FLOOR_Y), STEPS_BACK, ADMIRE, 6, False, CLOSE),
    Move(("Parry idle",), STRIDE, (56, FLOOR_Y), (56, FLOOR_Y), ADMIRE, 255, 0, False, CLOSE),
)


def hangar(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    cradle()
    ship(*SHIP_SPOT, 3)
    x, y = SHINES[clock // 16 % len(SHINES)]
    size = 3 - abs(clock % 16 - 8) // 3
    pyxel.line(x - size, y, x + size, y, WHITE)
    pyxel.line(x, y - size, x, y + size, YELLOW)


def stargazing(clock: int) -> None:
    porch(clock)
    telescope((clock // 2 % 3 - 1) * 2, clock)
    ada("Ada look", True)


WHISTLE_MOVES = (
    pose(("Parry idle",), PARRY_SPOT, (0, HELD), CLOSE),
    pose(("Parry polish",), PARRY_SPOT, (HELD, 255), CLOSE),
    Move(("Whistle",), STRIDE, GIVEN, TAKEN, HANDS_OVER, HELD, 18, False, WHISTLE_SCALE),
)


def whistle(clock: int) -> None:
    porch(clock)
    ada("Ada give" if clock < HELD else "Ada look", True)
    for move in WHISTLE_MOVES:
        act(move, clock)
    if clock < HANDS_OVER:
        blit("Whistle", *GIVEN, False, WHISTLE_SCALE)
    if clock >= HELD:
        blit("Whistle", TAKEN[0], TAKEN[1] - clock // 10 % 2, False, WHISTLE_SCALE)
        notes(TAKEN[0] + 4, TAKEN[1] - 16, clock - PLAYS, 16)


def cockpit(clock: int) -> None:
    draw_backdrop(THEMES[2], clock * 2, 160, clock)
    salute = "Parry salute" if clock >= SALUTES else "Parry idle"
    blit(salute, 128, DASH_TOP + 28, False, COCKPIT_SCALE)
    swing = round(pyxel.sin(clock * 5) * 4)
    pyxel.line(56, 12, 56 + swing, 40, WHITE)
    blit("Whistle", 56 + swing, 54, False, WHISTLE_SCALE)
    dashboard(clock)


INTRO = Cutscene(
    (
        Shot(
            180,
            hangar,
            POLISH_MOVES,
            ("ROOM 3, THE ROOF HANGAR.", "PARRY POLISHES THE SMALLEST SHIP."),
            "T240 Q100 @1 V40 O7 L32 C E C E R8 C E C E",
        ),
        Shot(
            170,
            photo,
            (),
            ("THE SWIFTLET WAS ADA'S ONCE.", "SHE FLEW IT BEFORE ANYONE."),
            "T240 Q100 @3 V60 O5 L32 C R16 C",
        ),
        Shot(
            180,
            stargazing,
            (),
            ("ADA IS 80 NOW. HER HANDS SHAKE.", "SHE STILL WATCHES THE SKY."),
            "T200 Q100 @0 V50 O6 L16 E R B R O7 E4",
        ),
        Shot(
            200,
            whistle,
            (),
            ("SHE NEVER REACHED THE TOP.", "SO SHE GAVE PARRY HER WHISTLE."),
            "T150 Q90 @0 V80 @VIB1{10,6,30} R1 R8 O6 L8 C E G4",
        ),
        Shot(
            180,
            cockpit,
            (),
            ("PARRY PROMISED: THE ZENITH.", "SHE WILL WHISTLE OVER THE RADIO."),
            "T240 Q100 @3 V50 O6 L64 C R C @1 O5 L16 A",
        ),
        Shot(
            190,
            big_guns,
            (),
            ("EVERYONE ELSE GOT BIG GUNS.", "PARRY GOT A PEASHOOTER AND A RING."),
            "T120 Q100 @3 V90 O1 @ENV1{127,60,40} C2",
        ),
        Shot(
            200,
            zenith,
            (),
            ("THE ZENITH GUARDS THE TOP OF THE SKY.", "IT SHOOTS. PARRY SENDS THE SHOTS BACK."),
            "T120 Q100 @2 V90 O3 @GLI1{-600,90} C2",
        ),
    ),
    CAPTIONS_BELOW,
)
