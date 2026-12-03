from retrospeedlab.games.counterfall.codes import SHARD, SPARK
from retrospeedlab.games.counterfall.layout import (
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
    RNG,
    SHAKE,
    SOUND_EVENTS,
    TRAIL,
    TRAIL_LIFE,
    TRAIL_POINTS,
    TRAIL_SIZE,
)
from retrospeedlab.games.counterfall.tuning import PARTICLE_SCALE
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_byte, set_word, signed_byte, word

FALLING_KINDS = frozenset({SPARK, SHARD})
PARTICLE_GRAVITY = 1
PARTICLE_TERMINAL = 12
PARTICLES_END = PARTICLES + PARTICLE_SLOTS * PARTICLE_SIZE
TRAIL_END = TRAIL + TRAIL_POINTS * TRAIL_SIZE
SPREAD_RANGE = 256
WORD_LIMIT = 0xFFFF


def signal(ram: bytearray, event: int) -> None:
    set_word(ram, SOUND_EVENTS, word(ram, SOUND_EVENTS) | event)


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def emit(ram: bytearray, x: int, y: int, velocity: tuple[int, int], kind: int, life: int) -> None:
    slot = ram[PARTICLE_NEXT]
    ram[PARTICLE_NEXT] = (slot + 1) % PARTICLE_SLOTS
    base = PARTICLES + slot * PARTICLE_SIZE
    ram[base + PARTICLE_LIFE], ram[base + PARTICLE_KIND] = life, kind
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
        velocity = (push[0] + spread(ram, 3), push[1] + spread(ram, 3))
        emit(ram, center[0] + spread(ram, 4), center[1], velocity, kind, 12 + spread(ram, 4))


def move_particle(ram: bytearray, base: int, pull: int) -> None:
    ram[base + PARTICLE_LIFE] -= 1
    vy = signed_byte(ram, base + PARTICLE_VY)
    if ram[base + PARTICLE_KIND] in FALLING_KINDS:
        vy = max(-PARTICLE_TERMINAL, min(PARTICLE_TERMINAL, vy + pull * PARTICLE_GRAVITY))
        set_byte(ram, base + PARTICLE_VY, vy)
    x = word(ram, base + PARTICLE_X) + signed_byte(ram, base + PARTICLE_VX)
    y = word(ram, base + PARTICLE_Y) + vy
    set_word(ram, base + PARTICLE_X, max(0, min(WORD_LIMIT, x)))
    set_word(ram, base + PARTICLE_Y, max(0, min(WORD_LIMIT, y)))


def tick_effects(ram: bytearray, pull: int) -> None:
    ram[SHAKE] = max(0, ram[SHAKE] - 1)
    for base in range(PARTICLES, PARTICLES_END, PARTICLE_SIZE):
        if ram[base + PARTICLE_LIFE]:
            move_particle(ram, base, pull)
    for base in range(TRAIL, TRAIL_END, TRAIL_SIZE):
        if ram[base + TRAIL_LIFE]:
            ram[base + TRAIL_LIFE] -= 1
