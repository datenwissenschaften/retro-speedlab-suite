from retrospeedlab.games.counterfall.codes import BELT_LEFT, BELT_RIGHT, DUST, FLIP_DOWN, FLIP_UP, LAND, SPARK
from retrospeedlab.games.counterfall.effects import signal, spray
from retrospeedlab.games.counterfall.grid import Room
from retrospeedlab.games.counterfall.layout import (
    AIRTIME,
    COYOTE,
    FACING,
    FLIP_BUFFER,
    FLIPS,
    GRAVITY,
    GROUNDED,
    HERO_VX,
    HERO_VY,
    HERO_X,
    HERO_Y,
    STRIDE,
    TRAIL,
    TRAIL_GRAVITY,
    TRAIL_LIFE,
    TRAIL_NEXT,
    TRAIL_POINTS,
    TRAIL_SIZE,
    TRAIL_X,
    TRAIL_Y,
)
from retrospeedlab.games.counterfall.solids import cells, hero_blocked, hero_pixel, tile_code
from retrospeedlab.games.counterfall.tuning import (
    AIR_ACCEL,
    BELT_PUSH,
    COUNT_LIMIT,
    COYOTE_FRAMES,
    FLIP_BUFFER_FRAMES,
    FLIP_KICK,
    GROUND_ACCEL,
    HERO_HEIGHT,
    HERO_WIDTH,
    LANDING_SPEED,
    RUN_SPEED,
    STRIDE_LIMIT,
    SUBPIXELS,
    TERMINAL,
    TRAIL_EVERY,
    TRAIL_FRAMES,
)
from retrospeedlab.games.counterfall.tuning import (
    GRAVITY as FALL_ACCEL,
)
from retrospeedlab.games.shared.pad import DOWN, LEFT, RIGHT, UP, A
from retrospeedlab.games.shared.ram import Memory, set_word, signed_word, word

AXES = (HERO_X, HERO_Y)
FLIP_SPARKS = 6
LANDING_DUST = 4
LANDING_AIRTIME = 6


def pull(ram: Memory) -> int:
    return -1 if ram[GRAVITY] else 1


def clamp(value: int, limit: int) -> int:
    return max(-limit, min(limit, value))


def slide(ram: bytearray, room: Room, axis: int, amount: int) -> bool:
    position = signed_word(ram, AXES[axis])
    target = position + amount
    step = 1 if amount > 0 else -1
    pixel, goal = position // SUBPIXELS, target // SUBPIXELS
    other = hero_pixel(ram)[1 - axis]
    while pixel != goal:
        probe = (pixel + step, other) if axis == 0 else (other, pixel + step)
        if hero_blocked(ram, room, *probe):
            set_word(ram, AXES[axis], pixel * SUBPIXELS + (SUBPIXELS - 1 if step > 0 else 0))
            return True
        pixel += step
    set_word(ram, AXES[axis], target)
    return False


def run(ram: bytearray, held: int) -> None:
    direction = bool(held & RIGHT) - bool(held & LEFT)
    speed = signed_word(ram, HERO_VX)
    accel = GROUND_ACCEL if ram[GROUNDED] else AIR_ACCEL
    target = direction * RUN_SPEED
    speed = min(target, speed + accel) if speed < target else max(target, speed - accel)
    set_word(ram, HERO_VX, speed)
    if direction:
        ram[FACING] = int(direction < 0)


def flip_buttons(ram: Memory) -> int:
    return A | (DOWN if ram[GRAVITY] else UP)


def flip(ram: bytearray, pressed: int) -> None:
    ram[FLIP_BUFFER] = FLIP_BUFFER_FRAMES if pressed & flip_buttons(ram) else max(0, ram[FLIP_BUFFER] - 1)
    if not ram[FLIP_BUFFER] or not (ram[GROUNDED] or ram[COYOTE]):
        return
    ram[GRAVITY] ^= 1
    ram[FLIP_BUFFER], ram[GROUNDED], ram[COYOTE] = 0, 0, 0
    set_word(ram, HERO_VY, pull(ram) * FLIP_KICK)
    set_word(ram, FLIPS, min(COUNT_LIMIT, word(ram, FLIPS) + 1))
    signal(ram, FLIP_UP if ram[GRAVITY] else FLIP_DOWN)
    x, y = hero_pixel(ram)
    spray(ram, (x + HERO_WIDTH // 2, y + HERO_HEIGHT // 2), SPARK, FLIP_SPARKS, (0, -pull(ram) * 6))


def belt_push(ram: Memory, room: Room) -> int:
    x, y = hero_pixel(ram)
    row_top = y + HERO_HEIGHT if pull(ram) > 0 else y - 1
    codes = {tile_code(ram, room, cell) for cell in cells(x, row_top, HERO_WIDTH, 1)}
    return (BELT_RIGHT in codes) * BELT_PUSH - (BELT_LEFT in codes) * BELT_PUSH


def land(ram: bytearray, speed: int) -> None:
    if abs(speed) < LANDING_SPEED and ram[AIRTIME] < LANDING_AIRTIME:
        return
    signal(ram, LAND)
    x, y = hero_pixel(ram)
    foot = y + HERO_HEIGHT if pull(ram) > 0 else y
    spray(ram, (x + HERO_WIDTH // 2, foot), DUST, LANDING_DUST, (0, -pull(ram) * 2))


def fall(ram: bytearray, room: Room) -> None:
    speed = clamp(signed_word(ram, HERO_VY) + pull(ram) * FALL_ACCEL, TERMINAL)
    set_word(ram, HERO_VY, speed)
    if slide(ram, room, 1, speed):
        set_word(ram, HERO_VY, 0)
    x, y = hero_pixel(ram)
    grounded = hero_blocked(ram, room, x, y + pull(ram))
    if grounded and not ram[GROUNDED]:
        land(ram, speed)
    ram[GROUNDED] = int(grounded)
    ram[COYOTE] = COYOTE_FRAMES if grounded else max(0, ram[COYOTE] - 1)
    ram[AIRTIME] = 0 if grounded else min(STRIDE_LIMIT, ram[AIRTIME] + 1)
    if grounded:
        set_word(ram, HERO_VY, 0)


def leave_trail(ram: bytearray) -> None:
    if ram[GROUNDED] or ram[AIRTIME] % TRAIL_EVERY:
        return
    slot = ram[TRAIL_NEXT]
    ram[TRAIL_NEXT] = (slot + 1) % TRAIL_POINTS
    base = TRAIL + slot * TRAIL_SIZE
    x, y = hero_pixel(ram)
    ram[base + TRAIL_LIFE] = TRAIL_FRAMES
    ram[base + TRAIL_X], ram[base + TRAIL_Y] = max(0, min(255, x)), max(0, min(255, y))
    ram[base + TRAIL_GRAVITY] = ram[GRAVITY]


def update_hero(ram: bytearray, room: Room, held: int, pressed: int) -> None:
    run(ram, held)
    flip(ram, pressed)
    push = belt_push(ram, room) if ram[GROUNDED] else 0
    if slide(ram, room, 0, signed_word(ram, HERO_VX)):
        set_word(ram, HERO_VX, 0)
    if push:
        slide(ram, room, 0, push)
    fall(ram, room)
    moving = ram[GROUNDED] and signed_word(ram, HERO_VX) != 0
    ram[STRIDE] = (ram[STRIDE] + 1) % (STRIDE_LIMIT + 1) if moving else 0
    leave_trail(ram)
