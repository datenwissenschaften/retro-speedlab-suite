import pyxel

from retrospeedlab.games.embercairn.arena import draw_flame, draw_ground
from retrospeedlab.games.embercairn.bossview import draw_tide
from retrospeedlab.games.embercairn.cast import HERO, PROP, SHIVER, blit, breath, notes
from retrospeedlab.games.embercairn.creep import burst
from retrospeedlab.games.embercairn.draw import faded, glow, solid, sprite, tinted
from retrospeedlab.games.embercairn.intro_scenes import ROOM, STOVE_X
from retrospeedlab.games.embercairn.kitchen import LAB_INK, stove
from retrospeedlab.games.embercairn.palette import DUSK, EMBER, FLAME, INK
from retrospeedlab.games.embercairn.winter import frosted_window
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import (
    DOOR_WIDTH,
    DOOR_X,
    DOOR_Y,
    FLOOR_BOTTOM,
    FLOOR_Y,
    draw_lab_room,
)

TIDE, HEARTH = (128, 92), (128, 150)
BURNS, BANKS, EMBERS, EMBER_TRIP, FLAMES = 90, 70, 10, 40, 6
SHUFFLE = Move(SHIVER, 16, (167, FLOOR_Y), (64, FLOOR_Y), 20, 150, 0, True, HERO)
DOOR_SHUTS, SOL_SEAT = 160, (64, FLOOR_Y)
OPENS, ENTERS, STREAM, STREAM_TRIP, CATCHES = 6, 30, 14, 70, 110
WICK_WALK = Move(("Wick play",), 4, (167, FLOOR_Y), (150, FLOOR_Y), ENTERS, 80, 0, True, HERO)


def ash_tide(clock: int) -> None:
    pyxel.cls(INK)
    draw_ground(6, 0)
    glow(*HEARTH, 22 + clock // 8 % 3, EMBER, 0.08)
    sprite("Hearth", HEARTH[0] - 8, HEARTH[1] - 10, clock // 10 % 2 == 1)
    if clock < BURNS:
        sink = clock * 24 // BURNS
        faded(min(1.0, (BURNS - clock) / 40))
        pyxel.clip(0, 0, pyxel.width, TIDE[1] + 14)
        if clock % 2:
            tinted(FLAME)
        draw_tide(TIDE[0], TIDE[1] + sink, DUSK, FLAME, clock)
        pyxel.pal()
        pyxel.clip()
        solid()
        for lick in range(FLAMES):
            draw_flame(TIDE[0] - 30 + lick * 12, TIDE[1] + 8 - (clock + lick * 7) % 14 + sink, clock + lick)
        for spark in range(4):
            burst(TIDE[0] - 30 + spark * 20, TIDE[1] - 4 + spark % 2 * 10, (clock + spark * 5) % 12)
    for ember in range(EMBERS):
        trip = clock - BANKS - ember * 8
        if 0 <= trip < EMBER_TRIP:
            x = TIDE[0] - 36 + ember * 8 + (HEARTH[0] - TIDE[0] + 36 - ember * 8) * trip // EMBER_TRIP
            y = TIDE[1] + (HEARTH[1] - 10 - TIDE[1]) * trip // EMBER_TRIP - 20 * trip * (EMBER_TRIP - trip) // 400
            blit("Ember", x, y, False, PROP)
    cheer = clock > BANKS + EMBERS * 8 + EMBER_TRIP and clock // 8 % 2
    blit("Wick down", HEARTH[0] + 30, HEARTH[1] + 8 - cheer * 4, False, HERO)


def cold_kitchen(clock: int, heat: float) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    frosted_window(LAB_INK, 1.0 - heat, clock)
    faded(0.45 * (1 - heat))
    pyxel.rect(0, 0, pyxel.width, FLOOR_BOTTOM, INK)
    solid()
    stove(STOVE_X, FLOOR_Y, 1, heat, clock, 22)


def lonely(clock: int) -> None:
    cold_kitchen(clock, 0.0)
    if clock < DOOR_SHUTS:
        pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, FLOOR_Y - DOOR_Y, INK)
    x, y = SHUFFLE.place(clock)
    shiver = clock // 3 % 2 if clock >= SHUFFLE.finish else 0
    blit(SHUFFLE.name(clock), x + shiver, y, True, HERO)
    breath(x - 10, y - 24, clock, -1)


def stream(clock: int) -> None:
    for ember in range(STREAM):
        trip = clock - ENTERS - ember * STREAM_TRIP // STREAM
        if trip < 0 or clock - trip % STREAM_TRIP > CATCHES:
            continue
        trip %= STREAM_TRIP
        x = DOOR_X + 18 + (STOVE_X + 18 - DOOR_X - 18) * trip // STREAM_TRIP
        wave = round(pyxel.sin(trip * 9 + ember * 40) * 8)
        blit("Ember", x, FLOOR_Y - 44 + wave + trip * 22 // STREAM_TRIP, False, PROP)


def homecoming_stove(clock: int) -> None:
    heat = max(0.0, min(1.0, (clock - CATCHES) / 60))
    cold_kitchen(clock, heat)
    if OPENS <= clock:
        pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, FLOOR_Y - DOOR_Y, INK)
    glad = clock >= CATCHES + 50
    blit("Sol glad" if glad else "Sol cold 1", *SOL_SEAT, False, HERO)
    if clock >= ENTERS:
        x, y = WICK_WALK.place(clock)
        blit("Wick play", x, y - (clock // 6 % 2 if clock < WICK_WALK.finish else 0), True, HERO)
        notes(x - 14, y - 26, clock - ENTERS, 20)
    stream(clock)
