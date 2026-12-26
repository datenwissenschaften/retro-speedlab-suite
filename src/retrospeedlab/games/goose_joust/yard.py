import pyxel

from retrospeedlab.games.goose_joust.cast import CLOSE, act, blit, hearts
from retrospeedlab.games.goose_joust.palette import (
    BARK,
    BEAK,
    GOLD,
    INK,
    LEAF,
    MOSS,
    NIGHT,
    PLUM,
    ROSE,
    SKY,
    STONE,
    WHITE,
)
from retrospeedlab.games.goose_joust.tub import LAB_INK, bath_front, bath_water, bob, brood, notes_burst
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import draw_bricks

GROUND_Y, WALL_TOP = 150, 70
BATH_LEFT, BATH_TOP, BATH_WIDTH = 64, 158, 128
LAP = 44
HONKS = (30, 45, 60)
LINED = (178, 204, 230)
IVY = ((22, 40), (98, 24), (168, 52), (236, 30))
DUSK_FALLS = 200
NUZZLE, NUZZLED = 90, 110
OVER_WALL = (15, 105)
PEEKS = 50
DUSK = ((BARK, NIGHT), (BEAK, BARK), (LEAF, MOSS), (MOSS, INK), (STONE, NIGHT))
DUSK_LEFT, DUSK_TOP, DUSK_WIDTH = 40, 160, 176
DUSK_BROOD, DUSK_GAP = 92, 36
SUN_RADIUS = 12
NOON, SUNSET, SET = (214, 30), (60, WALL_TOP - 2), (-40, 0)


def yard(sky: int, sun: tuple[int, int], clock: int) -> None:
    pyxel.cls(sky)
    pyxel.circ(*sun, SUN_RADIUS, GOLD)
    draw_bricks(LAB_INK, 0, WALL_TOP, pyxel.width, GROUND_Y)
    pyxel.rect(0, WALL_TOP - 4, pyxel.width, 5, STONE)
    for x, drop in IVY:
        for leaf_y in range(WALL_TOP - 2, WALL_TOP + drop, 6):
            pyxel.circ(x + leaf_y % 5, leaf_y, 3, MOSS)
            pyxel.pset(x + leaf_y % 5 - 1, leaf_y - 1, LEAF)
    pyxel.rect(0, GROUND_Y, pyxel.width, pyxel.height - GROUND_Y, LEAF)
    pyxel.line(0, GROUND_Y, pyxel.width, GROUND_Y, MOSS)
    for tuft in range(4, pyxel.width, 19):
        y = GROUND_Y + 8 + tuft * 7 % 40
        pyxel.line(tuft, y, tuft + 2, y - 4, MOSS)
        pyxel.line(tuft + 4, y, tuft + 3, y - 3, MOSS)


def tub(clock: int) -> None:
    yard(SKY, NOON, clock)
    bath_water(DUSK_LEFT, DUSK_TOP, DUSK_WIDTH, clock)
    lap = clock % (2 * LAP)
    back = lap >= LAP
    x = DUSK_LEFT + 30 + (2 * LAP - lap if back else lap) * (DUSK_WIDTH - 60) // LAP
    blit("Gosling", x, DUSK_TOP + 10, back, CLOSE)
    if lap in range(LAP - 6, LAP) or lap >= 2 * LAP - 6:
        side = -1 if back else 1
        for spark in range(3):
            pyxel.line(x + side * 16, DUSK_TOP - 12 + spark * 6, x + side * 24, DUSK_TOP - 16 + spark * 7, WHITE)
    bath_front(DUSK_LEFT, DUSK_TOP, DUSK_WIDTH, 22)
    blit("Mabel", 228, GROUND_Y + 32, True, CLOSE)


HONK_MOVES = (
    Move(("Mabel", "Mabel walk"), 6, (300, 184), (140, 184), 0, HONKS[0] - 4, 0, True, CLOSE),
    Move(("Mabel",), 4, (140, 184), (140, 184), HONKS[0] - 4, 120, 0, True, CLOSE),
    Move(("Mabel", "Mabel walk"), 6, (140, 184), (76, 184), 120, 256, 0, True, CLOSE),
)
WANDER = ((30, 172), (66, 192), (104, 168))


def honk_line(clock: int) -> None:
    yard(SKY, NOON, clock)
    for each in HONK_MOVES:
        act(each, clock)
    if any(honk <= clock < honk + 8 for honk in HONKS):
        x, y = HONK_MOVES[1].place(clock)
        blit("Mabel honk", x, y, True, CLOSE)
    notes_burst(112, 126, clock - HONKS[0])
    for index, (start, line) in enumerate(zip(WANDER, LINED, strict=True)):
        hop = Move(("Gosling hop", "Gosling"), 4, start, (line, 184), 66 + index * 8, 100 + index * 8, 18, False, CLOSE)
        walk = Move(("Gosling hop", "Gosling"), 4, (line, 184), (line - 64, 184), 120, 256, 0, True, CLOSE)
        if clock < hop.begin:
            blit("Gosling peep" if (clock + index * 9) % 30 < 6 else "Gosling", *start, index == 1, CLOSE)
        act(hop if clock < hop.finish else walk if clock >= walk.begin else hop, clock)


def leaf(clock: int) -> None:
    fall = clock % 120
    x = 40 + fall + round(pyxel.sin(fall * 8) * 10)
    pyxel.rect(x, 20 + fall, 3, 2, BEAK)
    pyxel.pset(x + 1, 19 + fall, GOLD)


def promise(clock: int) -> None:
    yard(ROSE, SUNSET, clock)
    bath_water(24, 150, 140, clock)
    peeping = clock // 20 % 3 == 0
    blit("Gosling peep" if peeping else "Gosling", 94, 156 + bob(clock, 2), False, CLOSE + 1)
    bath_front(24, 150, 140, 28)
    lean = 8 * max(0, min(NUZZLED - NUZZLE, clock - NUZZLE)) // (NUZZLED - NUZZLE)
    blit("Mabel honk" if NUZZLE <= clock < NUZZLE + 6 else "Mabel", 204 - lean, 184, True, CLOSE)
    hearts(150, 110, clock - NUZZLED)
    leaf(clock)


def dusk_yard(clock: int) -> None:
    for day, evening in DUSK:
        pyxel.pal(day, evening)
    yard(PLUM, SET, clock)
    pyxel.pal()
    for star in range(min(6, clock // 30)):
        pyxel.pset(30 + star * 41, 46 + star * 7 % 16, WHITE)


def waiting(clock: int) -> None:
    dusk_yard(clock)
    bath_water(DUSK_LEFT, DUSK_TOP, DUSK_WIDTH, clock // 4)
    brood(DUSK_BROOD, DUSK_GAP, DUSK_TOP + 10, 3, CLOSE, clock // 4)
    if 120 <= clock < 132:
        blit("Gosling peep", DUSK_BROOD + 2 * DUSK_GAP, DUSK_TOP + 13, False, CLOSE)
    bath_front(DUSK_LEFT, DUSK_TOP, DUSK_WIDTH, 22)


HOP_OUT = tuple(
    Move(
        ("Gosling hop",),
        4,
        (DUSK_BROOD + i * DUSK_GAP, DUSK_TOP + 10),
        (176 + i * 20, GROUND_Y + 24),
        90 + i * 6,
        130 + i * 6,
        30,
        False,
        CLOSE,
    )
    for i in range(3)
)


def honk_home(clock: int) -> None:
    dusk_yard(DUSK_FALLS)
    if clock >= PEEKS:
        rise = min(14, (clock - PEEKS) // 2)
        pyxel.clip(0, 0, pyxel.width, WALL_TOP - 4)
        blit("Mabel honk" if clock // 8 % 3 == 0 else "Mabel", 204, WALL_TOP + 26 - rise, True, CLOSE)
        pyxel.clip()
    for honk in OVER_WALL:
        if honk <= clock:
            notes_burst(196, WALL_TOP - 10, clock - honk)
    bath_water(DUSK_LEFT, DUSK_TOP, DUSK_WIDTH, clock)
    for out in HOP_OUT:
        if clock < out.begin:
            blit("Gosling peep" if clock >= OVER_WALL[0] else "Gosling", *out.start, False, CLOSE)
    bath_front(DUSK_LEFT, DUSK_TOP, DUSK_WIDTH, 22)
    for out in HOP_OUT:
        act(out, clock)
        if clock >= out.finish:
            blit("Gosling hop" if clock // 6 % 2 else "Gosling", *out.end, False, CLOSE)
