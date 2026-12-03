import math

from retrospeedlab.games.shared.ram import Memory, set_triple, set_word, signed_byte, triple, word
from retrospeedlab.games.sumspire.codes import FLIER, HOPPER, MINION, WALKER, WARDEN
from retrospeedlab.games.sumspire.floors import Floor
from retrospeedlab.games.sumspire.layout import (
    FOE_DIRECTION,
    FOE_HOME,
    FOE_KIND,
    FOE_SIZE,
    FOE_SLOTS,
    FOE_TIMER,
    FOE_VALUE,
    FOE_VY,
    FOE_X,
    FOE_X_SUB,
    FOE_Y,
    FOE_Y_SUB,
    FOES,
)
from retrospeedlab.games.sumspire.terrain import floored, walled
from retrospeedlab.games.sumspire.tuning import TILE

SPRITE_SIZES = {WARDEN: 24}
NORMAL_SPRITE = 16
BOXES = {WARDEN: (2, 2, 20, 22), MINION: (2, 4, 12, 12)}
NORMAL_BOX = (2, 3, 12, 13)
WALK_STEP = 0x80
FLY_STEP = 0xC0
HOP_PERIOD = 80
HOP_SPEED = 50
HOP_STAGGER = 17
FALL_STEP = 2
FOE_GRAVITY = 3
FOE_MAX_FALL = 64
SUB_SHIFT = 4
SUB_MASK = 0xF
WAVE_STEPS = 64
WAVE_HEIGHT = 5
WAVE = tuple(round(WAVE_HEIGHT * math.sin(math.tau * index / WAVE_STEPS)) for index in range(WAVE_STEPS))


def sprite_size(kind: int) -> int:
    return SPRITE_SIZES[kind] if kind in SPRITE_SIZES else NORMAL_SPRITE


def foe_box(kind: int) -> tuple[int, int, int, int]:
    return BOXES[kind] if kind in BOXES else NORMAL_BOX


def foe_bases() -> range:
    return range(FOES, FOES + FOE_SLOTS * FOE_SIZE, FOE_SIZE)


def living(ram: Memory) -> list[int]:
    return [base for base in foe_bases() if ram[base + FOE_KIND]]


def foe_value(ram: Memory, base: int) -> int:
    return triple(ram, base + FOE_VALUE)


def foe_center(ram: Memory, base: int) -> tuple[int, int]:
    half = sprite_size(ram[base + FOE_KIND]) // 2
    return word(ram, base + FOE_X) + half, ram[base + FOE_Y] + half


def place_foe(ram: bytearray, base: int, kind: int, x: int, y: int, value: int) -> None:
    ram[base : base + FOE_SIZE] = bytes(FOE_SIZE)
    ram[base + FOE_KIND] = kind
    set_word(ram, base + FOE_X, x)
    ram[base + FOE_Y] = ram[base + FOE_HOME] = y
    ram[base + FOE_DIRECTION] = 1
    set_triple(ram, base + FOE_VALUE, value)


def spawn_foes(ram: bytearray, floor: Floor) -> None:
    for base, (kind, column, row, value) in zip(foe_bases(), floor.foes):
        size = sprite_size(kind)
        place_foe(ram, base, kind, column * TILE + (TILE - size) // 2, row * TILE + TILE - size, value)
        ram[base + FOE_TIMER] = column * HOP_STAGGER % HOP_PERIOD


def step_x(ram: bytearray, base: int, step: int) -> None:
    carried = ram[base + FOE_X_SUB] + step
    ram[base + FOE_X_SUB] = carried & 0xFF
    direction = 1 if ram[base + FOE_DIRECTION] else -1
    set_word(ram, base + FOE_X, word(ram, base + FOE_X) + (carried >> 8) * direction)


def walk(ram: bytearray, floor: Floor, base: int, step: int) -> None:
    x, y = word(ram, base + FOE_X), ram[base + FOE_Y]
    if not floored(ram, floor, x + TILE // 2, y + TILE):
        ram[base + FOE_Y] = y + FALL_STEP
        return
    ahead = x + TILE if ram[base + FOE_DIRECTION] else x - 1
    if walled(ram, floor, ahead, y + TILE // 2) or not floored(ram, floor, ahead, y + TILE):
        ram[base + FOE_DIRECTION] ^= 1
        return
    step_x(ram, base, step)


def fly(ram: bytearray, floor: Floor, base: int) -> None:
    x = word(ram, base + FOE_X)
    ahead = x + TILE if ram[base + FOE_DIRECTION] else x - 1
    if walled(ram, floor, ahead, ram[base + FOE_HOME] + TILE // 2):
        ram[base + FOE_DIRECTION] ^= 1
    else:
        step_x(ram, base, FLY_STEP)
    ram[base + FOE_TIMER] = (ram[base + FOE_TIMER] + 1) % WAVE_STEPS
    ram[base + FOE_Y] = ram[base + FOE_HOME] + WAVE[ram[base + FOE_TIMER]]


def drop(ram: bytearray, base: int, velocity: int) -> int:
    total = (ram[base + FOE_Y] << SUB_SHIFT | ram[base + FOE_Y_SUB]) + velocity
    ram[base + FOE_Y], ram[base + FOE_Y_SUB] = total >> SUB_SHIFT, total & SUB_MASK
    return min(FOE_MAX_FALL, velocity + FOE_GRAVITY)


def hop(ram: bytearray, base: int) -> None:
    velocity = signed_byte(ram, base + FOE_VY)
    if not velocity and ram[base + FOE_Y] == ram[base + FOE_HOME]:
        ram[base + FOE_TIMER] += 1
        if ram[base + FOE_TIMER] < HOP_PERIOD:
            return
        ram[base + FOE_TIMER], velocity = 0, -HOP_SPEED
    velocity = drop(ram, base, velocity)
    if velocity > 0 and ram[base + FOE_Y] >= ram[base + FOE_HOME]:
        ram[base + FOE_Y], ram[base + FOE_Y_SUB], velocity = ram[base + FOE_HOME], 0, 0
    ram[base + FOE_VY] = velocity & 0xFF


def move_foe(ram: bytearray, floor: Floor, base: int) -> None:
    kind = ram[base + FOE_KIND]
    if kind == WALKER:
        walk(ram, floor, base, WALK_STEP)
    elif kind == FLIER:
        fly(ram, floor, base)
    elif kind == HOPPER:
        hop(ram, base)
