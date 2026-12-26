import pyxel

from retrospeedlab.games.hushbeat.cast import HERO, LAB_INK, PROP, blit, note, notes, walker
from retrospeedlab.games.hushbeat.palette import BONE, GOLD, INK, NIGHT, PINK, PLUM, SLATE
from retrospeedlab.games.hushbeat.workshop import ROOM
from retrospeedlab.games.shared.lab import (
    FRONT_DOOR_WIDTH,
    FRONT_DOOR_X,
    FRONT_DOOR_Y,
    QUAY_Y,
    draw_lab_front,
    front_window,
)

STAGE_FLOOR = 150
MAESTRO_AT = (172, STAGE_FLOOR)
JUNO_AT = (84, 174)
CROWN_HELD = (JUNO_AT[0], JUNO_AT[1] - 40)
SHAKES_UNTIL, BATON_FALLS = 60, (12, 40)
SONGS, FIRST_SONG, SONG_EVERY, SONG_SPEED = 12, 36, 10, 3
WALK_IN = walker((-10, QUAY_Y), (FRONT_DOOR_X + FRONT_DOOR_WIDTH // 2, QUAY_Y), (0, 96))
DOOR_OPENS, LIGHT_ON = 96, 116
SINGING_ROOMS = (2, 5, 11, 14, 17, 20, 23)


def stage() -> None:
    pyxel.cls(INK)
    for x in range(0, pyxel.width, 16):
        pyxel.rect(x, 40, 12, STAGE_FLOOR - 40, PLUM)
        pyxel.line(x + 3, 40, x + 3, STAGE_FLOOR, PINK)
    pyxel.rect(0, STAGE_FLOOR, pyxel.width, pyxel.height - STAGE_FLOOR, SLATE)
    pyxel.line(0, STAGE_FLOOR, pyxel.width, STAGE_FLOOR, GOLD)
    pyxel.dither(0.3)
    pyxel.tri(JUNO_AT[0] - 10, 40, JUNO_AT[0] + 10, 40, JUNO_AT[0], JUNO_AT[1], GOLD)
    pyxel.tri(JUNO_AT[0] - 40, JUNO_AT[1], JUNO_AT[0] + 40, JUNO_AT[1], JUNO_AT[0], 40, GOLD)
    pyxel.dither(1.0)


def crown(clock: int) -> None:
    stage()
    shake = (clock // 2 % 2 * 2 - 1) * 2 if clock < SHAKES_UNTIL else 0
    blit("Maestro angry", MAESTRO_AT[0] + shake, MAESTRO_AT[1], False, HERO)
    fall = max(0, min(clock, BATON_FALLS[1]) - BATON_FALLS[0])
    blit("Baton", MAESTRO_AT[0] + 30, 96 + fall * 2, fall % 8 < 4, PROP)
    blit("Juno down", *JUNO_AT, False, HERO)
    blit("Crown", CROWN_HELD[0], CROWN_HELD[1], False, PROP)
    for song in range(SONGS):
        flown = clock - FIRST_SONG - song * SONG_EVERY
        if flown < 0:
            continue
        turn = song * 137 - 90
        x = CROWN_HELD[0] + round(pyxel.cos(turn) * flown * SONG_SPEED)
        y = CROWN_HELD[1] - 10 + round(pyxel.sin(turn) * flown * SONG_SPEED) - flown
        note(x, y, (GOLD, BONE, PINK)[song % 3])


def home(clock: int) -> None:
    draw_lab_front(ROOM if clock >= LIGHT_ON else 0, LAB_INK, clock)
    for index, number in enumerate(SINGING_ROOMS):
        x, y = front_window(number)
        notes(x + 9, y, (clock + index * 23) % 120, (40, 2), 1)
    if clock >= LIGHT_ON:
        x, y = front_window(ROOM)
        notes(x + 9, y, clock - LIGHT_ON, (16, 6), 1)
    if DOOR_OPENS <= clock < LIGHT_ON:
        pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, NIGHT)
    if WALK_IN.shown(clock):
        x, y = WALK_IN.place(clock)
        blit(WALK_IN.name(clock), x, y, False, PROP)
        blit("Pie", x + 6, y - 14, False, PROP)
