import pyxel

from retrospeedlab.games.scarabogey.cast import BALL_RADIUS, CLOSE, HERO, WALK, ball, blit, ride
from retrospeedlab.games.scarabogey.heap import HEAP_X, flies, heap
from retrospeedlab.games.scarabogey.keepsake import glint
from retrospeedlab.games.scarabogey.outdoors import DAY, garden, hedge, speed_lines
from retrospeedlab.games.scarabogey.palette import GRASS, LEAF
from retrospeedlab.games.shared.cutscene import Move

GROUND = 186
HEDGES = ((86, 56, 124), (184, 48, 132))
RIDES = (
    Move(WALK, 6, (-30, GROUND), (56, GROUND), 0, 36, 0, False, CLOSE),
    Move(WALK, 6, (56, GROUND), (162, GROUND), 36, 76, 84, False, CLOSE),
    Move(WALK, 6, (162, GROUND), (170, GROUND), 76, 90, 0, False, CLOSE),
    Move(WALK, 6, (170, GROUND), (254, GROUND), 90, 126, 84, False, CLOSE),
    Move(WALK, 6, (254, GROUND), (320, GROUND), 126, 150, 0, False, CLOSE),
)
LANDINGS = (76, 126)
FALLING_LEAVES = 10
HEAP_TOP, HEAP_HALF = 62, 100
SHUDDER, CALM, DARE = 64, 96, 132
KESSA_HEAP = (34, GROUND)


def leaves(clock: int) -> None:
    for leaf in range(FALLING_LEAVES):
        x, width, top = HEDGES[leaf % 2]
        fall = (clock + leaf * 11) % 60
        drift = round(pyxel.sin(fall * 10 + leaf * 40) * 4)
        pyxel.rect(x + leaf * 7 % width + drift, top + fall, 2, 2, (LEAF, GRASS)[leaf % 2])


def dust(x: int, since: int) -> None:
    if 0 <= since < 16:
        for puff in (-1, 1):
            pyxel.circb(x + puff * (8 + since), GROUND - 4 - since // 3, 2 + since // 5, GRASS)


def ride_hedges(clock: int) -> None:
    garden(DAY, clock)
    for x, width, top in HEDGES:
        hedge(x, width, top, GROUND)
    leaves(clock)
    for landing, move in zip(LANDINGS, (RIDES[1], RIDES[3]), strict=True):
        dust(move.end[0], clock - landing)
    for move in RIDES:
        if move.shown(clock):
            x, y = move.place(clock)
            if not move.hop:
                speed_lines(x - BALL_RADIUS, y - BALL_RADIUS, clock)
            ride(move, clock)


def compost(clock: int) -> None:
    garden(DAY, clock)
    heap(HEAP_TOP, HEAP_HALF, GROUND, clock)
    blit("Trophy", HEAP_X, HEAP_TOP + 4, False, HERO)
    if clock % 36 < 12:
        glint(HEAP_X + 10, HEAP_TOP - 22, clock % 36 // 6)
    flies(HEAP_X, HEAP_TOP - 40, clock)
    ball(84, GROUND, BALL_RADIUS, 0)
    shake = (clock % 4 // 2 * 4 - 2) if SHUDDER <= clock < CALM else 0
    jump = abs(round(pyxel.sin((clock - DARE) * 12) * 12)) if DARE <= clock < DARE + 30 else 0
    pose = "KessaHop" if SHUDDER <= clock < CALM or jump else "Kessa"
    blit(pose, KESSA_HEAP[0] + shake, KESSA_HEAP[1] - jump, SHUDDER <= clock < CALM, CLOSE)
