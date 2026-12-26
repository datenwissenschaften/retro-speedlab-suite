import pyxel

from retrospeedlab.games.hushbeat.cast import HERO, PROP, act, bird, blit, notes, walker
from retrospeedlab.games.hushbeat.nursery import CHAIR_X, DOOR_WIDTH, DOOR_X, FLOOR, SILL, WINDOW_X, chair, room
from retrospeedlab.games.hushbeat.palette import FOG
from retrospeedlab.games.hushbeat.sheet import FONT
from retrospeedlab.games.shared.font import write

STILL_MOON = WINDOW_X + 20
JUNO_AT = (SILL[0] + 12, FLOOR)
ENTRY = walker((DOOR_X + DOOR_WIDTH // 2, FLOOR), JUNO_AT, (16, 80))
DOOR_SHUT, PLACED, SINGS, LOOKS_UP = 44, 84, 108, 140
PIE_FROM, PIE_GIVEN = 60, 110
PIE_START, PIE_END = (CHAIR_X + 20, FLOOR - 22), (JUNO_AT[0] + 10, FLOOR - 20)
HOPS = (124, 142)
# The outro's captions sit on top, so the room moves down a little.
LOWER = 12


def alone(clock: int) -> None:
    pyxel.camera(0, -LOWER)
    room(STILL_MOON, False)
    chair("Amaro sad", clock, 2)


def standing(clock: int) -> None:
    hop = 3 if any(start <= clock < start + 8 for start in HOPS) else 0
    blit("Juno side", JUNO_AT[0], JUNO_AT[1] - hop, True, HERO)


def wind(clock: int) -> None:
    pyxel.camera(0, -LOWER)
    room(STILL_MOON, clock < DOOR_SHUT)
    if clock >= PLACED:
        wobble = round(pyxel.sin(clock * 9) * 2) if clock >= SINGS else 0
        bird(SILL[0], SILL[1] + wobble, PROP, clock >= SINGS and clock // 8 % 2 == 0, clock - PLACED)
        notes(SILL[0] + 6, SILL[1] - 12, clock - SINGS, (20, 6), 2)
    chair("Amaro" if clock >= LOOKS_UP else "Amaro sad", clock, 2)
    if clock >= ENTRY.finish:
        blit("Juno side", *JUNO_AT, True, HERO)
    act(ENTRY, clock)


def gift(clock: int) -> None:
    pyxel.camera(0, -LOWER)
    room(STILL_MOON, False)
    bird(SILL[0], SILL[1], PROP, clock // 8 % 2 == 0 and clock < PIE_FROM, 0)
    chair("Amaro joy", clock, 1)
    for z in range(clock // 30 + 1):
        rise = clock - z * 30
        if rise < 60:
            write(FONT, CHAIR_X + 6 + rise // 6, FLOOR - 40 - rise // 2, "Z", FOG, 1)
    standing(clock)
    if clock < PIE_FROM:
        return
    done = min(clock - PIE_FROM, PIE_GIVEN - PIE_FROM)
    span = PIE_GIVEN - PIE_FROM
    x = PIE_START[0] + (PIE_END[0] - PIE_START[0]) * done // span
    y = PIE_START[1] + (PIE_END[1] - PIE_START[1]) * done // span - 12 * done * (span - done) // (span * span)
    blit("Pie", x, y, False, PROP)
    for puff in range(3):
        rise = (clock + puff * 9) % 27
        pyxel.pset(x - 3 + puff * 3 + rise // 9, y - 8 - rise // 2, FOG)
