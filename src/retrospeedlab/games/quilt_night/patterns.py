import math
from collections.abc import Callable

import pyxel

from retrospeedlab.games.quilt_night.codes import (
    CATHEDRAL_WINDOW,
    DRUNKARDS_PATH,
    FLYING_GEESE,
    LOG_CABIN,
    LONE_STAR,
    NINE_PATCH,
    WEDDING_RING,
)
from retrospeedlab.games.quilt_night.palette import (
    CREAM,
    DUSK,
    GOLD,
    MOON,
    NIGHT,
    OCHRE,
    PLUM,
    ROSE,
    RUST,
    SAGE,
    SKY,
    SLATE,
    TEAL,
)

Painter = Callable[[int, int, int, int, int], int]
HEX = "0123456789abcdef"
LIGHTS = (CREAM, GOLD, SAGE, MOON)
DARKS = (PLUM, TEAL, SKY, RUST)
GEESE = (RUST, OCHRE, GOLD, ROSE, PLUM, TEAL)
WINDOWS = (ROSE, SKY, SAGE, GOLD, PLUM)
RINGS = (ROSE, GOLD, SKY, SAGE)
STAR_BANDS = (GOLD, OCHRE, RUST, ROSE, PLUM, SKY, TEAL, SAGE)
EIGHTH = math.pi / 4


def log_cabin(x: int, y: int, block: int, width: int, height: int) -> int:
    across, down = x // block, y // block
    u, v = x % block, y % block
    if (across + down) % 2:
        u = block - 1 - u
    strip = max(1, block // 8)
    reach = max(abs(2 * u + 1 - block), abs(2 * v + 1 - block)) // 2
    if reach < strip:
        return RUST
    ring = (reach - strip) // strip
    if u + v < block - 1:
        return LIGHTS[ring % len(LIGHTS)]
    return DARKS[ring % len(DARKS)]


def flying_geese(x: int, y: int, block: int, width: int, height: int) -> int:
    half = block // 2
    u, v = x % block, y % half
    lean = abs(2 * u + 1 - block) - 2 * v
    if lean <= 0:
        return GEESE[(x // block + y // half) % len(GEESE)] if lean < -1 else CREAM
    return SKY


def nine_patch(x: int, y: int, block: int, width: int, height: int) -> int:
    across, down = x // block, y // block
    u, v = x % block, y % block
    if (across + down) % 2 == 0:
        third = block // 3
        return ROSE if (u // third + v // third) % 2 == 0 else CREAM
    stitch = max(4, block // 3)
    return CREAM if (u + v) % stitch == 0 and u % 2 == 0 else SAGE


def drunkards_path(x: int, y: int, block: int, width: int, height: int) -> int:
    across, down = x // block, y // block
    u, v = x % block, y % block
    turn = (across * 3 + down * 5 + across * down) % 4
    corner_x = block * (turn % 2)
    corner_y = block * (turn // 2)
    radius = block * 2 // 3
    distance = math.hypot(u + 0.5 - corner_x, v + 0.5 - corner_y)
    swap = (across + down) % 2
    inside = distance < radius
    if abs(distance - radius) < 0.8:
        return GOLD
    return (TEAL if inside else CREAM) if swap else (CREAM if inside else TEAL)


def cathedral_window(x: int, y: int, block: int, width: int, height: int) -> int:
    across, down = x // block, y // block
    u, v = x % block, y % block
    radius = block / 2 + 1
    nearest = min(math.hypot(u + 0.5 - cx, v + 0.5 - cy) for cx in (0, block) for cy in (0, block))
    if nearest < radius - 1:
        return CREAM
    if nearest < radius:
        return MOON
    return WINDOWS[(across * 2 + down * 3) % len(WINDOWS)]


def wedding_ring(x: int, y: int, block: int, width: int, height: int) -> int:
    radius = block * 0.62
    hits: list[int] = []
    for across in (x // block - 1, x // block, x // block + 1):
        for down in (y // block - 1, y // block, y // block + 1):
            cx, cy = (across + 0.5) * block, (down + 0.5) * block
            distance = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if abs(distance - radius) < 1.6:
                quarter = int((math.atan2(y + 0.5 - cy, x + 0.5 - cx) + math.pi) / (math.pi / 2)) % 4
                hits.append(RINGS[(quarter + across + down) % len(RINGS)])
    if len(hits) > 1:
        return RUST
    if hits:
        return hits[0]
    return MOON if (x // 2 + y // 2) % 6 == 0 and (x + y) % 2 == 0 else CREAM


def lone_star(x: int, y: int, block: int, width: int, height: int) -> int:
    dx, dy = x + 0.5 - width / 2, y + 0.5 - height / 2
    distance = math.hypot(dx, dy)
    outer = min(width, height) * 0.48
    inner = outer * 0.42
    turn = (math.atan2(dy, dx) % EIGHTH) / EIGHTH
    reach = inner + (outer - inner) * (1 - abs(2 * turn - 1))
    if distance < reach:
        band = max(2, block // 4)
        if int(distance) % band == 0:
            return CREAM
        return STAR_BANDS[int(distance) // band % len(STAR_BANDS)]
    sparkle = (x * 7 + y * 13) % 53 == 0
    return CREAM if sparkle else TEAL


def night_cloth(x: int, y: int, block: int, width: int, height: int) -> int:
    if (x + y) % block == 0 or (x - y) % block == 0:
        return DUSK
    if (x * 5 + y * 3) % 97 == 0:
        return SLATE
    return NIGHT


PAINTERS: dict[int, Painter] = {
    LOG_CABIN: log_cabin,
    FLYING_GEESE: flying_geese,
    NINE_PATCH: nine_patch,
    DRUNKARDS_PATH: drunkards_path,
    CATHEDRAL_WINDOW: cathedral_window,
    WEDDING_RING: wedding_ring,
    LONE_STAR: lone_star,
}


def paint(image: int, spot: tuple[int, int], size: tuple[int, int], block: int, painter: Painter) -> None:
    width, height = size
    rows = ["".join(HEX[painter(x, y, block, width, height)] for x in range(width)) for y in range(height)]
    pyxel.images[image].set(spot[0], spot[1], rows)
