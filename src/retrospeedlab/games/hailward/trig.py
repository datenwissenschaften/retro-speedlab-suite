import math

from retrospeedlab.games.hailward.tuning import TURN

STEPS = 1024
UNIT = 256
STEP = TURN // STEPS
COSINES = tuple(round(math.cos(2 * math.pi * index / STEPS) * UNIT) for index in range(STEPS))
SINES = tuple(round(math.sin(2 * math.pi * index / STEPS) * UNIT) for index in range(STEPS))


def direction(angle: int) -> tuple[int, int]:
    index = angle // STEP % STEPS
    return COSINES[index], SINES[index]
