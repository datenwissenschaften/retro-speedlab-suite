from collections.abc import Callable

from retrospeedlab.games.sumspire.blob import Rows

SIZE = 16
HALF = SIZE // 2
SPECKLES = ((3, 3), (11, 4), (5, 11), (13, 12), (9, 9))
CRACKS = ((4, 2), (5, 3), (5, 4), (6, 5), (7, 5), (8, 6), (8, 7), (9, 8), (10, 9), (10, 10), (11, 11), (4, 9), (3, 10))


def grid(width: int, height: int, pixel: Callable[[int, int], str]) -> Rows:
    return tuple("".join(pixel(x, y) for x in range(width)) for y in range(height))


def brick(x: int, y: int) -> str:
    row = y % HALF
    seam = 7 if y < HALF else 3
    if row == HALF - 1 or x == seam or x == seam + HALF:
        return "d"
    if row == 0 or x == (seam + 1) % SIZE or x == (seam + HALF + 1) % SIZE:
        return "m"
    return "d" if (x, y) in SPECKLES else "s"


def block_pixel(x: int, y: int) -> str:
    if y == SIZE - 1:
        return "k"
    return brick(x, y)


def crumble_pixel(x: int, y: int) -> str:
    if (x, y) in CRACKS:
        return "k"
    if y == SIZE - 1:
        return "k"
    base = brick(x, y)
    return "m" if base == "s" and (x + y) % 5 == 0 else base


def ledge_pixel(x: int, y: int) -> str:
    plank = ("m", "s", "s", "d", "k")
    if y < len(plank):
        return "k" if x in (0, SIZE - 1) and y else plank[y]
    if y < HALF + 1 and x in (2, 3, 12, 13):
        return "k" if x in (2, 13) else "d"
    return "."


SPIKES = (
    "................",
    "................",
    "................",
    "................",
    "...rr......rr...",
    "...wk......wk...",
    "..kwmk....kwmk..",
    "..kwmk....kwmk..",
    ".kwwmmk..kwwmmk.",
    ".kwwmmk..kwwmmk.",
    "kwwwmmmkkwwwmmmk",
    "kwwwmmmkkwwwmmmk",
    "kwwmmmmkkwwmmmmk",
    "kddddddkkddddddk",
    "kddddddddddddddk",
    "kkkkkkkkkkkkkkkk",
)


SPRING = (
    ".kkkkkkkkkkkkkk.",
    "kyyyyyyyyyyyyyyk",
    "kooooooooooooook",
    ".kkkkkkkkkkkkkk.",
    "....kmmmmmmk....",
    "...kssssssssk...",
    "....kmmmmmmk....",
    "...kssssssssk...",
    "....kmmmmmmk....",
    "...kssssssssk...",
    "....kmmmmmmk....",
    "...kssssssssk...",
    "..kddddddddddk..",
    ".kddddddddddddk.",
    "kddddddddddddddk",
    "kkkkkkkkkkkkkkkk",
)


def door_frame(x: int, y: int, inside: str) -> str:
    width, centre = SIZE, SIZE / 2 - 0.5
    arch = max(0.0, 7.5 - y) if y < HALF else 0.0
    distance = abs(x - centre)
    if y < HALF and (distance**2 + (HALF - y) ** 2) > 7.5**2:
        return "."
    if x in (0, width - 1) or y == 0 or (y < HALF and (distance**2 + (HALF - y) ** 2) > 6**2) or arch > 7:
        return "k"
    if x in (1, width - 2) or (y < HALF and (distance**2 + (HALF - y) ** 2) > 5**2):
        return "s"
    if y == 2 * SIZE - 1:
        return "d"
    return inside


def open_door_pixel(x: int, y: int) -> str:
    glow = "w" if abs(x - 7.5) < 2 and y > 12 else "y" if abs(x - 7.5) < 4 else "o"
    return door_frame(x, y, glow)


def locked_door_pixel(x: int, y: int) -> str:
    if 5 <= x <= 10 and 15 <= y <= 21:
        lock = "y" if (x in (5, 10) or y in (15, 21)) else ("k" if x in (7, 8) and 17 <= y <= 19 else "o")
        return door_frame(x, y, lock)
    return door_frame(x, y, "d" if x in (4, 7, 8, 11) else "k")


def backdrop_pixel(x: int, y: int) -> str:
    row = y % HALF
    seam = 4 if y < HALF else 12
    if row == HALF - 1 or x == seam:
        return "k"
    return "d" if (x * 3 + y * 5) % 23 == 0 else "s"


def window_pixel(x: int, y: int) -> str:
    return door_frame(x, y, "w" if (x, y) in ((5, 9), (10, 14), (6, 20)) else "b")


BLOCK = grid(SIZE, SIZE, block_pixel)
CRUMBLE = grid(SIZE, SIZE, crumble_pixel)
LEDGE = grid(SIZE, SIZE, ledge_pixel)
OPEN_DOOR = grid(SIZE, 2 * SIZE, open_door_pixel)
LOCKED_DOOR = grid(SIZE, 2 * SIZE, locked_door_pixel)
BACKDROP = grid(SIZE, SIZE, backdrop_pixel)
WINDOW = grid(SIZE, 2 * SIZE, window_pixel)
