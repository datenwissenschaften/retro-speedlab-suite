import math

TURN = 256
UNIT = 64
SINES = tuple(round(math.sin(step * 2 * math.pi / TURN) * UNIT) for step in range(TURN))


def sine(angle: int) -> int:
    return SINES[angle % TURN]


def cosine(angle: int) -> int:
    return SINES[(angle + TURN // 4) % TURN]


def swing(clock: int, period: int, reach: int) -> int:
    return sine(clock * TURN // period) * reach // UNIT
