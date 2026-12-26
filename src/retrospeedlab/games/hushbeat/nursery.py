import pyxel

from retrospeedlab.games.hushbeat.cast import HERO, bird, blit, notes
from retrospeedlab.games.hushbeat.palette import BONE, DUSK, FOG, GOLD, INK, NIGHT, ORANGE, PINK, PLUM, RED, WOOD

FLOOR = 168
WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT = 24, 56, 64, 52
SILL = (WINDOW_X + WINDOW_WIDTH // 2, WINDOW_Y + WINDOW_HEIGHT + 6)
CHAIR_X = 160
DOOR_X, DOOR_Y, DOOR_WIDTH = 214, 92, 30
TABLE_X, TABLE_TOP = 108, 140
NIGHT_FRAMES = 60
WAIL_EVERY = 10


def window(moon_x: int) -> None:
    pyxel.rect(WINDOW_X - 4, WINDOW_Y - 4, WINDOW_WIDTH + 8, WINDOW_HEIGHT + 8, WOOD)
    pyxel.rect(WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT, NIGHT)
    pyxel.clip(WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT)
    pyxel.circ(moon_x, WINDOW_Y + 16, 7, BONE)
    pyxel.circ(moon_x + 3, WINDOW_Y + 14, 6, NIGHT)
    for star in range(6):
        pyxel.pset(WINDOW_X + star * 11 % WINDOW_WIDTH, WINDOW_Y + 6 + star * 7 % 30, FOG)
    pyxel.clip()
    pyxel.rect(WINDOW_X + WINDOW_WIDTH // 2 - 1, WINDOW_Y, 3, WINDOW_HEIGHT, WOOD)
    for side in (WINDOW_X - 8, WINDOW_X + WINDOW_WIDTH):
        pyxel.rect(side, WINDOW_Y - 6, 8, WINDOW_HEIGHT + 10, PINK)
        pyxel.line(side + 3, WINDOW_Y - 6, side + 3, WINDOW_Y + WINDOW_HEIGHT + 3, RED)
    pyxel.rect(WINDOW_X - 8, SILL[1], WINDOW_WIDTH + 16, 4, WOOD)


def room(moon_x: int, door_open: bool) -> None:
    pyxel.cls(DUSK)
    for x in range(0, pyxel.width, 12):
        pyxel.line(x, 0, x, FLOOR, PLUM)
    window(moon_x)
    pyxel.rect(DOOR_X - 3, DOOR_Y - 3, DOOR_WIDTH + 6, FLOOR - DOOR_Y + 3, INK)
    pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, FLOOR - DOOR_Y, INK if door_open else WOOD)
    if door_open:
        pyxel.rect(DOOR_X + 4, DOOR_Y + 4, DOOR_WIDTH - 8, FLOOR - DOOR_Y - 4, NIGHT)
    pyxel.dither(0.25)
    pyxel.circ(TABLE_X + 9, TABLE_TOP - 14, 22, GOLD)
    pyxel.dither(1.0)
    pyxel.rect(TABLE_X, TABLE_TOP, 18, 3, WOOD)
    pyxel.rect(TABLE_X + 7, TABLE_TOP + 3, 4, FLOOR - TABLE_TOP - 3, WOOD)
    pyxel.rect(TABLE_X + 7, TABLE_TOP - 8, 4, 8, BONE)
    pyxel.tri(TABLE_X + 1, TABLE_TOP - 8, TABLE_X + 17, TABLE_TOP - 8, TABLE_X + 9, TABLE_TOP - 18, GOLD)
    pyxel.rect(0, FLOOR, pyxel.width, pyxel.height - FLOOR, WOOD)
    pyxel.line(0, FLOOR, pyxel.width, FLOOR, ORANGE)
    for x in range(0, pyxel.width, 32):
        pyxel.line(x, FLOOR + 1, x, pyxel.height, INK)


def chair(name: str, clock: int, rate: int) -> None:
    lean = round(pyxel.sin(clock * rate) * 3)
    pyxel.line(CHAIR_X - 18, FLOOR - 1, CHAIR_X + 18, FLOOR - 1 + lean // 2, WOOD)
    pyxel.rect(CHAIR_X - 16 + lean, FLOOR - 50, 4, 46, WOOD)
    blit(name, CHAIR_X + lean, FLOOR - 4, False, HERO)


def wail(clock: int) -> None:
    if clock // WAIL_EVERY % 2:
        return
    x, y = CHAIR_X + 10, FLOOR - 22
    for spread in (-6, 0, 6):
        pyxel.line(x, y + spread // 2, x + 6, y + spread, RED)


def moon(clock: int) -> int:
    return WINDOW_X + 8 + clock % NIGHT_FRAMES * (WINDOW_WIDTH - 8) // NIGHT_FRAMES


LULL_FROM, ASLEEP_FROM = 20, 120


def lullaby(clock: int) -> None:
    room(WINDOW_X + 46, False)
    singing = clock >= LULL_FROM
    bird(SILL[0], SILL[1], 1, singing and clock // 8 % 2 == 0, clock)
    notes(SILL[0] + 6, SILL[1] - 12, clock - LULL_FROM, (18, 12), 2)
    chair("Amaro joy" if clock >= ASLEEP_FROM else "Amaro", clock, 3)


def sleepless(clock: int) -> None:
    room(moon(clock), False)
    chair("Amaro yawn" if clock // 30 % 3 == 2 else "Amaro cry", clock, 9)
    wail(clock)
