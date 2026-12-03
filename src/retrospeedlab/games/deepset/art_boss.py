WIDTH, HEIGHT = 40, 44
CENTER = WIDTH // 2
SPIKES = ((6, 5), (13, 7), (20, 9), (27, 7), (34, 5))
BAND_ROW = 9
HEAD_BOTTOM = 31
EYES = (12, 27)
EYE_TOP, EYE_BOTTOM = 13, 18
MOUTH_TOP, MOUTH_BOTTOM = 21, 29
MOUTH_HALF = 11
RING_EVERY = 4
ROUNDING = (14, 16, 17)
HALF_WIDTH = 18


def crown(x: int, y: int) -> str:
    for center, tall in SPIKES:
        rise = y - (BAND_ROW - tall)
        if rise < 0:
            continue
        half = rise // 3
        if abs(x - center) <= half:
            return "w" if x - center == -half else "o" if x - center == half else "y"
        if abs(x - center) == half + 1:
            return "k"
    return "."


def half_width(y: int) -> int:
    offset = y - BAND_ROW
    return ROUNDING[offset] if 0 <= offset < len(ROUNDING) else HALF_WIDTH


def eye(x: int, y: int) -> str | None:
    for center in EYES:
        dx, dy = x - center, y - EYE_TOP
        if abs(dx) > 3 or not 0 <= dy <= EYE_BOTTOM - EYE_TOP:
            continue
        if dy in (0, EYE_BOTTOM - EYE_TOP) or abs(dx) == 3:
            return "k"
        if (dx, dy) == (-1, 1):
            return "w"
        return "k" if abs(dx) <= 1 and dy >= 2 else "y"
    return None


def mouth(x: int, y: int) -> str | None:
    dx = abs(x - CENTER)
    if dx > MOUTH_HALF or not MOUTH_TOP <= y <= MOUTH_BOTTOM:
        return None
    if y in (MOUTH_TOP, MOUTH_BOTTOM) or dx == MOUTH_HALF:
        return "k"
    tooth = (x - CENTER + MOUTH_HALF) % 4
    if y - MOUTH_TOP <= 2 - abs(tooth - 1) and tooth < 3:
        return "w"
    if MOUTH_BOTTOM - y <= 1 and tooth == 2:
        return "w"
    return "r" if y >= MOUTH_BOTTOM - 3 and dx < 5 else "k"


def hide(x: int, y: int) -> str:
    edge = half_width(y)
    dx = x - CENTER
    if abs(dx) > edge:
        return "."
    if abs(dx) == edge or y == BAND_ROW:
        return "k"
    if y >= HEAD_BOTTOM and (y - HEAD_BOTTOM) % RING_EVERY == 0:
        return "k"
    if dx > edge - 4:
        return "u"
    if dx < -edge + 3 and y % 3:
        return "r"
    return "v"


def pixel(x: int, y: int) -> str:
    if y < BAND_ROW:
        return crown(x, y)
    if y == BAND_ROW and abs(x - CENTER) < half_width(y):
        return "y" if any(abs(x - center) <= 1 for center, _ in SPIKES) else "o"
    return eye(x, y) or mouth(x, y) or hide(x, y)


GRISTMOTHER = tuple("".join(pixel(x, y) for x in range(WIDTH)) for y in range(HEIGHT))
GRISTMOTHER_HIT = tuple(row.replace("v", "w").replace("r", "w").replace("u", "a") for row in GRISTMOTHER)
