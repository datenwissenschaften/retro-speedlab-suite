from retrospeedlab.games.deepset.codes import CHIP, DROP, EMBER, SPARK
from retrospeedlab.games.deepset.layout import (
    BANNER,
    PARTICLE_KIND,
    PARTICLE_LIFE,
    PARTICLE_NEXT,
    PARTICLE_SIZE,
    PARTICLE_SLOTS,
    PARTICLE_VX,
    PARTICLE_VY,
    PARTICLE_X,
    PARTICLE_Y,
    PARTICLES,
    POPUP_KIND,
    POPUP_LIFE,
    POPUP_NEXT,
    POPUP_SIZE,
    POPUP_SLOTS,
    POPUP_VALUE,
    POPUP_X,
    POPUP_Y,
    POPUPS,
    RNG,
    SHAKE,
    SOUND_EVENTS,
    TRAIL,
    TRAIL_LIFE,
    TRAIL_POINTS,
    TRAIL_SIZE,
)
from retrospeedlab.games.deepset.tuning import PARTICLE_SCALE, POPUP_FRAMES
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_byte, set_word, signed_byte, word

FALLING_KINDS = frozenset({SPARK, CHIP, EMBER, DROP})
PARTICLE_GRAVITY = 1
PARTICLE_TERMINAL = 14
PARTICLES_END = PARTICLES + PARTICLE_SLOTS * PARTICLE_SIZE
POPUPS_END = POPUPS + POPUP_SLOTS * POPUP_SIZE
TRAIL_END = TRAIL + TRAIL_POINTS * TRAIL_SIZE
SPREAD_RANGE = 256
WORD_LIMIT = 0xFFFF
BYTE_LIMIT = 0xFF
POPUP_RISE_EVERY = 2


def signal(ram: bytearray, event: int) -> None:
    set_word(ram, SOUND_EVENTS, word(ram, SOUND_EVENTS) | event)


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def emit(ram: bytearray, x: int, y: int, velocity: tuple[int, int], kind: int, life: int) -> None:
    slot = ram[PARTICLE_NEXT]
    ram[PARTICLE_NEXT] = (slot + 1) % PARTICLE_SLOTS
    base = PARTICLES + slot * PARTICLE_SIZE
    ram[base + PARTICLE_LIFE], ram[base + PARTICLE_KIND] = max(1, life), kind
    set_word(ram, base + PARTICLE_X, max(0, min(WORD_LIMIT, x * PARTICLE_SCALE)))
    set_word(ram, base + PARTICLE_Y, max(0, min(WORD_LIMIT, y * PARTICLE_SCALE)))
    set_byte(ram, base + PARTICLE_VX, velocity[0])
    set_byte(ram, base + PARTICLE_VY, velocity[1])


def spread(ram: bytearray, speed: int) -> int:
    return next_random(ram, RNG) * (2 * speed + 1) // SPREAD_RANGE - speed


def burst(ram: bytearray, center: tuple[int, int], kind: int, count: int, speed: int) -> None:
    for _ in range(count):
        emit(ram, center[0], center[1], (spread(ram, speed), spread(ram, speed)), kind, 14 + spread(ram, 6))


def spray(ram: bytearray, center: tuple[int, int], kind: int, count: int, push: tuple[int, int]) -> None:
    for _ in range(count):
        velocity = (push[0] + spread(ram, 4), push[1] + spread(ram, 3))
        emit(ram, center[0] + spread(ram, 4), center[1], velocity, kind, 12 + spread(ram, 4))


def popup(ram: bytearray, center: tuple[int, int], kind: int, value: int) -> None:
    slot = ram[POPUP_NEXT]
    ram[POPUP_NEXT] = (slot + 1) % POPUP_SLOTS
    base = POPUPS + slot * POPUP_SIZE
    ram[base + POPUP_LIFE], ram[base + POPUP_KIND] = POPUP_FRAMES, kind
    ram[base + POPUP_VALUE] = min(BYTE_LIMIT, value)
    ram[base + POPUP_X] = max(0, min(BYTE_LIMIT, center[0]))
    set_word(ram, base + POPUP_Y, max(0, min(WORD_LIMIT, center[1])))


def move_particle(ram: bytearray, base: int) -> None:
    ram[base + PARTICLE_LIFE] -= 1
    vy = signed_byte(ram, base + PARTICLE_VY)
    if ram[base + PARTICLE_KIND] in FALLING_KINDS:
        vy = min(PARTICLE_TERMINAL, vy + PARTICLE_GRAVITY)
        set_byte(ram, base + PARTICLE_VY, vy)
    x = word(ram, base + PARTICLE_X) + signed_byte(ram, base + PARTICLE_VX)
    y = word(ram, base + PARTICLE_Y) + vy
    set_word(ram, base + PARTICLE_X, max(0, min(WORD_LIMIT, x)))
    set_word(ram, base + PARTICLE_Y, max(0, min(WORD_LIMIT, y)))


def lift_popup(ram: bytearray, base: int) -> None:
    ram[base + POPUP_LIFE] -= 1
    if ram[base + POPUP_LIFE] % POPUP_RISE_EVERY == 0:
        set_word(ram, base + POPUP_Y, max(0, word(ram, base + POPUP_Y) - 1))


def tick_effects(ram: bytearray) -> None:
    ram[SHAKE] = max(0, ram[SHAKE] - 1)
    ram[BANNER] = max(0, ram[BANNER] - 1)
    for base in range(PARTICLES, PARTICLES_END, PARTICLE_SIZE):
        if ram[base + PARTICLE_LIFE]:
            move_particle(ram, base)
    for base in range(POPUPS, POPUPS_END, POPUP_SIZE):
        if ram[base + POPUP_LIFE]:
            lift_popup(ram, base)
    for base in range(TRAIL, TRAIL_END, TRAIL_SIZE):
        if ram[base + TRAIL_LIFE]:
            ram[base + TRAIL_LIFE] -= 1
