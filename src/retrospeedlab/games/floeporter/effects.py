from retrospeedlab.games.floeporter.codes import SPARKLE
from retrospeedlab.games.floeporter.layout import (
    BANNER,
    BANNER_TIMER,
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
    REFUSED,
    SHAKE,
    SOUND_EVENTS,
)
from retrospeedlab.games.floeporter.tuning import (
    BANNER_FRAMES,
    BYTE_LIMIT,
    COLUMNS,
    FIELD_LEFT,
    FIELD_TOP,
    SCREEN_HEIGHT,
    TILE,
)
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_byte, set_word, signed_byte, word

PARTICLE_GRAVITY = 1
PARTICLE_TERMINAL = 3
PARTICLES_END = PARTICLES + PARTICLE_SLOTS * PARTICLE_SIZE
SPREAD_RANGE = 256
GRAVITY_EVERY = 3
BASE_LIFE = 14
LIFE_SPREAD = 5
TIMERS = (SHAKE, BANNER_TIMER, REFUSED)


def signal(ram: bytearray, event: int) -> None:
    set_word(ram, SOUND_EVENTS, word(ram, SOUND_EVENTS) | event)


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def banner(ram: bytearray, kind: int) -> None:
    ram[BANNER], ram[BANNER_TIMER] = kind, BANNER_FRAMES


def tile_center(index: int) -> tuple[int, int]:
    row, column = divmod(index, COLUMNS)
    return FIELD_LEFT + column * TILE + TILE // 2, FIELD_TOP + row * TILE + TILE // 2


def spread(ram: bytearray, speed: int) -> int:
    return next_random(ram, FX_RNG) * (2 * speed + 1) // SPREAD_RANGE - speed


def emit(ram: bytearray, spot: tuple[int, int], velocity: tuple[int, int], kind: int, life: int) -> None:
    slot = ram[PARTICLE_NEXT] % PARTICLE_SLOTS
    ram[PARTICLE_NEXT] = (slot + 1) % PARTICLE_SLOTS
    base = PARTICLES + slot * PARTICLE_SIZE
    ram[base + PARTICLE_LIFE], ram[base + PARTICLE_KIND] = max(1, min(BYTE_LIMIT, life)), kind
    ram[base + PARTICLE_X] = max(0, min(BYTE_LIMIT, spot[0]))
    ram[base + PARTICLE_Y] = max(0, min(BYTE_LIMIT, spot[1]))
    set_byte(ram, base + PARTICLE_VX, velocity[0])
    set_byte(ram, base + PARTICLE_VY, velocity[1])


def burst(ram: bytearray, spot: tuple[int, int], kind: int, count: int, speed: int) -> None:
    for _ in range(count):
        velocity = (spread(ram, speed), spread(ram, speed) - speed // 2)
        emit(ram, spot, velocity, kind, BASE_LIFE + spread(ram, LIFE_SPREAD))


def burst_at(ram: bytearray, index: int, kind: int, count: int) -> None:
    burst(ram, tile_center(index), kind, count, 2)


def move_particle(ram: bytearray, base: int) -> None:
    ram[base + PARTICLE_LIFE] -= 1
    vy = signed_byte(ram, base + PARTICLE_VY)
    if ram[base + PARTICLE_KIND] != SPARKLE and ram[base + PARTICLE_LIFE] % GRAVITY_EVERY == 0:
        vy = min(PARTICLE_TERMINAL, vy + PARTICLE_GRAVITY)
        set_byte(ram, base + PARTICLE_VY, vy)
    x = ram[base + PARTICLE_X] + signed_byte(ram, base + PARTICLE_VX)
    y = ram[base + PARTICLE_Y] + vy
    if not 0 <= x <= BYTE_LIMIT or not 0 <= y < SCREEN_HEIGHT:
        ram[base + PARTICLE_LIFE] = 0
        return
    ram[base + PARTICLE_X], ram[base + PARTICLE_Y] = x, y


def tick_effects(ram: bytearray) -> None:
    for address in TIMERS:
        ram[address] = max(0, ram[address] - 1)
    lives = ram[PARTICLES + PARTICLE_LIFE : PARTICLES_END : PARTICLE_SIZE]
    if not any(lives):
        return
    for slot, life in enumerate(lives):
        if life:
            move_particle(ram, PARTICLES + slot * PARTICLE_SIZE)
