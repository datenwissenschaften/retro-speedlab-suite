import math

from retrospeedlab.games.deepset.codes import FLIT, GRUB, PUFF, SNAPPER
from retrospeedlab.games.deepset.grid import Foe
from retrospeedlab.games.deepset.tuning import FLIT_SPEED, GRUB_SPEED, PUFF_BOB, PUFF_SWAY, SNAPPER_SPEED, WALK_SCALE

TURN = 256
SINE_PEAK = 127
SINE = tuple(round(SINE_PEAK * math.sin(2 * math.pi * step / TURN)) for step in range(TURN))
WALKERS = {GRUB: GRUB_SPEED, SNAPPER: SNAPPER_SPEED, FLIT: FLIT_SPEED}
FLIT_BOB = 3
PUFF_SWAY_RATE, PUFF_BOB_RATE, FLIT_BOB_RATE = 2, 3, 5


def wave(step: int, size: int) -> int:
    return SINE[step % TURN] * size // SINE_PEAK


def pingpong(value: int, span: int) -> int:
    if span <= 0:
        return 0
    phase = value % (2 * span)
    return phase if phase <= span else 2 * span - phase


def travel(foe: Foe, clock: int) -> int:
    return (clock * WALKERS[foe.kind] + foe.phase * WALK_SCALE) // WALK_SCALE


def foe_spot(foe: Foe, clock: int) -> tuple[int, int]:
    if foe.kind == PUFF:
        sway = wave(clock * PUFF_SWAY_RATE + foe.phase, PUFF_SWAY)
        return foe.x + sway, foe.y + wave(clock * PUFF_BOB_RATE + foe.phase, PUFF_BOB)
    if foe.kind in WALKERS:
        x = foe.low + pingpong(travel(foe, clock), foe.high - foe.low)
        bob = wave(clock * FLIT_BOB_RATE + foe.phase, FLIT_BOB) if foe.kind == FLIT else 0
        return x, foe.y + bob
    return foe.x, foe.y


def foe_heading_left(foe: Foe, clock: int) -> bool:
    if foe.kind not in WALKERS:
        return foe.flipped
    span = foe.high - foe.low
    return span > 0 and travel(foe, clock) % (2 * span) > span
