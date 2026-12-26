import pyxel

from retrospeedlab.games.deepset.below import eyes, pebbles
from retrospeedlab.games.deepset.cast import HERO, SMALL, STRIDE, act, blit, person
from retrospeedlab.games.deepset.palette import ASH, GOLD, INK, STONE
from retrospeedlab.games.shared.cutscene import Move

CAVE_WALL = 24
EYES_AT = (128, 170)
RISE = (50, 130)
DEEP, NEST_FLOOR = 300, 196
GNAW_EVERY, GNAW_SWAY = 4, 2
QUEEN = (128, 176)
QUEEN_TOP = QUEEN[1] - 88
LEDGE = (24, 80, 120)
GLOB_EVERY, GLOB_FLIGHT = 14, 16
SETS = 70
CROWN_HOP = (100, 136)
TAM_SET_MOVES = (
    person(("Tam fire",), (60, LEDGE[2]), (61, LEDGE[2]), (0, CROWN_HOP[0]), HERO),
    Move(("Tam fall",), STRIDE, (60, LEDGE[2]), (QUEEN[0], QUEEN_TOP + 6), CROWN_HOP[0], CROWN_HOP[1], 40, False, HERO),
    person(("Tam stand",), (QUEEN[0], QUEEN_TOP + 6), (QUEEN[0] + 1, QUEEN_TOP + 6), (CROWN_HOP[1], 255), HERO),
)


def cave() -> None:
    pyxel.cls(INK)
    for y in range(0, pyxel.height, 8):
        for x in (*range(0, CAVE_WALL, 8), *range(pyxel.width - CAVE_WALL, pyxel.width, 8)):
            blit("Rock deep" if (x + y) % 3 else "Rock A", x + 4, y + 8, False, SMALL)


def maw(clock: int) -> None:
    cave()
    pebbles(CAVE_WALL, pyxel.width - CAVE_WALL, 0, clock, NEST_FLOOR)
    if clock < RISE[0]:
        eyes(*EYES_AT, clock)
        return
    risen = min(RISE[1], clock) - RISE[0]
    y = DEEP - (DEEP - NEST_FLOOR) * risen // (RISE[1] - RISE[0])
    gnaw = (clock // GNAW_EVERY % 2 * 2 - 1) * GNAW_SWAY if clock >= RISE[1] else 0
    blit("Gristmother", EYES_AT[0] + gnaw, y, False, HERO)


def setting(clock: int) -> None:
    cave()
    pyxel.rect(LEDGE[0], LEDGE[2], LEDGE[1] - LEDGE[0], 8, STONE)
    pyxel.line(LEDGE[0], LEDGE[2], LEDGE[1], LEDGE[2], ASH)
    blit("Gristmother hit" if clock >= SETS else "Gristmother", QUEEN[0], QUEEN[1], False, HERO)
    for shot in range(0, SETS, GLOB_EVERY):
        flight = Move(
            ("Glob",), STRIDE, (68, LEDGE[2] - 14), (QUEEN[0], QUEEN[1] - 50), shot, shot + GLOB_FLIGHT, 20, False, HERO
        )
        act(flight, clock)
    if SETS <= clock < SETS + 30:
        for spark in range(8):
            angle = spark * 45 + clock * 8
            reach = (clock - SETS) * 2
            pyxel.pset(QUEEN[0] + pyxel.cos(angle) * reach, QUEEN[1] - 44 + pyxel.sin(angle) * reach, GOLD)
    for move in TAM_SET_MOVES:
        act(move, clock)
