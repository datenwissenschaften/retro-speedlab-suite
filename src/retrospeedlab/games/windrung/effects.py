from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_byte, set_word, signed_byte, word
from retrospeedlab.games.windrung.codes import CONFETTI, PAPER
from retrospeedlab.games.windrung.layout import (
    BANNER,
    BANNER_TIMER,
    BANNER_VALUE,
    FX_RNG,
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
    SHAKE,
    SOUND_EVENTS,
)
from retrospeedlab.games.windrung.tuning import BANNER_FRAMES, BYTE_LIMIT, COUNT_LIMIT, FIELD_HEIGHT

PARTICLE_GRAVITY = 1
PARTICLE_TERMINAL = 3
PARTICLES_END = PARTICLES + PARTICLE_SLOTS * PARTICLE_SIZE
SPREAD_RANGE = 256
GRAVITY_EVERY = 3
BASE_LIFE = 18
LIFE_SPREAD = 6
FLOATING = frozenset({PAPER, CONFETTI})
TIMERS = (SHAKE, BANNER_TIMER)


def signal(ram: bytearray, event: int) -> None:
    set_word(ram, SOUND_EVENTS, word(ram, SOUND_EVENTS) | event)


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def banner(ram: bytearray, kind: int, value: int) -> None:
    ram[BANNER], ram[BANNER_TIMER], ram[BANNER_VALUE] = kind, BANNER_FRAMES, min(BYTE_LIMIT, value)


def spread(ram: bytearray, speed: int) -> int:
    return next_random(ram, FX_RNG) * (2 * speed + 1) // SPREAD_RANGE - speed


def emit(ram: bytearray, spot: tuple[int, int], velocity: tuple[int, int], kind: int, life: int) -> None:
    slot = ram[PARTICLE_NEXT] % PARTICLE_SLOTS
    ram[PARTICLE_NEXT] = (slot + 1) % PARTICLE_SLOTS
    base = PARTICLES + slot * PARTICLE_SIZE
    ram[base + PARTICLE_LIFE], ram[base + PARTICLE_KIND] = max(1, min(BYTE_LIMIT, life)), kind
    set_word(ram, base + PARTICLE_X, max(0, min(COUNT_LIMIT, spot[0])))
    ram[base + PARTICLE_Y] = max(0, min(BYTE_LIMIT, spot[1]))
    set_byte(ram, base + PARTICLE_VX, velocity[0])
    set_byte(ram, base + PARTICLE_VY, velocity[1])


def burst(ram: bytearray, spot: tuple[int, int], kind: int, count: int, speed: int) -> None:
    for _ in range(count):
        velocity = (spread(ram, speed), spread(ram, speed) - speed // 2)
        emit(ram, spot, velocity, kind, BASE_LIFE + spread(ram, LIFE_SPREAD))


def move_particle(ram: bytearray, base: int) -> None:
    ram[base + PARTICLE_LIFE] -= 1
    vy = signed_byte(ram, base + PARTICLE_VY)
    every = GRAVITY_EVERY * 2 if ram[base + PARTICLE_KIND] in FLOATING else GRAVITY_EVERY
    if ram[base + PARTICLE_LIFE] % every == 0:
        vy = min(PARTICLE_TERMINAL, vy + PARTICLE_GRAVITY)
        set_byte(ram, base + PARTICLE_VY, vy)
    x = word(ram, base + PARTICLE_X) + signed_byte(ram, base + PARTICLE_VX)
    y = ram[base + PARTICLE_Y] + vy
    if not 0 <= x <= COUNT_LIMIT or not 0 <= y < FIELD_HEIGHT:
        ram[base + PARTICLE_LIFE] = 0
        return
    set_word(ram, base + PARTICLE_X, x)
    ram[base + PARTICLE_Y] = y


def tick_effects(ram: bytearray) -> None:
    for address in TIMERS:
        ram[address] = max(0, ram[address] - 1)
    lives = ram[PARTICLES + PARTICLE_LIFE : PARTICLES_END : PARTICLE_SIZE]
    if not any(lives):
        return
    for slot, life in enumerate(lives):
        if life:
            move_particle(ram, PARTICLES + slot * PARTICLE_SIZE)
