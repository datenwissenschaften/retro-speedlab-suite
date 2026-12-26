import pyxel

from retrospeedlab.games.deepset.cast import HERO, LAB_INK, SMALL, STRIDE, TAM_WALK, act, blit, bucket, person
from retrospeedlab.games.deepset.palette import BONE, CLAY, GOLD, INK, NIGHT, RED, SAND, UMBER
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import draw_stars

GROUND = 80
HOLE_CENTER = (128, 196)
HOUSES = (
    (8, 30, RED),
    (44, 22, CLAY),
    (72, 34, RED),
    (112, 26, UMBER),
    (144, 30, CLAY),
    (180, 24, RED),
    (210, 36, UMBER),
)
WOBBLE_FROM = 100
EYES_FROM = 130
EYE_GAP = 16
PEBBLES = 12
EDGE, LEDGE_END = 120, 150
LIFT = (60, 100)
JUMP = (100, 140)
TAM_EDGE_MOVES = (
    person(TAM_WALK, (-10, EDGE), (LEDGE_END - 12, EDGE), (0, LIFT[0]), HERO),
    person(("Tam stand",), (LEDGE_END - 12, EDGE), (LEDGE_END - 11, EDGE), LIFT, HERO),
    Move(("Tam fall",), STRIDE, (LEDGE_END - 12, EDGE), (196, 260), JUMP[0], JUMP[1] + 30, 40, False, HERO),
)


def eyes(x: int, y: int, clock: int) -> None:
    if clock % 60 < 54:
        for eye in (x - EYE_GAP // 2, x + EYE_GAP // 2):
            pyxel.rect(eye - 2, y, 4, 3, GOLD)


def pebbles(left: int, right: int, top: int, clock: int, fall: int) -> None:
    for pebble in range(PEBBLES):
        x = left + pebble * 37 % (right - left)
        y = top + (clock * 2 + pebble * 23) % fall
        pyxel.line(x, y, x, y + 2, (SAND, BONE)[pebble % 2])


def town(clock: int) -> None:
    pyxel.cls(NIGHT)
    draw_stars(LAB_INK, 0, 0, pyxel.width, GROUND - 30, clock)
    sway = round(pyxel.sin(clock * 24)) if clock >= WOBBLE_FROM else 0
    for x, height, roof in HOUSES:
        x += sway
        pyxel.rect(x, GROUND - height, 28, height, SAND)
        pyxel.tri(x - 3, GROUND - height, x + 31, GROUND - height, x + 14, GROUND - height - 12, roof)
        pyxel.rect(x + 10, GROUND - height + 8, 8, 8, GOLD)
    pyxel.rect(0, GROUND, pyxel.width, pyxel.height - GROUND, UMBER)
    for y in range(GROUND + 12, pyxel.height, 18):
        pyxel.line(0, y, pyxel.width, y + 4, CLAY)
    width, height = 100 + clock * 2 // 3, 60 + clock // 3
    pyxel.elli(HOLE_CENTER[0] - width // 2, HOLE_CENTER[1] - height, width, height * 2, INK)
    pebbles(HOLE_CENTER[0] - width // 3, HOLE_CENTER[0] + width // 3, HOLE_CENTER[1] - height, clock, height)
    if clock >= EYES_FROM:
        eyes(HOLE_CENTER[0], HOLE_CENTER[1] - 14, clock)


def edge(clock: int) -> None:
    pyxel.cls(NIGHT)
    draw_stars(LAB_INK, 0, 0, pyxel.width, 60, clock)
    pyxel.rect(16, 70, 40, EDGE - 70, SAND)
    pyxel.tri(12, 70, 60, 70, 36, 54, RED)
    pyxel.rect(26, 84, 20, 16, GOLD)
    blit("Ivy", 36, 100, False, SMALL)
    pyxel.rect(0, EDGE, LEDGE_END, pyxel.height - EDGE, UMBER)
    pyxel.line(0, EDGE, LEDGE_END, EDGE, CLAY)
    pyxel.rect(LEDGE_END, EDGE, pyxel.width - LEDGE_END, pyxel.height - EDGE, INK)
    for move in TAM_EDGE_MOVES:
        act(move, clock)
    lifted = LIFT[0] <= clock < JUMP[0]
    for move in TAM_EDGE_MOVES:
        if move.shown(clock):
            x, y = move.place(clock)
            if lifted:
                bucket(x + 2, y - 26)
            else:
                bucket(x + 12, y - 2)
