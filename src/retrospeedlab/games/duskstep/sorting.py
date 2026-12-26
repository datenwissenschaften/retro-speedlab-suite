from retrospeedlab.games.duskstep.cast import CLOSE, HERO, PROP, SOCKS, blit, notes
from retrospeedlab.games.duskstep.lodge import (
    BOX_SPOT,
    LAB_INK,
    SILL,
    SORT_DESK_TOP,
    cubby_spot,
    lodge,
    shoebox,
    sorting_desk,
    sorting_wall,
)
from retrospeedlab.games.duskstep.palette import MOON, SUN
from retrospeedlab.games.shared.cutscene import Shot
from retrospeedlab.games.shared.lab import FLOOR_Y

LETTERS, LETTER_EVERY, LETTER_FLIGHT = 24, 6, 18
SINGS, ECHOES = (8, 120), (128, 232)
VESPER_DESK = (162, FLOOR_Y)


def letter_flight(letter: int, clock: int) -> None:
    since = clock - letter * LETTER_EVERY
    if not 0 <= since < LETTER_FLIGHT:
        return
    x, y = cubby_spot(letter)
    start = (156, SORT_DESK_TOP - 22)
    lift = 30 * since * (LETTER_FLIGHT - since) // LETTER_FLIGHT**2 * 4
    blit(
        "Letter",
        start[0] + (x - start[0]) * since // LETTER_FLIGHT,
        start[1] + (y - start[1]) * since // LETTER_FLIGHT - lift,
        False,
        PROP,
    )


def sorting(clock: int) -> None:
    filled = sum(1 for letter in range(LETTERS) if clock - letter * LETTER_EVERY >= LETTER_FLIGHT)
    sorting_wall(filled, clock)
    busy = clock < LETTERS * LETTER_EVERY + LETTER_FLIGHT
    pose = SOCKS[clock // LETTER_EVERY % 2] if busy else "Vesper striding"
    blit(pose, 180, SORT_DESK_TOP + 8, True, CLOSE)
    sorting_desk()
    blit("Post bag", 226, SORT_DESK_TOP + 4, False, HERO)
    for letter in range(LETTERS):
        letter_flight(letter, clock)


def singing(clock: int) -> None:
    lodge(clock, LAB_INK, True)
    shoebox(*BOX_SPOT, False)
    perch = "Magpie singing" if ECHOES[0] <= clock < ECHOES[1] and clock // 6 % 2 else "Magpie perched"
    blit(perch, *SILL, clock < ECHOES[0], HERO)
    surprised = ECHOES[0] <= clock < ECHOES[0] + 16
    pose = "Vesper socks jumping" if surprised else "Vesper striding"
    blit(pose, VESPER_DESK[0], VESPER_DESK[1] - surprised * 6, True, HERO)
    notes(VESPER_DESK[0] - 8, VESPER_DESK[1] - 36, SINGS, clock, SUN)
    notes(SILL[0] + 10, SILL[1] - 30, ECHOES, clock, MOON)


SORTING = Shot(
    180,
    sorting,
    (),
    ("HER FIRST NIGHT ON THE JOB:", "EVERY LETTER TO ITS DOOR BY DAWN."),
    "T240 Q100 @3 V24 O6 L32 [C R]8",
)
SINGING = Shot(
    240,
    singing,
    (),
    ("SHE SINGS AS SHE SORTS.", "A MAGPIE ON THE SILL SINGS BACK."),
    "T240 Q100 @1 V20 O6 L32 E",
)
