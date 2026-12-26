import pyxel

from retrospeedlab.games.shared.cutscene import Move, Shot
from retrospeedlab.games.windrung.cast import CLOSE, HERO, act, blit, letter, notes
from retrospeedlab.games.windrung.office import FLOAT, seated, station_room
from retrospeedlab.games.windrung.palette import GOLD, PALE, SLATE, WHITE
from retrospeedlab.games.windrung.station import (
    DESK_TOP,
    DESK_X,
    WALL_FLOOR,
)

DAD_SPOT = (150, WALL_FLOOR)
READ_AT = (138, 140)
ARRIVES, LOOKS_UP, TURNS = 40, 96, 120
WALK_TO = 36
NOTE_EVERY = 16
PAPER = (DESK_X + 10, DESK_TOP - 3)
LANDS, READS, LAUGHS, WRITES = 30, 40, 110, 150


def alone(clock: int) -> None:
    station_room(clock, None)
    seated(clock)


def harp_window(clock: int) -> None:
    rise = max(0, 90 - clock * 2) if clock >= ARRIVES else 90
    station_room(clock, rise)
    notes(FLOAT[0] + 20, FLOAT[1] - 10, clock - ARRIVES, NOTE_EVERY, 3)
    if clock < LOOKS_UP:
        seated(clock)
        return
    walked = min(WALK_TO, max(0, clock - TURNS))
    step = clock // 6 % 2 if 0 < walked < WALK_TO else 0
    blit("Dad", DAD_SPOT[0] - walked, DAD_SPOT[1] - step, False, CLOSE)


DROP = Move(("Letter",), 6, (FLOAT[0] + 20, FLOAT[1] - 6), (PAPER[0] + 10, PAPER[1]), 0, LANDS, 30, False, HERO)


def scribble(clock: int) -> None:
    pyxel.rect(PAPER[0], PAPER[1] - 2, 24, 4, WHITE)
    written = max(0, clock - WRITES)
    for row in range(3):
        length = min(20, max(0, written - row * 20))
        if length:
            pyxel.line(PAPER[0] + 2, PAPER[1] - 1 + row, PAPER[0] + 1 + length, PAPER[1] - 1 + row, SLATE)


def reply(clock: int) -> None:
    station_room(clock, 0)
    act(DROP, clock)
    if LANDS <= clock < READS:
        blit("Letter", PAPER[0] + 10, PAPER[1], False, HERO)
    if clock < READS:
        blit("Dad", *DAD_SPOT, False, CLOSE)
    elif clock < LAUGHS:
        blit("Dad photo", *DAD_SPOT, False, CLOSE)
        letter(*READ_AT, 24, 16)
    elif clock < WRITES:
        hop = abs(round(pyxel.sin(clock * 12) * 3))
        blit("Dad laugh", DAD_SPOT[0], DAD_SPOT[1] - hop, False, CLOSE)
    else:
        blit("Dad", DAD_SPOT[0] + 10, DAD_SPOT[1], True, CLOSE)
        scribble(clock)
        pen = PAPER[0] + 3 + (clock * 3) % 20
        pyxel.line(pen, PAPER[1] - 8, pen + 2, PAPER[1] - 1, GOLD)
    if clock >= LAUGHS:
        for spark in range(3):
            rise = (clock - LAUGHS + spark * 12) % 36
            pyxel.pset(DAD_SPOT[0] - 20 + spark * 20, DAD_SPOT[1] - 64 - rise, PALE)


HARP_SHOT = Shot(
    220,
    harp_window,
    (),
    ("A SONG ON THE WIND. A HARP.", "A BALLOON AT THE WINDOW."),
    "T120 Q100 @3 V20 O6 @GLI1{-300,60} L2 C",
)
