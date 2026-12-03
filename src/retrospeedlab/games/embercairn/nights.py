from retrospeedlab.games.embercairn.plans import MENHIR, ROCK, TUFT, Boss, NightPlan, Scenery, Waves


def scenery(*items: tuple[int, int, int]) -> tuple[Scenery, ...]:
    return tuple(Scenery(kind, x, y) for kind, x, y in items)


NIGHTS = (
    NightPlan(
        "BRACKEN FELL",
        "X LIGHTS A CAIRN. LURE THEM INTO IT",
        0,
        (128, 112),
        ((14, 56), (242, 150)),
        20,
        Waves(80, 2, (1, 0, 0), 0, 14),
        Boss("THE MOSSGAUNT", 32, 9, 0, 0, 0, False),
        scenery((ROCK, 40, 30), (TUFT, 70, 170), (TUFT, 200, 60), (ROCK, 210, 182), (TUFT, 100, 40), (MENHIR, 30, 140)),
    ),
    NightPlan(
        "HEATHER RISE",
        "LURCHERS LEAP. Z DASHES CLEAR",
        1,
        (60, 150),
        ((242, 40), (200, 194), (128, 14)),
        40,
        Waves(70, 2, (3, 1, 0), 0, 20),
        Boss("THE THORNWIFE", 60, 10, 210, 0, 0, False),
        scenery(
            (TUFT, 30, 40), (TUFT, 150, 120), (ROCK, 110, 70), (TUFT, 220, 110), (MENHIR, 180, 40), (TUFT, 90, 190)
        ),
    ),
    NightPlan(
        "DROWNED FEN",
        "EMBERS FADE IF LEFT TOO LONG",
        2,
        (196, 64),
        ((14, 180), (14, 40), (120, 194)),
        72,
        Waves(64, 3, (3, 1, 1), 1, 26),
        Boss("THE FENLURK", 96, 10, 0, 240, 2, False),
        scenery(
            (ROCK, 60, 100), (TUFT, 140, 160), (TUFT, 230, 170), (MENHIR, 100, 40), (ROCK, 170, 130), (TUFT, 40, 120)
        ),
    ),
    NightPlan(
        "CROWSCAR RIDGE",
        "A HIT SPILLS HALF THE EMBERS YOU CARRY",
        3,
        (128, 176),
        ((14, 30), (242, 30), (128, 14)),
        116,
        Waves(58, 3, (2, 2, 1), 1, 30),
        Boss("THE CROWMOTHER", 130, 11, 180, 0, 0, False),
        scenery(
            (MENHIR, 60, 90), (MENHIR, 196, 90), (ROCK, 128, 70), (TUFT, 30, 170), (TUFT, 226, 170), (ROCK, 90, 140)
        ),
    ),
    NightPlan(
        "GREYWATER SHORE",
        "A COLD CAIRN RELIGHTS FOR FREE",
        4,
        (40, 104),
        ((242, 40), (242, 168), (180, 194), (180, 14)),
        156,
        Waves(52, 4, (2, 2, 2), 2, 34),
        Boss("THE GREYSURGE", 190, 11, 170, 250, 2, False),
        scenery(
            (ROCK, 120, 50), (ROCK, 140, 160), (TUFT, 90, 110), (TUFT, 200, 100), (MENHIR, 70, 40), (TUFT, 60, 180)
        ),
    ),
    NightPlan(
        "THE LAST KNOLL",
        "THE DARK COMES FROM ALL FOUR CORNERS",
        5,
        (128, 104),
        ((14, 14), (242, 14), (14, 194), (242, 194)),
        210,
        Waves(48, 4, (3, 2, 2), 2, 38),
        Boss("THE KNOLLKING", 240, 12, 150, 240, 2, False),
        scenery(
            (MENHIR, 80, 60),
            (MENHIR, 176, 60),
            (MENHIR, 80, 150),
            (MENHIR, 176, 150),
            (TUFT, 128, 30),
            (TUFT, 128, 186),
        ),
    ),
    NightPlan(
        "THE ASH TIDE",
        "THE LAST DARK RISES. BURN IT DOWN",
        6,
        (128, 150),
        ((14, 20), (242, 20), (128, 14)),
        0,
        Waves(90, 2, (1, 0, 0), 2, 20),
        Boss("THE ASH TIDE", 255, 8, 220, 160, 3, True),
        scenery((ROCK, 40, 60), (ROCK, 216, 60), (TUFT, 60, 180), (TUFT, 196, 180), (MENHIR, 128, 90), (ROCK, 90, 120)),
    ),
)
LAST_NIGHT = len(NIGHTS) - 1
