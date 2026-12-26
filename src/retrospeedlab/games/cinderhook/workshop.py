import pyxel

from retrospeedlab.games.cinderhook.cast import HERO, LAB_INK, PROP, WALK, blit, flick, flick_move, walker
from retrospeedlab.games.cinderhook.draw import recolor
from retrospeedlab.games.cinderhook.palette import BONE, CYAN, DUSK, GOLD, GREEN, INK, NIGHT, ORANGE, PINK, RED, WOOD
from retrospeedlab.games.cinderhook.sheet import FONT
from retrospeedlab.games.cinderhook.sparkle import bloom, clock_face
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.font import write
from retrospeedlab.games.shared.lab import (
    DOOR_WIDTH,
    DOOR_X,
    DOOR_Y,
    FLOOR_Y,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    WINDOW_X,
    WINDOW_Y,
    draw_lab_room,
)

ROOM = 7
SKY_BOTTOM = 34
BED = (74, FLOOR_Y)
RACK_X, RACK_TOP = 96, FLOOR_Y - 22
RACK_COLORS = (RED, GOLD, CYAN, PINK, RED)
GIFT = (136, FLOOR_Y - 8)
POPS = ((50, 196, 16), (110, 120, 12))
FLARE = 12
SNORE_EVERY = 32
WAKES, STANDS, LEAVES, GONE = 40, 58, 72, 124
TOWER_X = WINDOW_X + WINDOW_WIDTH // 2
WAKE_MOVES = (
    Move(("Flick air",), 4, BED, BED, WAKES, STANDS, 14, False, HERO),
    walker(WALK, BED, (DOOR_X + DOOR_WIDTH // 2, FLOOR_Y), (LEAVES, GONE)),
)


def open_room(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    pyxel.rect(0, 0, pyxel.width, SKY_BOTTOM, NIGHT)
    for x in range(0, pyxel.width, 16):
        bite = x * 7 % 5 * 2
        pyxel.rect(x, SKY_BOTTOM, 16, bite, NIGHT)
    for star in range(24):
        pyxel.pset(star * 53 % pyxel.width, star * 29 % (SKY_BOTTOM - 4), GOLD if (clock // 9 + star) % 7 else BONE)
    pyxel.rect(RACK_X - 4, RACK_TOP + 12, 36, 4, WOOD)
    pyxel.rect(RACK_X - 4, FLOOR_Y - 4, 36, 4, WOOD)
    for index, color in enumerate(RACK_COLORS):
        recolor(((GREEN, color),))
        blit("Rocket", RACK_X + index * 7, FLOOR_Y - 4, False, PROP)
        pyxel.pal()
    pyxel.rect(GIFT[0] - 6, GIFT[1], 12, 8, WOOD)
    blit("Rocket", GIFT[0], GIFT[1], False, HERO)


def flare(clock: int) -> int:
    return 4 if any(0 <= clock - at < FLARE for at, _, _ in POPS) else 2


def room(clock: int) -> None:
    open_room(clock)
    for at, x, y in POPS:
        bloom((x, y), clock - at, 14, (GOLD, ORANGE))
    flick("Flick doze", (BED[0], BED[1] + clock // 24 % 2), False, HERO, clock, flare(clock))
    for snore in range(clock // SNORE_EVERY + 1):
        rise = clock - snore * SNORE_EVERY
        if rise < SNORE_EVERY * 2:
            write(FONT, BED[0] + 10 + rise // 4, BED[1] - 44 - rise // 2, "Z", BONE, 1)


def clock_window(minute: int) -> None:
    pyxel.rect(WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT, NIGHT)
    pyxel.rect(TOWER_X - 12, WINDOW_Y + 20, 24, WINDOW_HEIGHT - 20, DUSK)
    pyxel.tri(TOWER_X - 14, WINDOW_Y + 20, TOWER_X + 14, WINDOW_Y + 20, TOWER_X, WINDOW_Y + 4, DUSK)
    clock_face(TOWER_X, WINDOW_Y + 32, 10, minute)


def late(clock: int) -> None:
    open_room(clock)
    clock_window(54 if clock < 20 else 55)
    if clock >= GONE - 30:
        pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, FLOOR_Y - DOOR_Y, INK)
    if clock < WAKES:
        flick("Flick doze", BED, False, HERO, clock, 2)
    for move in WAKE_MOVES:
        flick_move(move, clock, 5)
    if STANDS <= clock < LEAVES:
        flick("Flick stand", BED, False, HERO, clock, 5)
