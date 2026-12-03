import math

TURN = 64
UNIT = 64
QUARTER = TURN // 4
DOWN = QUARTER
SINE = tuple(round(math.sin(2 * math.pi * step / TURN) * UNIT) for step in range(TURN))


def sine(angle: int) -> int:
    return SINE[angle % TURN]


def cosine(angle: int) -> int:
    return SINE[(angle + QUARTER) % TURN]


def heading(dx: int, dy: int) -> int:
    return max(range(TURN), key=lambda angle: dx * cosine(angle) + dy * sine(angle))


def velocity(angle: int, speed: int) -> tuple[int, int]:
    return cosine(angle) * speed // UNIT, sine(angle) * speed // UNIT
