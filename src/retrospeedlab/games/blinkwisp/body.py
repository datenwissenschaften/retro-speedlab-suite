from retrospeedlab.games.blinkwisp.blueprint import Room
from retrospeedlab.games.blinkwisp.grid import HERO_SOLID, hero_tile
from retrospeedlab.games.blinkwisp.layout import HERO_X, HERO_Y
from retrospeedlab.games.blinkwisp.tuning import HERO_HALF, SETTLE_REACH, SUBPIXELS
from retrospeedlab.games.shared.ram import Memory, set_word, signed_word

HALF_PIXEL = SUBPIXELS // 2
DIRECTIONS = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))
NEAREST_FIRST = sorted(
    ((dx, dy) for dx in range(-SETTLE_REACH, SETTLE_REACH + 1) for dy in range(-SETTLE_REACH, SETTLE_REACH + 1)),
    key=lambda offset: (abs(offset[0]) + abs(offset[1]), offset),
)


def hero_center(ram: Memory) -> tuple[int, int]:
    return signed_word(ram, HERO_X) // SUBPIXELS, signed_word(ram, HERO_Y) // SUBPIXELS


def place_hero(ram: bytearray, x: int, y: int) -> None:
    set_word(ram, HERO_X, x * SUBPIXELS + HALF_PIXEL)
    set_word(ram, HERO_Y, y * SUBPIXELS + HALF_PIXEL)


def corners(x: int, y: int) -> tuple[tuple[int, int], ...]:
    near, far = HERO_HALF, HERO_HALF - 1
    return ((x - near, y - near), (x + far, y - near), (x - near, y + far), (x + far, y + far))


def fits(ram: Memory, room: Room, x: int, y: int) -> bool:
    return all(hero_tile(ram, room, cx, cy) not in HERO_SOLID for cx, cy in corners(x, y))


def settle(ram: Memory, room: Room, x: int, y: int) -> tuple[int, int] | None:
    return next(((x + dx, y + dy) for dx, dy in NEAREST_FIRST if fits(ram, room, x + dx, y + dy)), None)


def point(horizontal: bool, along: int, across: int) -> tuple[int, int]:
    return (along, across) if horizontal else (across, along)


def travel(ram: bytearray, room: Room, horizontal: bool, delta: int) -> bool:
    address, other = (HERO_X, HERO_Y) if horizontal else (HERO_Y, HERO_X)
    start, across = signed_word(ram, address), signed_word(ram, other) // SUBPIXELS
    target = start + delta
    if fits(ram, room, *point(horizontal, target // SUBPIXELS, across)):
        set_word(ram, address, target)
        return False
    step = 1 if delta > 0 else -1
    pixel, goal = start // SUBPIXELS, target // SUBPIXELS
    while pixel != goal and fits(ram, room, *point(horizontal, pixel + step, across)):
        pixel += step
    set_word(ram, address, pixel * SUBPIXELS + HALF_PIXEL)
    return not fits(ram, room, *point(horizontal, pixel + step, across))


def nudge(ram: bytearray, room: Room, horizontal: bool, step: int, reach: int) -> None:
    along, across = hero_center(ram) if horizontal else hero_center(ram)[::-1]
    for distance in range(1, reach + 1):
        for side in (-1, 1):
            if fits(ram, room, *point(horizontal, along + step, across + side * distance)):
                travel(ram, room, not horizontal, side * SUBPIXELS)
                return
