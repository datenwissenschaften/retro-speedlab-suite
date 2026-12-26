import pyxel

from retrospeedlab.games.scarabogey.cast import CLOSE, HERO, WALK, blit
from retrospeedlab.games.scarabogey.cheer import hearts
from retrospeedlab.games.scarabogey.furniture import dresser
from retrospeedlab.games.scarabogey.greenhouse import ROOM_FLOOR, glasshouse, moonbeam
from retrospeedlab.games.scarabogey.palette import NIGHT, SAND, SKY, STONE
from retrospeedlab.games.shared.cutscene import Move

EVENING, MIDNIGHT = (SKY, SKY, SAND), (NIGHT, NIGHT, NIGHT, SKY)
GRAN_X = 92
STORED, SHUT, SHUT_DONE, DUST_FROM, LEAVES = 60, 64, 84, 90, 100
FULL_DUST = 22
DRAWER_MOVES = (
    Move(("Kazoo",), 4, (118, 160), (170, 136), 24, STORED, 18, False, CLOSE),
    Move(("Gran sad",), 8, (GRAN_X, ROOM_FLOOR), (-30, ROOM_FLOOR), LEAVES, 181, 0, True, CLOSE),
)
ARRIVED, OPENS, OPENED, WINGS, TUCKED, RESOLVE = 40, 48, 60, 86, 122, 140
KESSA_SPOT = (200, ROOM_FLOOR)
PROMISE_MOVES = (
    Move(WALK, 6, (290, ROOM_FLOOR), KESSA_SPOT, 0, ARRIVED, 0, True, CLOSE),
    Move(("Kessa",), 6, KESSA_SPOT, KESSA_SPOT, ARRIVED, WINGS, 0, True, CLOSE),
    Move(("Kazoo",), 4, (170, 134), (210, 142), OPENED, WINGS, 24, True, HERO),
    Move(("KessaHop",), 6, KESSA_SPOT, KESSA_SPOT, WINGS, TUCKED, 0, True, CLOSE),
    Move(("Kazoo",), 4, (210, 142), (210, 142), WINGS, TUCKED - 12, 0, True, HERO),
    Move(("Kessa",), 6, KESSA_SPOT, KESSA_SPOT, TUCKED, RESOLVE, 0, True, CLOSE),
    Move(("KessaHop",), 6, KESSA_SPOT, KESSA_SPOT, RESOLVE, RESOLVE + 18, 30, True, CLOSE),
    Move(("Kessa",), 6, KESSA_SPOT, KESSA_SPOT, RESOLVE + 18, 181, 0, True, CLOSE),
)


def drawer(clock: int) -> None:
    glasshouse(EVENING, clock)
    shut = max(0, min(1, (clock - SHUT) / (SHUT_DONE - SHUT)))
    dresser(1 - shut, max(0, min(FULL_DUST, (clock - DUST_FROM) // 3)))
    for mote in range(6):
        fall = (clock + mote * 23) % 80
        pyxel.dither(0.6)
        pyxel.pset(134 + mote * 14, 30 + fall, STONE)
        pyxel.dither(1.0)
    if clock < LEAVES:
        blit("Gran sad" if clock >= STORED else "Gran", GRAN_X, ROOM_FLOOR + (clock // 30 % 2), False, CLOSE)


def promise(clock: int) -> None:
    glasshouse(MIDNIGHT, clock)
    moonbeam(clock)
    opened = max(0, min(1, (clock - OPENS) / (OPENED - OPENS)))
    dresser(opened, FULL_DUST)
    if clock >= RESOLVE:
        hearts(KESSA_SPOT[0], KESSA_SPOT[1] - 46, clock - RESOLVE, 3)
