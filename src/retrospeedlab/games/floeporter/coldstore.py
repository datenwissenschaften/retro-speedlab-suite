import pyxel

from retrospeedlab.games.floeporter.cast import WIDE, act, blit, breath, move
from retrospeedlab.games.floeporter.palette import FROST, INK, NIGHT, PLANK, RED, ROPE, SLATE, STONE, WHITE, WOOD
from retrospeedlab.games.floeporter.sheet import FONT
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.font import text_width, write
from retrospeedlab.games.shared.lab import DOOR_WIDTH, DOOR_X, DOOR_Y, FLOOR_Y, PIPE_Y, LabInk, draw_lab_room

ROOM = 18
LAB_INK = LabInk(FONT, INK, STONE, NIGHT, ROPE, PLANK, WHITE, FROST, NIGHT, ROPE, WOOD)
CRATE_SIZE = 16 * WIDE
STACK = ((88, FLOOR_Y), (120, FLOOR_Y))
STACK_TOP = (104, FLOOR_Y - CRATE_SIZE)
BOARD_X, BOARD_Y, BOARD_WIDTH, BOARD_HEIGHT = 92, 46, 50, 24
TALLY = "LOST: 0"
ICICLE_EVERY, DRIP_TRIP = 22, 70
DOOR_SHUT, WALKED, HEAVED, LANDED = 40, 56, 80, 84
CARRY_LIFT = 28
ILKA_IN = (166, FLOOR_Y)
ILKA_STOP = (150, FLOOR_Y)
STORE_MOVES = (
    move(("Ilka side", "Ilka walk"), ILKA_IN, ILKA_STOP, (0, WALKED)),
    Move(("Ilka cheer",), 4, ILKA_STOP, ILKA_STOP, WALKED, HEAVED + 6, 0, False, WIDE),
    Move(("Ilka front",), 4, ILKA_STOP, ILKA_STOP, HEAVED + 6, 124, 0, False, WIDE),
    Move(("Ilka side",), 4, ILKA_STOP, ILKA_STOP, 124, 150, 0, True, WIDE),
    Move(("Ilka front",), 4, ILKA_STOP, ILKA_STOP, 150, 256, 0, False, WIDE),
)
CRATE_ARC = Move(
    ("Crate",), 4, (ILKA_STOP[0], ILKA_STOP[1] - CARRY_LIFT), STACK_TOP, WALKED + 8, HEAVED, 30, False, WIDE
)


def labelled(x: int, y: int, scale: int, number: str) -> None:
    blit("Crate", x, y, False, scale)
    size, glyph = 16 * scale, max(1, scale // 2)
    width, height = text_width(number, glyph) + 4 * glyph, 9 * glyph
    left, top = x - width // 2, y - size // 2 - height // 2
    pyxel.rect(left, top, width, height, WHITE)
    pyxel.rectb(left, top, width, height, NIGHT)
    write(FONT, left + 2 * glyph, top + glyph, number, NIGHT, glyph)


def icicles(clock: int) -> None:
    top = PIPE_Y + 6
    for x in range(8, pyxel.width, ICICLE_EVERY):
        length = 4 + x * 7 % 6
        pyxel.tri(x, top, x + 4, top, x + 2, top + length, FROST)
        pyxel.pset(x + 1, top, WHITE)
        drop = (clock * 2 + x * 5) % DRIP_TRIP
        if drop < FLOOR_Y - top - length:
            pyxel.pset(x + 2, top + length + drop, FROST)


def board(clock: int) -> None:
    pyxel.rect(BOARD_X - 2, BOARD_Y - 2, BOARD_WIDTH + 4, BOARD_HEIGHT + 4, WOOD)
    pyxel.rect(BOARD_X, BOARD_Y, BOARD_WIDTH, BOARD_HEIGHT, SLATE)
    write(FONT, BOARD_X + (BOARD_WIDTH - text_width(TALLY, 1)) // 2, BOARD_Y + 4, TALLY, WHITE, 1)
    pyxel.line(BOARD_X + 6, BOARD_Y + 16, BOARD_X + 6 + min(36, max(0, clock - LANDED)), BOARD_Y + 16, RED)


def frost(clock: int) -> None:
    pyxel.dither(0.25)
    pyxel.rect(0, PIPE_Y + 6, pyxel.width, 14, WHITE)
    pyxel.dither(1.0)
    icicles(clock)


def cold_store(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    frost(clock)
    board(clock)
    if clock < DOOR_SHUT:
        pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, FLOOR_Y - DOOR_Y, INK)
    for x, y in STACK:
        blit("Crate", x, y, False, WIDE)
    if clock >= HEAVED:
        blit("Crate", *STACK_TOP, False, WIDE)
    if HEAVED <= clock < HEAVED + 10:
        for side in (-1, 1):
            pyxel.circ(STACK_TOP[0] + side * (20 + clock - HEAVED), STACK_TOP[1] - 2, 3, FROST)
    for each in STORE_MOVES:
        act(each, clock)
    if clock < WALKED + 8:
        x, y = STORE_MOVES[0].place(clock) if clock < WALKED else ILKA_STOP
        blit("Crate", x, y - CARRY_LIFT, False, WIDE)
    act(CRATE_ARC, clock)
    if clock >= HEAVED + 6:
        breath(ILKA_STOP[0] + 4, ILKA_STOP[1] - 24, clock)
