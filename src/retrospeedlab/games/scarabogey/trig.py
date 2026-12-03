import math

from retrospeedlab.games.scarabogey.tuning import DIRECTIONS

UNIT_SHIFT = 12
UNIT = 1 << UNIT_SHIFT
QUARTER = DIRECTIONS // 4
SINE = tuple(round(math.sin(2 * math.pi * step / DIRECTIONS) * UNIT) for step in range(DIRECTIONS))


def sine(direction: int) -> int:
    return SINE[direction % DIRECTIONS]


def cosine(direction: int) -> int:
    return SINE[(direction + QUARTER) % DIRECTIONS]


def toward(dx: int, dy: int) -> int:
    return max(range(DIRECTIONS), key=lambda step: cosine(step) * dx + sine(step) * dy)


def scaled(value: int, numerator: int, denominator: int) -> int:
    product = abs(value) * numerator // denominator
    return product if value >= 0 else -product
