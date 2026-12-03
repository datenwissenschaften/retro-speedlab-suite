from retrospeedlab.games.shared.pad import LEFT, RIGHT, A, B
from retrospeedlab.games.shared.ram import Memory, set_byte, set_word, signed_byte, word
from retrospeedlab.games.windrung.codes import BUMP, DOWNDRAFT, ROCK, UPDRAFT
from retrospeedlab.games.windrung.courses import Course
from retrospeedlab.games.windrung.effects import signal
from retrospeedlab.games.windrung.field import kind, layer_of
from retrospeedlab.games.windrung.gusts import gust_push
from retrospeedlab.games.windrung.layout import BALLOON_X, BALLOON_Y, VELOCITY_X, VELOCITY_Y
from retrospeedlab.games.windrung.tuning import (
    BUMP_SPEED,
    BURN,
    DRAFT,
    FAN,
    HALF_HEIGHT,
    HALF_WIDTH,
    MOST_VX,
    MOST_VY,
    ROWS,
    SUBPIXELS,
    TILE,
)

DRAFTS = {UPDRAFT: -DRAFT, DOWNDRAFT: DRAFT}

Box = tuple[int, int, int, int]


def balloon_point(ram: Memory) -> tuple[int, int]:
    return word(ram, BALLOON_X) // SUBPIXELS, word(ram, BALLOON_Y) // SUBPIXELS


def place_balloon(ram: bytearray, point: tuple[int, int]) -> None:
    set_word(ram, BALLOON_X, point[0] * SUBPIXELS)
    set_word(ram, BALLOON_Y, point[1] * SUBPIXELS)
    ram[VELOCITY_X], ram[VELOCITY_Y] = 0, 0


def box(point: tuple[int, int], inset: int) -> Box:
    x, y = point
    return x - HALF_WIDTH + inset, y - HALF_HEIGHT + inset, x + HALF_WIDTH - inset, y + HALF_HEIGHT - inset


def covered(course: Course, area: Box) -> list[tuple[int, int, int]]:
    left, top, right, bottom = area
    return [
        (column, row, kind(course, column, row))
        for row in range(top // TILE, (bottom - 1) // TILE + 1)
        for column in range(left // TILE, (right - 1) // TILE + 1)
    ]


def strips(course: Course, area: Box) -> list[bytes] | None:
    left, top, right, bottom = area
    first, last = left // TILE, (right - 1) // TILE
    rows = range(top // TILE, (bottom - 1) // TILE + 1)
    width = course.width
    if first < 0 or last >= width or rows.start < 0 or rows.stop > ROWS:
        return None
    return [course.grid[row * width + first : row * width + last + 1] for row in rows]


def blocked(course: Course, point: tuple[int, int]) -> bool:
    found = strips(course, box(point, 0))
    return found is None or any(ROCK in strip for strip in found)


def approach(value: int, target: int, limit: int) -> int:
    stepped = value + (value < target) - (value > target)
    return max(-limit, min(limit, stepped))


def wind_at(ram: Memory, course: Course, y: int) -> int:
    layer = layer_of(y)
    return course.winds[layer] + gust_push(ram, course, layer)


def draft_at(course: Course, point: tuple[int, int]) -> int:
    here = kind(course, point[0] // TILE, point[1] // TILE)
    return DRAFTS[here] if here in DRAFTS else 0


def steering(held: int) -> tuple[int, int]:
    return FAN * (bool(held & RIGHT) - bool(held & LEFT)), BURN * (bool(held & B) - bool(held & A))


def bump(ram: bytearray, speed: int) -> None:
    if abs(speed) >= BUMP_SPEED:
        signal(ram, BUMP)


def drift(ram: bytearray, course: Course, held: int) -> None:
    x, y = word(ram, BALLOON_X), word(ram, BALLOON_Y)
    point = (x // SUBPIXELS, y // SUBPIXELS)
    fan, lift = steering(held)
    vx = approach(signed_byte(ram, VELOCITY_X), wind_at(ram, course, point[1]) + fan, MOST_VX)
    vy = approach(signed_byte(ram, VELOCITY_Y), draft_at(course, point) + lift, MOST_VY)
    if blocked(course, ((x + vx) // SUBPIXELS, point[1])):
        bump(ram, vx)
        vx = 0
    x += vx
    if blocked(course, (x // SUBPIXELS, (y + vy) // SUBPIXELS)):
        bump(ram, vy)
        vy = 0
    y += vy
    set_word(ram, BALLOON_X, x)
    set_word(ram, BALLOON_Y, y)
    set_byte(ram, VELOCITY_X, vx)
    set_byte(ram, VELOCITY_Y, vy)
