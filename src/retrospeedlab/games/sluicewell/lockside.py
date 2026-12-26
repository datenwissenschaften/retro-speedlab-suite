import pyxel

from retrospeedlab.games.shared.lab import (
    FLOOR_Y,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    WINDOW_X,
    WINDOW_Y,
    draw_lab_room,
)
from retrospeedlab.games.sluicewell.canal import LAB_INK, bank, gate, lock_house, rain, storm, water
from retrospeedlab.games.sluicewell.cast import FIGURE, blit
from retrospeedlab.games.sluicewell.narrowboat import ROOF, STERN, bob, deck_spot, narrowboat
from retrospeedlab.games.sluicewell.palette import FOAM, INK, NIGHT, RUST, SAND, SLATE, SPRAY

ROOM = 10
STOVE_X, STOVE_TOP = 96, 142
FIRE_LIT, STEAMING = 96, 120
FLASH = 72
HOUSE_X, CANAL_TOP = 190, 150
BOAT_X, BOAT_WATER = 24, 164
SHAKE_FROM, SHAKE_TO, WAVE_FROM = 96, 124, 132


def stove(lit: bool, clock: int) -> None:
    pyxel.rect(STOVE_X + 10, 20, 6, STOVE_TOP - 20, INK)
    pyxel.rect(STOVE_X - 2, STOVE_TOP, 32, 4, SLATE)
    pyxel.rect(STOVE_X, STOVE_TOP + 4, 28, FLOOR_Y - STOVE_TOP - 4, INK)
    pyxel.rect(STOVE_X + 8, STOVE_TOP + 9, 12, 9, RUST if lit else NIGHT)
    if lit:
        pyxel.rect(STOVE_X + 10, STOVE_TOP + 12 - clock // 5 % 2, 8, 6, SAND)
    pyxel.rect(STOVE_X + 8, STOVE_TOP + 13, 12, 1, INK)


def kettle_room(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    pyxel.clip(WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT)
    rain(clock, 12 + clock // 8, WINDOW_Y + WINDOW_HEIGHT)
    pyxel.clip()
    stove(clock >= FIRE_LIT, clock)
    if clock >= STEAMING:
        for puff in range(3):
            rise = (clock - STEAMING + puff * 10) % 30
            pyxel.pset(STOVE_X + 2 - rise // 4, STOVE_TOP - 10 - rise, FOAM)


def canal_in_rain(clock: int) -> None:
    storm(clock, CANAL_TOP, FLASH)
    pyxel.rect(0, CANAL_TOP - 22, pyxel.width, 22, NIGHT)
    for tree in range(0, pyxel.width, 26):
        pyxel.elli(tree - 4, CANAL_TOP - 34 - tree * 7 % 12, 30, 26, INK)
    window = lock_house(HOUSE_X, CANAL_TOP, True, clock)
    blit("Kettle", window[0] + 8, window[1] + 12, False, 1)
    water(CANAL_TOP + clock // 60, clock, 3 + clock // 20)
    rain(clock, 20 + clock // 2, pyxel.height)
    bank(186, 0, pyxel.width)


def millrace(clock: int) -> None:
    storm(clock, BOAT_WATER, -1)
    bank(BOAT_WATER - 52, 196, pyxel.width)
    for x in (198, 227):
        gate(x, BOAT_WATER - 44, BOAT_WATER + 6, 29)
    waterline = BOAT_WATER + bob(clock)
    narrowboat(BOAT_X, waterline, True, clock)
    blit(
        "Dot wave" if clock >= WAVE_FROM and clock // 12 % 2 else "Dot",
        *deck_spot(BOAT_X, waterline, STERN),
        False,
        FIGURE,
    )
    x, y = deck_spot(BOAT_X, waterline, ROOF)
    shaking = SHAKE_FROM <= clock < SHAKE_TO
    blit(
        "Biscuit wag" if clock // (2 if shaking else 10) % 2 else "Biscuit",
        x + shaking * (clock % 2 * 2 - 1),
        y,
        False,
        FIGURE,
    )
    if shaking:
        for drop in range(6):
            pyxel.pset(x - 12 + drop * 5, y - 14 - (clock + drop * 3) % 8, SPRAY)
    water(waterline + 2, clock, 6)
    rain(clock, 40, pyxel.height)
