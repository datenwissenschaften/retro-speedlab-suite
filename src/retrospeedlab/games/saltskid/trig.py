import math

TURN = 65536
HALF_TURN = TURN // 2
STEPS = 256
STEP_SHIFT = 8
UNIT = 256
QUARTER = STEPS // 4
SINE = tuple(round(math.sin(2 * math.pi * step / STEPS) * UNIT) for step in range(STEPS))


def wrapped(angle: int) -> int:
    return (angle + HALF_TURN) % TURN - HALF_TURN


def sine(angle: int) -> int:
    return SINE[(angle >> STEP_SHIFT) % STEPS]


def cosine(angle: int) -> int:
    return SINE[((angle >> STEP_SHIFT) + QUARTER) % STEPS]


def scaled(value: int, factor: int) -> int:
    product = value * factor
    return product // UNIT if product >= 0 else -(-product // UNIT)


def angle_of(dx: float, dy: float) -> int:
    return round(math.atan2(dy, dx) * TURN / (2 * math.pi)) % TURN


def degrees(angle: int) -> float:
    return angle * 360 / TURN
