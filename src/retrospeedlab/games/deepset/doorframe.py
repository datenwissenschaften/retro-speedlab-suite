import pyxel

from retrospeedlab.games.deepset.cast import CLOSE, IVY_WALK, STRIDE, TAM_WALK, act, crack, mark, person
from retrospeedlab.games.deepset.palette import BONE, INK, NIGHT, PINE, SAND, TEAL, UMBER
from retrospeedlab.games.shared.cutscene import Move

FLOOR = 176
JAMB_X, JAMB_WIDTH, OPENING = 96, 10, 44
LINTEL = 56
MARKS = tuple(FLOOR - 40 + 6 * age for age in range(7))
TAM_MARK = FLOOR - 48
CRACK_X = JAMB_X + JAMB_WIDTH // 2
GROW = (24, 96)
SHAKE = 2
MEND = (60, 120)
IVY_X = 126
BIRTHDAY_MOVES = (
    person(IVY_WALK, (236, FLOOR), (IVY_X, FLOOR), (0, 60), CLOSE),
    person(("Ivy",), (IVY_X, FLOOR), (IVY_X - 1, FLOOR), (60, 100), CLOSE),
    person(("Ivy reach",), (IVY_X, FLOOR), (IVY_X - 1, FLOOR), (100, 140), CLOSE),
    Move(("Ivy",), STRIDE, (IVY_X, FLOOR), (IVY_X, FLOOR), 140, 172, 14, True, CLOSE),
    person(("Ivy",), (IVY_X, FLOOR), (IVY_X - 1, FLOOR), (172, 255), CLOSE),
)
FRIGHT_MOVES = (
    person(("Ivy",), (IVY_X + 40, FLOOR), (IVY_X + 39, FLOOR), (0, 44), CLOSE),
    person(IVY_WALK, (IVY_X + 40, FLOOR), (IVY_X + 90, FLOOR), (44, 84), CLOSE),
    person(("Ivy",), (IVY_X + 91, FLOOR), (IVY_X + 90, FLOOR), (84, 255), CLOSE),
)
MEND_MOVES = (
    person(TAM_WALK, (-20, FLOOR), (JAMB_X - 18, FLOOR), (0, MEND[0]), CLOSE),
    person(("Tam knock",), (JAMB_X - 18, FLOOR), (JAMB_X - 18, FLOOR), (MEND[0], MEND[1]), CLOSE),
    person(("Tam stand",), (JAMB_X - 18, FLOOR), (JAMB_X - 18, FLOOR), (MEND[1], 255), CLOSE),
    person(IVY_WALK, (236, FLOOR), (IVY_X, FLOOR), (0, 70), CLOSE),
    person(("Ivy",), (IVY_X, FLOOR), (IVY_X - 1, FLOOR), (70, 130), CLOSE),
    person(("Ivy reach",), (IVY_X, FLOOR), (IVY_X - 1, FLOOR), (130, 170), CLOSE),
)
IVY_HOPS = (
    Move(("Ivy",), STRIDE, (IVY_X, FLOOR), (IVY_X, FLOOR), 170, 200, 14, True, CLOSE),
    person(("Ivy",), (IVY_X, FLOOR), (IVY_X - 1, FLOOR), (200, 255), CLOSE),
)


def frame_room(night: bool) -> None:
    pyxel.cls(TEAL)
    for x in range(8, pyxel.width, 24):
        pyxel.rect(x, 0, 4, FLOOR, PINE)
    pyxel.rect(0, FLOOR, pyxel.width, pyxel.height - FLOOR, UMBER)
    pyxel.line(0, FLOOR, pyxel.width, FLOOR, SAND)
    pyxel.rect(JAMB_X, LINTEL, JAMB_WIDTH * 2 + OPENING, FLOOR - LINTEL, SAND)
    pyxel.rect(JAMB_X + JAMB_WIDTH, LINTEL + JAMB_WIDTH, OPENING, FLOOR - LINTEL - JAMB_WIDTH, NIGHT)
    pyxel.line(JAMB_X + JAMB_WIDTH - 1, LINTEL + JAMB_WIDTH, JAMB_X + JAMB_WIDTH - 1, FLOOR, BONE)
    if night:
        pyxel.dither(0.4)
        pyxel.rect(0, 0, pyxel.width, pyxel.height, INK)
        pyxel.dither(1.0)
    for y in MARKS:
        mark(JAMB_X + 1, y, INK)


def birthday(clock: int) -> None:
    frame_room(False)
    for move in BIRTHDAY_MOVES:
        act(move, clock)


def fright(clock: int) -> None:
    shaking = GROW[0] <= clock < GROW[1]
    pyxel.camera(clock % 2 * SHAKE if shaking else 0, 0)
    frame_room(True)
    top = FLOOR - max(0, min(GROW[1], clock) - GROW[0]) * (FLOOR - LINTEL) // (GROW[1] - GROW[0])
    crack(CRACK_X, FLOOR, top, INK)
    crack(CRACK_X + 1, FLOOR, top, INK)
    pyxel.camera()
    for move in FRIGHT_MOVES:
        act(move, clock)


def mended(clock: int) -> None:
    frame_room(False)
    healed = max(0, min(MEND[1], clock) - MEND[0]) * (FLOOR - LINTEL) // (MEND[1] - MEND[0])
    crack(CRACK_X, FLOOR, LINTEL + healed, INK)
    crack(CRACK_X + 1, FLOOR, LINTEL + healed, INK)
    pyxel.rect(CRACK_X - 3, LINTEL, 7, healed, BONE)
    for y in MARKS:
        mark(JAMB_X + 1, y, INK)
    if clock >= MEND[1] + 40:
        pyxel.rect(JAMB_X - 1, TAM_MARK - 1, JAMB_WIDTH + 2, 2, INK)
    for move in (*MEND_MOVES, *IVY_HOPS):
        act(move, clock)
