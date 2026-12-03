from retrospeedlab.games.cinderhook.layout import HERO_VX, HERO_VY, HERO_X, HERO_Y
from retrospeedlab.games.cinderhook.solids import blocked
from retrospeedlab.games.cinderhook.terrain import Course
from retrospeedlab.games.cinderhook.tuning import MAX_SPEED, SKY_LIMIT, SUBPIXELS
from retrospeedlab.games.shared.ram import Memory, set_triple, set_word, signed_word, triple

LOWEST_Y = SKY_LIMIT * SUBPIXELS
HIGHEST_Y = 0x7FFF


def hero_position(ram: Memory) -> tuple[int, int]:
    return triple(ram, HERO_X), signed_word(ram, HERO_Y)


def hero_pixel(ram: Memory) -> tuple[int, int]:
    x, y = hero_position(ram)
    return x // SUBPIXELS, y // SUBPIXELS


def set_hero_position(ram: bytearray, x: int, y: int) -> None:
    set_triple(ram, HERO_X, max(0, x))
    set_word(ram, HERO_Y, max(LOWEST_Y, min(HIGHEST_Y, y)))


def velocity(ram: Memory) -> tuple[int, int]:
    return signed_word(ram, HERO_VX), signed_word(ram, HERO_VY)


def set_velocity(ram: bytearray, vx: int, vy: int) -> None:
    speed_squared = vx * vx + vy * vy
    if speed_squared > MAX_SPEED * MAX_SPEED:
        scale = MAX_SPEED / speed_squared**0.5
        vx, vy = round(vx * scale), round(vy * scale)
    set_word(ram, HERO_VX, vx)
    set_word(ram, HERO_VY, vy)


def slide(ram: bytearray, course: Course, axis: int, amount: int) -> bool:
    x, y = hero_position(ram)
    position = (x, y)[axis]
    target = position + amount
    step = 1 if amount > 0 else -1
    pixel, goal = position // SUBPIXELS, target // SUBPIXELS
    while pixel != goal:
        probe = pixel + step
        spot = (probe, y // SUBPIXELS) if axis == 0 else (x // SUBPIXELS, probe)
        if blocked(course, *spot):
            snapped = pixel * SUBPIXELS + (SUBPIXELS - 1 if step > 0 else 0)
            set_hero_position(ram, *((snapped, y) if axis == 0 else (x, snapped)))
            return True
        pixel = probe
    set_hero_position(ram, *((target, y) if axis == 0 else (x, target)))
    return False
