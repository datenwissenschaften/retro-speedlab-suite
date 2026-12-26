import pyxel

from retrospeedlab.games.embercairn.bossview import draw_tide
from retrospeedlab.games.embercairn.cast import HERO, PROP, blit, breath, notes
from retrospeedlab.games.embercairn.creep import CENTER, draw_creep
from retrospeedlab.games.embercairn.fells import cairn, moor
from retrospeedlab.games.embercairn.intro_scenes import ROOM, STOVE_X
from retrospeedlab.games.embercairn.kitchen import LAB_INK, stove
from retrospeedlab.games.embercairn.palette import CLAY, DUSK, FLAME, INK, PEAT
from retrospeedlab.games.embercairn.winter import frosted_window
from retrospeedlab.games.shared.lab import FLOOR_Y, draw_lab_room

STOOL_X = 208
LACED, STANDS, PLAYS = 72, 92, 112
WICK_AT = 66
CALLED = 6
CALL_TRIP = 90
MOOR_FEET = 178
WICK_MOOR, CAIRN_MOOR = (78, MOOR_FEET), (184, MOOR_FEET)
DRIFT_TRIP, DRIFTERS = 100, 6
OLDEST_FIRE, SNUFF_TRIP = (164, MOOR_FEET), 40


def stool() -> None:
    pyxel.rect(STOOL_X - 12, FLOOR_Y - 18, 24, 4, CLAY)
    pyxel.line(STOOL_X - 12, FLOOR_Y - 18, STOOL_X + 11, FLOOR_Y - 18, INK)
    for leg in (STOOL_X - 10, STOOL_X + 7):
        pyxel.rect(leg, FLOOR_Y - 14, 3, 14, PEAT)
    blit("Bowl", STOOL_X, FLOOR_Y - 17, False, HERO)


def calling(x: int, y: int, since: int) -> None:
    for ember in range(min(CALLED, since // 14 + 1)):
        trip = (since + ember * CALL_TRIP // CALLED) % CALL_TRIP
        turn = trip * 4 + ember * 60
        blit("Ember", x + round(pyxel.cos(turn) * 22), y - 30 + round(pyxel.sin(turn) * 10), False, PROP)


def promise(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    frosted_window(LAB_INK, 1.0, clock)
    stove(STOVE_X, FLOOR_Y, 1, 0.0, clock, 22)
    stool()
    if clock < LACED:
        blit("Wick kneel", WICK_AT, FLOOR_Y - clock // 6 % 2, False, HERO)
    elif clock < STANDS:
        blit("Wick down", WICK_AT, FLOOR_Y - (clock - LACED) // 4 % 2 * 2, False, HERO)
    else:
        blit("Wick play", WICK_AT, FLOOR_Y, False, HERO)
    if clock >= PLAYS:
        notes(WICK_AT + 14, FLOOR_Y - 26, clock - PLAYS, 16)
        calling(WICK_AT, FLOOR_Y, clock - PLAYS)
    breath(WICK_AT + 14, FLOOR_Y - 20, clock, 1)


def old_fires(clock: int) -> None:
    moor(0, clock)
    cairn(*CAIRN_MOOR, True, clock)
    blit("Wick play", *WICK_MOOR, False, HERO)
    notes(WICK_MOOR[0] + 14, WICK_MOOR[1] - 26, clock, 18)
    for ember in range(DRIFTERS):
        trip = (clock + ember * DRIFT_TRIP // DRIFTERS) % DRIFT_TRIP
        x = CAIRN_MOOR[0] + (WICK_MOOR[0] + 8 - CAIRN_MOOR[0]) * trip // DRIFT_TRIP
        lift = 40 * trip * (DRIFT_TRIP - trip) // (DRIFT_TRIP * DRIFT_TRIP // 4)
        blit("Ember", x + ember % 3 * 4, CAIRN_MOOR[1] - 34 - lift + ember % 2 * 6, False, PROP)


def smothered(clock: int) -> None:
    moor(6, clock)
    cairn(*OLDEST_FIRE, True, clock)
    for ember in range(DRIFTERS):
        rise = (clock + ember * SNUFF_TRIP // DRIFTERS) % SNUFF_TRIP
        x = OLDEST_FIRE[0] - 24 + ember * 10
        blit("Ember" if rise < SNUFF_TRIP - 8 else "No warmth", x, OLDEST_FIRE[1] - 30 - rise, False, PROP)
    blink = clock % 50 < 4
    draw_tide(OLDEST_FIRE[0], OLDEST_FIRE[1] - 46 + clock // 16 % 2, DUSK, DUSK if blink else FLAME, clock)
    blit("Wick side", 52, MOOR_FEET, False, HERO)
    breath(66, MOOR_FEET - 20, clock, 1)


def creeping(clock: int) -> None:
    draw_creep(0, clock)
    x, y = CENTER[0] + 52, CENTER[1] - 6
    blit("Wick down", x, y + clock // 12 % 2, False, PROP)
