import math

from retrospeedlab.games.zenith_rush.pixels import Rows

PIECE_WIDTH = 32
PIECE_HEIGHT = 32
CLOUD_PUFFS = ((9, 20, 8), (17, 15, 10), (25, 21, 7), (15, 23, 8))
ROCK_HALVES = (14, 13, 12, 10, 8, 6, 4, 2)


def canvas(paint: dict[tuple[int, int], str]) -> Rows:
    return tuple(
        "".join(paint[(x, y)] if (x, y) in paint else "." for x in range(PIECE_WIDTH)) for y in range(PIECE_HEIGHT)
    )


def inside_cloud(x: int, y: int) -> bool:
    return any(math.hypot(x - cx, y - cy) < radius for cx, cy, radius in CLOUD_PUFFS)


def cloud_colour(x: int, y: int) -> str:
    if not inside_cloud(x, y - 2):
        return "w"
    if not inside_cloud(x, y + 2):
        return "v"
    return "p" if (x + y) % 2 or y < 18 else "v"


def cloud() -> Rows:
    return canvas(
        {(x, y): cloud_colour(x, y) for x in range(PIECE_WIDTH) for y in range(PIECE_HEIGHT) if inside_cloud(x, y)}
    )


def islet() -> Rows:
    paint: dict[tuple[int, int], str] = {}
    for row, half in enumerate(ROCK_HALVES):
        y = 8 + row * 2
        for x in range(16 - half, 16 + half):
            for depth in (0, 1):
                paint[(x, y + depth)] = "e" if row == 0 else "v" if (x + y) % 3 else "d"
        paint[(16 - half, y)] = paint[(16 + half - 1, y)] = "k"
    for x in range(3, 29):
        paint[(x, 7)] = "e" if x % 3 else "t"
    return canvas(paint)


def girder() -> Rows:
    paint: dict[tuple[int, int], str] = {}
    for step in range(PIECE_WIDTH):
        paint[(step, step)] = paint[(PIECE_WIDTH - 1 - step, step)] = "g"
        for edge in (0, 1, PIECE_WIDTH - 2, PIECE_WIDTH - 1):
            paint[(edge, step)] = "s" if edge in (0, PIECE_WIDTH - 1) else "g"
            paint[(step, edge)] = "s" if edge in (0, PIECE_WIDTH - 1) else "g"
    for spot in ((15, 15), (16, 16), (15, 16), (16, 15)):
        paint[spot] = "c"
    return canvas(paint)


def thundercloud() -> Rows:
    rows = cloud()
    return tuple(row.replace("w", "v").replace("p", "d").replace("v", "d", row.count("v") // 2) for row in rows)


def module() -> Rows:
    paint: dict[tuple[int, int], str] = {}
    for x in range(4, 28):
        for y in range(6, 26):
            edge = x in (4, 27) or y in (6, 25)
            paint[(x, y)] = "k" if edge else "s" if y < 9 else "g"
    for x in range(7, 25, 4):
        for y in (12, 18):
            paint[(x, y)] = paint[(x + 1, y)] = "y"
            paint[(x, y + 1)] = paint[(x + 1, y + 1)] = "o"
    for y in range(0, 6):
        paint[(15, y)] = paint[(16, y)] = "g"
    for x in range(0, 4):
        paint[(x, 15)] = paint[(31 - x, 15)] = "s"
        paint[(x, 16)] = paint[(31 - x, 16)] = "b"
    return canvas(paint)


PIECES = (
    ("Cloud", cloud()),
    ("Islet", islet()),
    ("Girder", girder()),
    ("Thundercloud", thundercloud()),
    ("Module", module()),
)
