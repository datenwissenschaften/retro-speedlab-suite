from dataclasses import replace

import pyxel

from retrospeedlab.games.duskstep.cast import CLOSE, FLAPS, HERO, PROP, SITTING, STRIDE, blit, leap, notes
from retrospeedlab.games.duskstep.hall import FIRST_DOOR, LODGERS, SHUT, door_spot, draw_hall
from retrospeedlab.games.duskstep.lodge import LAB_INK, shoebox
from retrospeedlab.games.duskstep.palette import BRICK, CREAM, INK, MOON, ROOF, ROSE, STONE
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import FLOOR_Y

DAWN = replace(LAB_INK, brick=BRICK, mortar=ROOF, shine=CREAM, sky=MOON)
STEP_SEAT = (66, FLOOR_Y - 8)
BOX_REST = (96, FLOOR_Y)
PERCH = (104, 80)
LANDS, SONG, DROPS, BUTTON_DROPS, STANDS = 48, (25, 225), 150, 176, 196
OPEN_EVERY, FIRST_OPEN = 7, 12
CARD_SLIDES, CARD_READ = 120, 150
HEART_EVERY = 9
WAIT, PAN = 190, 40


def wall_clock(clock: int) -> None:
    pyxel.circ(32, 60, 12, STONE)
    pyxel.circ(32, 60, 10, CREAM)
    pyxel.line(32, 60, 32, 52, INK)
    pyxel.line(32, 60, 35, 65, INK)
    if clock // 30 % 2:
        pyxel.pset(32, 60, ROSE)


def sitting(clock: int, box: bool, scroll: int) -> None:
    draw_hall(scroll, SHUT, LAB_INK, clock)
    pyxel.camera(scroll, 0)
    wall_clock(clock)
    blit("Parcel", STEP_SEAT[0] + 22, STEP_SEAT[1] + 8, False, PROP)
    if box:
        shoebox(*BOX_REST, False)
    pyxel.camera()


def waiting(clock: int) -> None:
    scroll = PAN * (WAIT - clock) // WAIT
    sitting(clock, False, scroll)
    blit(SITTING[clock // 30 % len(SITTING)], STEP_SEAT[0] - scroll, STEP_SEAT[1], False, HERO)


RETURN_MOVES = (
    Move(FLAPS, 6, (280, 40), PERCH, 0, LANDS, -20, True, HERO),
    Move(SITTING, 30, STEP_SEAT, STEP_SEAT, 0, STANDS, 0, False, HERO),
    Move(("Vesper striding",), STRIDE, STEP_SEAT, (78, FLOOR_Y), STANDS, 240, 0, False, HERO),
)


def returned(clock: int) -> None:
    sitting(clock, clock >= DROPS + 16, 0)
    if clock >= LANDS:
        singing = SONG[0] <= clock < SONG[1] and clock // 6 % 2
        blit("Magpie singing" if singing else "Magpie perched", *PERCH, True, HERO)
        notes(PERCH[0] - 14, PERCH[1] - 30, (LANDS, SONG[1]), clock, MOON)
    if DROPS <= clock < DROPS + 16:
        fall = (clock - DROPS) ** 2 // 3
        shoebox(BOX_REST[0], min(BOX_REST[1], PERCH[1] + 12 + fall), False)
    if clock >= BUTTON_DROPS:
        y = min(FLOOR_Y - 2, PERCH[1] + 8 + (clock - BUTTON_DROPS) ** 2 // 3)
        blit("Button", 84, y, False, PROP)
        if clock // 8 % 2:
            pyxel.pset(86, y - 6, CREAM)


def opened(clock: int) -> tuple[int, ...]:
    order = sorted(range(1, LODGERS + 1), key=lambda number: door_spot(number, 0)[0])
    timing = {number: clock - FIRST_OPEN - rank * OPEN_EVERY for rank, number in enumerate(order)}
    return tuple(timing[number] if timing[number] >= 0 else -1 for number in range(1, LODGERS + 1))


WELCOME_MOVES = (
    Move(("Vesper shoes striding",), STRIDE, (60, FLOOR_Y), (60, FLOOR_Y), 0, CARD_READ, 0, False, HERO),
    Move(("Card",), STRIDE, (FIRST_DOOR + 52, FLOOR_Y), (80, FLOOR_Y), CARD_SLIDES, CARD_READ, 0, False, PROP),
    leap((60, FLOOR_Y), (60, FLOOR_Y), (CARD_READ, CARD_READ + 20), 24, HERO),
    Move(("Vesper shoes striding",), STRIDE, (60, FLOOR_Y), (60, FLOOR_Y), CARD_READ + 20, 220, 0, False, HERO),
)


def welcome(clock: int) -> None:
    doors = opened(clock)
    draw_hall(0, doors, DAWN, clock)
    for number, since in enumerate(doors, start=1):
        x, y = door_spot(number, 0)
        if 0 <= since < 40:
            blit("Heart", x + 12, y + 4 - since // 2, False, PROP)
    if clock >= CARD_READ:
        blit("Card", 128, 112, False, CLOSE)
        for beat in range((clock - CARD_READ) // HEART_EVERY):
            rise = clock - CARD_READ - beat * HEART_EVERY
            if rise < 50:
                blit("Heart", 108 + beat * 13 % 40, 84 - rise // 2, False, PROP)
