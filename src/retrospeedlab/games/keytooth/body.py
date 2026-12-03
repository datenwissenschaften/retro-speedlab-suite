from collections.abc import Callable
from dataclasses import dataclass

from retrospeedlab.games.keytooth.codes import SOLID
from retrospeedlab.games.keytooth.plans import FloorPlan
from retrospeedlab.games.keytooth.stage import LAST_COLUMN, LAST_ROW, tile_at
from retrospeedlab.games.keytooth.tuning import SUBPIXELS, TILE
from retrospeedlab.games.shared.ram import Memory, set_word, signed_word

HALF_PIXEL = SUBPIXELS // 2
DIRECTIONS = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))

Solid = Callable[[int, int], bool]


@dataclass(slots=True, frozen=True)
class Body:
    x_address: int
    y_address: int
    half: int
    solid: Solid


def hero_solid(ram: Memory, plan: FloorPlan) -> Solid:
    return lambda x, y: tile_at(ram, plan, x // TILE, y // TILE) in SOLID


def foe_solid(ram: Memory, plan: FloorPlan) -> Solid:
    def solid(x: int, y: int) -> bool:
        column, row = x // TILE, y // TILE
        inside = 0 < column < LAST_COLUMN and 0 < row < LAST_ROW
        return not inside or tile_at(ram, plan, column, row) in SOLID

    return solid


def point_at(ram: Memory, x_address: int, y_address: int) -> tuple[int, int]:
    return signed_word(ram, x_address) // SUBPIXELS, signed_word(ram, y_address) // SUBPIXELS


def center(ram: Memory, body: Body) -> tuple[int, int]:
    return point_at(ram, body.x_address, body.y_address)


def place(ram: bytearray, body: Body, x: int, y: int) -> None:
    set_word(ram, body.x_address, x * SUBPIXELS + HALF_PIXEL)
    set_word(ram, body.y_address, y * SUBPIXELS + HALF_PIXEL)


def fits(body: Body, x: int, y: int) -> bool:
    near, far = body.half, body.half - 1
    return not any(body.solid(cx, cy) for cx in (x - near, x + far) for cy in (y - near, y + far))


def point(horizontal: bool, along: int, across: int) -> tuple[int, int]:
    return (along, across) if horizontal else (across, along)


def travel(ram: bytearray, body: Body, horizontal: bool, delta: int) -> bool:
    address, other = (body.x_address, body.y_address) if horizontal else (body.y_address, body.x_address)
    start, across = signed_word(ram, address), signed_word(ram, other) // SUBPIXELS
    target = start + delta
    if fits(body, *point(horizontal, target // SUBPIXELS, across)):
        set_word(ram, address, target)
        return False
    step = 1 if delta > 0 else -1
    pixel, goal = start // SUBPIXELS, target // SUBPIXELS
    while pixel != goal and fits(body, *point(horizontal, pixel + step, across)):
        pixel += step
    set_word(ram, address, pixel * SUBPIXELS + HALF_PIXEL)
    return True


def nudge(ram: bytearray, body: Body, horizontal: bool, step: int, reach: int) -> None:
    x, y = center(ram, body)
    along, across = (x, y) if horizontal else (y, x)
    for distance in range(1, reach + 1):
        for side in (-1, 1):
            if fits(body, *point(horizontal, along + step, across + side * distance)):
                travel(ram, body, not horizontal, side * SUBPIXELS)
                return
