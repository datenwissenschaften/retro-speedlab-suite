from retrospeedlab.games.blinkwisp.blueprint import Room
from retrospeedlab.games.blinkwisp.body import hero_center
from retrospeedlab.games.blinkwisp.codes import BURN, SPARK
from retrospeedlab.games.blinkwisp.effects import burst, feat, signal
from retrospeedlab.games.blinkwisp.grid import WISP_SOLID, cell_center, wisp_tile
from retrospeedlab.games.blinkwisp.harm import hurt
from retrospeedlab.games.blinkwisp.layout import (
    MOTH_ALIVE,
    MOTH_PHASE,
    MOTH_SIZE,
    MOTH_SLOTS,
    MOTH_X,
    MOTH_Y,
    MOTHS,
    ROOM_CLOCK,
    WISP_FLYING,
    WISP_X,
    WISP_Y,
)
from retrospeedlab.games.blinkwisp.tuning import (
    CONTACT_REACH,
    DIVE_REACH,
    MOTH_DIVE_SPEED,
    MOTH_HALF,
    MOTH_LURED_SPEED,
    MOTH_SPEED,
    MOTH_WAKE,
    SUBPIXELS,
)
from retrospeedlab.games.shared.ram import Memory, set_word, word

BURN_POINTS = 150
PHASE_STEP = 37
WOBBLE = (0, 5, 9, 11, 12, 11, 9, 5, 0, -5, -9, -11, -12, -11, -9, -5)
WOBBLE_SLOWNESS = 4
QUARTER = len(WOBBLE) // 4
SLOTS = tuple(MOTHS + slot * MOTH_SIZE for slot in range(MOTH_SLOTS))


def spawn_moths(ram: bytearray, room: Room) -> None:
    for slot, base in enumerate(SLOTS):
        ram[base : base + MOTH_SIZE] = bytes(MOTH_SIZE)
        if slot < len(room.moths):
            x, y = cell_center(room.moths[slot])
            add_moth(ram, base, x, y, slot * PHASE_STEP)


def add_moth(ram: bytearray, base: int, x: int, y: int, phase: int) -> None:
    ram[base + MOTH_ALIVE] = 1
    set_word(ram, base + MOTH_X, x * SUBPIXELS)
    set_word(ram, base + MOTH_Y, y * SUBPIXELS)
    ram[base + MOTH_PHASE] = phase & 0xFF


def living(ram: Memory) -> list[int]:
    return [base for base in SLOTS if ram[base + MOTH_ALIVE]]


def moth_center(ram: Memory, base: int) -> tuple[int, int]:
    return word(ram, base + MOTH_X) // SUBPIXELS, word(ram, base + MOTH_Y) // SUBPIXELS


def near(a: tuple[int, int], b: tuple[int, int], reach: int) -> bool:
    return abs(a[0] - b[0]) < reach and abs(a[1] - b[1]) < reach


def burn(ram: bytearray, base: int) -> None:
    ram[base + MOTH_ALIVE] = 0
    x, y = moth_center(ram, base)
    burst(ram, x, y, SPARK, 4)
    signal(ram, BURN)
    feat(ram, x, y - 10, BURN_POINTS)


def burn_near(ram: bytearray, x: int, y: int, reach: int) -> None:
    for base in living(ram):
        if near(moth_center(ram, base), (x, y), reach):
            burn(ram, base)


def lure(ram: Memory) -> tuple[int, int]:
    return (word(ram, WISP_X), word(ram, WISP_Y)) if ram[WISP_FLYING] else hero_center(ram)


def free(ram: Memory, room: Room, x: int, y: int) -> bool:
    return all(
        wisp_tile(ram, room, x + dx, y + dy) not in WISP_SOLID
        for dx in (-MOTH_HALF, MOTH_HALF)
        for dy in (-MOTH_HALF, MOTH_HALF)
    )


def toward(value: int, goal: int, speed: int) -> int:
    return max(-speed, min(speed, goal - value))


def pace(ram: Memory, base: int, goal: tuple[int, int]) -> int:
    if not ram[WISP_FLYING]:
        return MOTH_SPEED
    return MOTH_DIVE_SPEED if near(moth_center(ram, base), goal, DIVE_REACH) else MOTH_LURED_SPEED


def fly_moth(ram: bytearray, room: Room, base: int, goal: tuple[int, int]) -> None:
    phase = ram[base + MOTH_PHASE] // WOBBLE_SLOWNESS
    speed = pace(ram, base, goal)
    wobble = 0 if speed == MOTH_DIVE_SPEED else 1
    x, y = word(ram, base + MOTH_X), word(ram, base + MOTH_Y)
    goal_x = (goal[0] + wobble * WOBBLE[phase % len(WOBBLE)]) * SUBPIXELS
    goal_y = (goal[1] + wobble * WOBBLE[(phase + QUARTER) % len(WOBBLE)]) * SUBPIXELS
    moved_x = x + toward(x, goal_x, speed)
    if free(ram, room, moved_x // SUBPIXELS, y // SUBPIXELS):
        x = moved_x
    moved_y = y + toward(y, goal_y, speed)
    if free(ram, room, x // SUBPIXELS, moved_y // SUBPIXELS):
        y = moved_y
    set_word(ram, base + MOTH_X, x)
    set_word(ram, base + MOTH_Y, y)
    ram[base + MOTH_PHASE] = (ram[base + MOTH_PHASE] + 1) & 0xFF


def update_moths(ram: bytearray, room: Room) -> None:
    ram[ROOM_CLOCK] = min(0xFF, ram[ROOM_CLOCK] + 1)
    if ram[ROOM_CLOCK] < MOTH_WAKE and not ram[WISP_FLYING]:
        return
    goal = lure(ram)
    hero = hero_center(ram)
    for base in living(ram):
        fly_moth(ram, room, base, goal)
        center = moth_center(ram, base)
        if ram[WISP_FLYING] and near(center, (word(ram, WISP_X), word(ram, WISP_Y)), CONTACT_REACH):
            burn(ram, base)
        elif near(center, hero, CONTACT_REACH):
            hurt(ram, *center)
