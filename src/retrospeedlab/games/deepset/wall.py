import pyxel

from retrospeedlab.games.deepset.cast import HERO, LAB_INK, blit, ring
from retrospeedlab.games.deepset.palette import ASH, BONE, GOLD, INK, NIGHT, PINE, PLUM, SAND, STONE, TEAL, UMBER
from retrospeedlab.games.shared.lab import draw_bricks

# Frames at which the motif's notes fall (T150, an eighth is 12 frames): Tam taps the first bar, Ivy the second.
TAM_TAPS = (0, 24, 36, 48, 72, 84)
IVY_TAPS = (96, 120, 132, 144)
KNOCK_FRAMES = 6
FLOOR = 176
WALL_X, WALL_WIDTH = 120, 16
TAP_Y = 156
NEAR = 3
BED_WALL = 60
SIT_UP = 96
BLINK_EVERY, BLINK_FRAMES = 50, 4


def knocking(taps: tuple[int, ...], clock: int) -> bool:
    return any(0 <= clock - tap < KNOCK_FRAMES for tap in taps)


def ivy_side(left: int) -> None:
    pyxel.rect(left, 0, pyxel.width - left, FLOOR, TEAL)
    for x in range(left + 8, pyxel.width, 24):
        pyxel.rect(x, 0, 4, FLOOR, PINE)
    pyxel.rect(left, FLOOR, pyxel.width - left, pyxel.height - FLOOR, UMBER)


def shared_wall(x: int) -> None:
    pyxel.rect(x, 0, WALL_WIDTH, pyxel.height, STONE)
    for y in range(4, pyxel.height, 10):
        pyxel.line(x + 2 + y % 3, y, x + WALL_WIDTH - 4, y, ASH)


def night() -> None:
    pyxel.dither(0.5)
    pyxel.rect(0, 0, pyxel.width, pyxel.height, INK)
    pyxel.dither(1.0)


def taps(clock: int) -> None:
    pyxel.cls(INK)
    draw_bricks(LAB_INK, 0, 0, WALL_X, FLOOR)
    pyxel.rect(0, FLOOR, WALL_X, pyxel.height - FLOOR, UMBER)
    ivy_side(WALL_X)
    night()
    shared_wall(WALL_X)
    blit("Tam knock" if knocking(TAM_TAPS, clock) else "Tam stand", WALL_X - 13, FLOOR, False, NEAR)
    blit("Ivy reach" if knocking(IVY_TAPS, clock) else "Ivy", WALL_X + WALL_WIDTH + 13, FLOOR, True, NEAR)
    for tap in TAM_TAPS:
        ring(WALL_X - 1, TAP_Y, clock - tap)
    for tap in IVY_TAPS:
        ring(WALL_X + WALL_WIDTH, TAP_Y, clock - tap)


def bedroom(clock: int, up: bool) -> None:
    pyxel.cls(INK)
    ivy_side(BED_WALL)
    pyxel.rect(196, 56, 36, 40, NIGHT)
    pyxel.circ(214, 70, 6, GOLD)
    pyxel.circ(217, 68, 5, NIGHT)
    pyxel.rectb(196, 56, 36, 40, SAND)
    night()
    shared_wall(BED_WALL - WALL_WIDTH)
    pyxel.rect(BED_WALL + 2, 144, 16, 8, BONE)
    if up:
        blit("Ivy reach" if knocking(IVY_TAPS, clock) else "Ivy", BED_WALL + 14, 154, True, HERO)
    else:
        pyxel.circ(BED_WALL + 10, 144, 5, UMBER)
        pyxel.circ(BED_WALL + 11, 146, 3, SAND)
        closed = clock % BLINK_EVERY < BLINK_FRAMES
        for eye in (BED_WALL + 10, BED_WALL + 13):
            pyxel.line(eye, 146, eye + (1 if closed else 0), 146, NIGHT)
    pyxel.rect(BED_WALL, 150, 100, 14, PLUM)
    pyxel.line(BED_WALL, 152, BED_WALL + 99, 152, BONE)
    pyxel.rect(BED_WALL - 2, 164, 104, 5, UMBER)
    pyxel.rect(BED_WALL + 98, 136, 5, 33, UMBER)


def quiet(clock: int) -> None:
    bedroom(clock, False)


def tapping(clock: int) -> None:
    bedroom(clock, clock >= SIT_UP)
    for tap in (*TAM_TAPS, *IVY_TAPS):
        if tap >= SIT_UP:
            ring(BED_WALL - WALL_WIDTH // 2, TAP_Y - 20, clock - tap)
        elif 0 <= clock - tap < KNOCK_FRAMES:
            pyxel.circb(BED_WALL - WALL_WIDTH // 2, TAP_Y - 20, 2, ASH)
