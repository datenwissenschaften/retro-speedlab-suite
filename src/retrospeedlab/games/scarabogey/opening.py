import pyxel

from retrospeedlab.games.scarabogey.cast import CLOSE, HERO, WALK, ball, blit, walker
from retrospeedlab.games.scarabogey.greenhouse import flowerpot
from retrospeedlab.games.scarabogey.keepsake import held_photo
from retrospeedlab.games.scarabogey.outdoors import DAY, garden
from retrospeedlab.games.scarabogey.palette import (
    BARK,
    CREAM,
    GOLD,
    GRASS,
    INK,
    LEAF,
    LIME,
    NIGHT,
    RED,
    SAND,
    SKY,
    SOIL,
)
from retrospeedlab.games.scarabogey.sheet import FONT
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.font import write_shadowed
from retrospeedlab.games.shared.lab import FLOOR_Y, LabInk, draw_lab_room

ROOM = 14
LAB_INK = LabInk(FONT, INK, BARK, NIGHT, GOLD, SOIL, CREAM, SKY, NIGHT, GOLD, SOIL)
POT_X, POT_RIM = 60, 136
CANES, LEAF_EVERY = (98, 120), 11
SILL_POTS, SILL_Y = (36, 54, 72), 106
PEEK, LOOK, HOP_OUT, PUSH, PUSHED = 30, 56, 90, 108, 170
BALL_START, BALL_END = 112, 146
GROUND = 186
GRAN_SPOT = (146, GROUND)
BUGS = (("Ladybird", 30, GROUND), ("Ladybird", 82, GROUND + 2), ("Snail", 224, GROUND))
LAUGH, DROOP, TURN = 36, 112, 150

ROOM_MOVES = (
    Move(("KessaHop",), 4, (POT_X, 142), (88, FLOOR_Y), HOP_OUT, PUSH, 26, False, HERO),
    walker(WALK, (88, FLOOR_Y), (88 + BALL_END - BALL_START, FLOOR_Y), (PUSH, PUSHED)),
    Move(("Kessa",), 4, (122, FLOOR_Y), (122, FLOOR_Y), PUSHED, 181, 0, False, HERO),
)


def tomato_vine(x: int, top: int, bottom: int, clock: int) -> None:
    pyxel.line(x, top, x, bottom, SAND)
    for step, y in enumerate(range(top + 6, bottom - 8, LEAF_EVERY)):
        sway = round(pyxel.sin(clock * 3 + y * 9) * 2)
        side = 1 if step % 2 else -1
        pyxel.line(x, y, x + side * 9 + sway, y - 4, LEAF)
        pyxel.circ(x + side * 9 + sway, y - 4, 3, GRASS)
        pyxel.pset(x + side * 8 + sway, y - 6, LIME)
        if step % 2 == 0:
            pyxel.circ(x - side * 5 + sway, y + 4, 3, RED)
            pyxel.pset(x - side * 5 + sway - 1, y + 2, CREAM)
            pyxel.pset(x - side * 5 + sway, y, LEAF)


def peeking(clock: int) -> None:
    rise = max(0, min(20, clock - PEEK))
    blit("Kessa", POT_X, 162 - rise, LOOK + 10 <= clock < LOOK + 26, HERO)


def room(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    for x in SILL_POTS:
        flowerpot(x, SILL_Y - 7, 5, 7)
        pyxel.line(x, SILL_Y - 9, x - 3 + clock // 20 % 2, SILL_Y - 16, LEAF)
        pyxel.pset(x - 3 + clock // 20 % 2, SILL_Y - 17, LEAF)
    for x in CANES:
        tomato_vine(x, 70, FLOOR_Y, clock)
    if clock < HOP_OUT:
        peeking(clock)
    flowerpot(POT_X, POT_RIM, 18, FLOOR_Y - POT_RIM)
    pushed = max(0, min(PUSHED, clock) - PUSH) * (BALL_END - BALL_START) // (PUSHED - PUSH)
    ball(BALL_START + pushed, FLOOR_Y, 9, max(0, clock - PUSH) if clock < PUSHED else 0)


def laughter(clock: int) -> None:
    garden(DAY, clock)
    for index, (name, x, y) in enumerate(BUGS):
        laughing = clock >= LAUGH + index * 10
        bounce = abs(round(pyxel.sin(clock * 16 + index * 60) * 5)) if laughing else 0
        pose = f"{name} ha" if name == "Ladybird" and laughing and clock // 6 % 2 else name
        blit(pose, x, y - bounce, True, CLOSE)
        rise = (clock - LAUGH - index * 10) % 44
        if laughing:
            write_shadowed(FONT, x - 10 + index * 3, y - 52 - rise, "HA", (CREAM, INK), 2)
    sad = clock >= DROOP
    turned = clock >= TURN
    blit("Gran sad" if sad else "Gran", *GRAN_SPOT, turned, CLOSE)
    held = (GRAN_SPOT[0] + (-42 if turned else 22), GROUND - (20 if sad else 50))
    held_photo(*held)
