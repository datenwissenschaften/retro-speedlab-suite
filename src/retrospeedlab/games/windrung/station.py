import pyxel

from retrospeedlab.games.windrung.palette import (
    DEEP,
    EARTH,
    GOLD,
    INK,
    MIST,
    NIGHT,
    PALE,
    SKY,
    SLATE,
    STEEL,
    STRAW,
    WHITE,
)

WALL_FLOOR = 170
RIVET_EVERY = 16
WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT = 28, 64, 64, 60
DESK_X, DESK_TOP, DESK_WIDTH = 176, 136, 72
LAMP_X, LAMP_Y = 128, 52
DIAL_X, DIAL_Y = 222, 120


def sea(top: int, clock: int) -> None:
    pyxel.rect(0, top, pyxel.width, pyxel.height - top, DEEP)
    for y in range(top + 4, pyxel.height, 6):
        drift = (clock // 2 + y * 7) % 32
        for x in range(-drift, pyxel.width, 32):
            pyxel.line(x, y, x + 9, y, SKY)


def outpost(x: int, ground: int, scale: int, lit: bool, clock: int) -> None:
    pyxel.tri(x - 20 * scale, ground, x + 20 * scale, ground, x, ground - 10 * scale, SLATE)
    pyxel.rect(x - 9 * scale, ground - 22 * scale, 18 * scale, 14 * scale, STEEL)
    pyxel.tri(x - 11 * scale, ground - 22 * scale, x + 11 * scale, ground - 22 * scale, x, ground - 29 * scale, SLATE)
    pyxel.line(x + 5 * scale, ground - 26 * scale, x + 5 * scale, ground - 40 * scale, MIST)
    blink = clock // 12 % 2
    pyxel.circ(x + 5 * scale, ground - 40 * scale, scale, GOLD if blink else WHITE)
    pyxel.rect(x - 5 * scale, ground - 18 * scale, 6 * scale, 5 * scale, GOLD if lit else NIGHT)
    if lit:
        pyxel.circ(x - 2 * scale, ground - 15 * scale, scale, INK)


def walls() -> None:
    pyxel.cls(STEEL)
    pyxel.rect(0, 0, pyxel.width, 40, SLATE)
    for y in (44, WALL_FLOOR - 6):
        for x in range(RIVET_EVERY // 2, pyxel.width, RIVET_EVERY):
            pyxel.pset(x, y, MIST)
    for x in range(0, pyxel.width, 64):
        pyxel.line(x, 40, x, WALL_FLOOR, SLATE)
    pyxel.rect(0, WALL_FLOOR, pyxel.width, pyxel.height - WALL_FLOOR, SLATE)
    pyxel.line(0, WALL_FLOOR, pyxel.width, WALL_FLOOR, MIST)


def window_frame() -> None:
    pyxel.rectb(WINDOW_X - 4, WINDOW_Y - 4, WINDOW_WIDTH + 8, WINDOW_HEIGHT + 8, SLATE)
    pyxel.rectb(WINDOW_X - 3, WINDOW_Y - 3, WINDOW_WIDTH + 6, WINDOW_HEIGHT + 6, NIGHT)
    pyxel.rect(WINDOW_X + WINDOW_WIDTH // 2 - 1, WINDOW_Y, 2, WINDOW_HEIGHT, NIGHT)
    for x, y in ((0, 0), (WINDOW_WIDTH, 0), (0, WINDOW_HEIGHT), (WINDOW_WIDTH, WINDOW_HEIGHT)):
        pyxel.circ(WINDOW_X + x, WINDOW_Y + y, 2, MIST)


def outside(clock: int) -> None:
    pyxel.clip(WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT)
    pyxel.rect(WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT, PALE)
    for ring in range(3):
        sweep = (clock // 2 + ring * 40) % 120
        pyxel.circ(WINDOW_X + sweep - 20, WINDOW_Y + 10 + ring * 22, 9, WHITE)
    pyxel.clip()


def desk(clock: int) -> None:
    pyxel.rect(DESK_X, DESK_TOP, DESK_WIDTH, 4, EARTH)
    pyxel.rect(DESK_X + 4, DESK_TOP + 4, 4, WALL_FLOOR - DESK_TOP - 4, EARTH)
    pyxel.rect(DESK_X + DESK_WIDTH - 8, DESK_TOP + 4, 4, WALL_FLOOR - DESK_TOP - 4, EARTH)
    pyxel.rect(DIAL_X - 14, DESK_TOP - 26, 32, 26, NIGHT)
    pyxel.circ(DIAL_X, DIAL_Y, 8, STRAW)
    swing = 220 + pyxel.sin(clock * 5) * 25
    pyxel.line(DIAL_X, DIAL_Y, DIAL_X + pyxel.cos(swing) * 6, DIAL_Y + pyxel.sin(swing) * 6, INK)
    pyxel.rect(DIAL_X + 10, DIAL_Y - 6, 4, 2, GOLD if clock // 20 % 2 else SLATE)


def lamp(clock: int) -> None:
    sway = round(pyxel.sin(clock * 2) * 3)
    pyxel.line(LAMP_X, 40, LAMP_X + sway, LAMP_Y, NIGHT)
    pyxel.tri(LAMP_X + sway - 8, LAMP_Y + 6, LAMP_X + sway + 8, LAMP_Y + 6, LAMP_X + sway, LAMP_Y, SLATE)
    pyxel.circ(LAMP_X + sway, LAMP_Y + 7, 2, GOLD)


def interior(clock: int) -> None:
    walls()
    outside(clock)
    window_frame()
    desk(clock)
    lamp(clock)
