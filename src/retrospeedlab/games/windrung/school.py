import pyxel

from retrospeedlab.games.windrung.cast import CLOSE, PROP, blit, rain
from retrospeedlab.games.windrung.palette import BRICK, EARTH, GOLD, INK, MIST, NIGHT, PALE, SLATE, STRAW, WHITE
from retrospeedlab.games.windrung.stagecraft import (
    EMPTY,
    LIT,
    ROWS_Y,
    SEAT_PITCH,
    audience,
    chair,
    curtains,
    spotlight,
)
from retrospeedlab.games.windrung.station import outpost, sea

CARDBOARD_STARS = ((60, 46), (92, 30), (170, 34), (200, 52), (128, 26))
STAGE_FLOOR = 150
BOB_EVERY = 24
HALL_CUT = 96
FLASH_EVERY = 36


def cardboard_star(x: int, y: int, clock: int) -> None:
    sway = round(pyxel.sin(clock * 4 + x * 9) * 2)
    pyxel.line(x, 0, x + sway, y - 4, STRAW)
    x += sway
    pyxel.tri(x - 5, y + 1, x + 5, y + 1, x, y - 6, GOLD)
    pyxel.tri(x - 5, y - 2, x + 5, y - 2, x, y + 5, GOLD)
    pyxel.pset(x, y - 1, WHITE)


def stage(clock: int) -> None:
    pyxel.cls(NIGHT)
    for x, y in CARDBOARD_STARS:
        cardboard_star(x, y, clock)
    pyxel.rect(0, STAGE_FLOOR, pyxel.width, 26, EARTH)
    for x in range(-8, pyxel.width + 16, 24):
        pyxel.line(x, STAGE_FLOOR, x - 10, STAGE_FLOOR + 25, BRICK)
    pyxel.line(0, STAGE_FLOOR + 25, pyxel.width, STAGE_FLOOR + 25, GOLD)
    spotlight(128, STAGE_FLOOR, 40, PALE)
    bob = abs(round(pyxel.sin(clock * 180 / BOB_EVERY) * 4))
    blit("Nina moon up" if clock // BOB_EVERY % 2 else "Nina moon", 128, STAGE_FLOOR + 4 - bob, False, CLOSE)
    curtains(clock)
    audience(STAGE_FLOOR + 36, clock, -1)


def hall(clock: int) -> None:
    pyxel.cls(NIGHT)
    pyxel.rect(56, 10, 144, 64, SLATE)
    pyxel.rect(64, 18, 128, 56, INK)
    for left in (64, 172):
        pyxel.rect(left, 18, 20, 56, BRICK)
        pyxel.line(left + 6, 18, left + 6, 73, EARTH)
        pyxel.line(left + 13, 18, left + 13, 73, EARTH)
    pyxel.rect(64, 18, 128, 6, BRICK)
    spotlight(128, 74, 18, PALE)
    blit("Nina moon" if clock // 24 % 2 else "Nina moon up", 128, 72, False, PROP)
    pyxel.rect(56, 74, 144, 4, EARTH)
    for row, y in enumerate(ROWS_Y):
        empty = EMPTY[1] if row == EMPTY[0] else -1
        audience(y, clock + row * 11, empty)
    x = 12 + EMPTY[1] * SEAT_PITCH
    pyxel.dither(LIT + clock // 8 % 2 * 0.1)
    pyxel.circ(x, ROWS_Y[EMPTY[0]], 16, STRAW)
    pyxel.dither(1.0)
    chair(x, ROWS_Y[EMPTY[0]] + 8)
    pyxel.rect(x - 4, ROWS_Y[EMPTY[0]] + 2, 9, 5, MIST)


def storm_station(clock: int) -> None:
    pyxel.cls(NIGHT)
    for puff in range(9):
        x = (puff * 41 + clock // 2) % (pyxel.width + 60) - 30
        pyxel.elli(x - 30, 10 + puff * 13 % 50, 70, 26, SLATE)
    if clock % FLASH_EVERY < 3:
        pyxel.line(190, 0, 176, 40, WHITE)
        pyxel.line(176, 40, 186, 52, WHITE)
        pyxel.line(186, 52, 168, 96, WHITE)
    sea(150, clock)
    outpost(128, 156, 2, True, clock)
    rain(clock, 0, 200)


def hall_then_station(clock: int) -> None:
    if clock < HALL_CUT:
        hall(clock)
    else:
        storm_station(clock - HALL_CUT)
