from retrospeedlab.games.quilt_night.codes import SPARKLE, STAR
from retrospeedlab.games.quilt_night.layout import (
    BANNER,
    BANNER_TIMER,
    FLASH,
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
    POPUP_TIMER,
    POPUP_X,
    POPUP_Y,
    SAFE_TIMER,
    SHAKE,
    SOUND_EVENTS,
)
from retrospeedlab.games.quilt_night.tuning import (
    BANNER_FRAMES,
    BYTE_LIMIT,
    FIELD_LEFT,
    FIELD_TOP,
    FLASH_FRAMES,
    POPUP_FRAMES,
    SCREEN_HEIGHT,
)
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_byte, set_word, signed_byte, word

SPREAD_RANGE = 256
GRAVITY_EVERY = 4
TERMINAL = 2
BASE_LIFE = 16
LIFE_SPREAD = 6
FLOATING = frozenset({SPARKLE, STAR})
TIMERS = (SHAKE, FLASH, BANNER_TIMER, POPUP_TIMER, SAFE_TIMER)
PARTICLES_END = PARTICLES + PARTICLE_SLOTS * PARTICLE_SIZE


def signal(ram: bytearray, event: int) -> None:
    set_word(ram, SOUND_EVENTS, word(ram, SOUND_EVENTS) | event)


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def flash(ram: bytearray) -> None:
    ram[FLASH] = FLASH_FRAMES


def banner(ram: bytearray, kind: int) -> None:
    ram[BANNER], ram[BANNER_TIMER] = kind, BANNER_FRAMES


def popup(ram: bytearray, x: int, y: int) -> None:
    ram[POPUP_TIMER], ram[POPUP_X], ram[POPUP_Y] = POPUP_FRAMES, x, y


def spread(ram: bytearray, speed: int) -> int:
    return next_random(ram, FX_RNG) * (2 * speed + 1) // SPREAD_RANGE - speed


def emit(ram: bytearray, spot: tuple[int, int], velocity: tuple[int, int], kind: int, life: int) -> None:
    slot = ram[PARTICLE_NEXT] % PARTICLE_SLOTS
    ram[PARTICLE_NEXT] = (slot + 1) % PARTICLE_SLOTS
    base = PARTICLES + slot * PARTICLE_SIZE
    ram[base + PARTICLE_LIFE], ram[base + PARTICLE_KIND] = max(1, min(BYTE_LIMIT, life)), kind
    ram[base + PARTICLE_X] = max(0, min(BYTE_LIMIT, spot[0] + FIELD_LEFT))
    ram[base + PARTICLE_Y] = max(0, min(SCREEN_HEIGHT - 1, spot[1] + FIELD_TOP))
    set_byte(ram, base + PARTICLE_VX, velocity[0])
    set_byte(ram, base + PARTICLE_VY, velocity[1])


def burst(ram: bytearray, spot: tuple[int, int], kind: int, count: int, speed: int) -> None:
    for _ in range(count):
        velocity = (spread(ram, speed), spread(ram, speed) - speed // 2)
        emit(ram, spot, velocity, kind, BASE_LIFE + spread(ram, LIFE_SPREAD))


def move_particle(ram: bytearray, base: int) -> None:
    ram[base + PARTICLE_LIFE] -= 1
    vy = signed_byte(ram, base + PARTICLE_VY)
    if ram[base + PARTICLE_KIND] not in FLOATING and ram[base + PARTICLE_LIFE] % GRAVITY_EVERY == 0:
        vy = min(TERMINAL, vy + 1)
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
    for slot, life in enumerate(lives):
        if life:
            move_particle(ram, PARTICLES + slot * PARTICLE_SIZE)
