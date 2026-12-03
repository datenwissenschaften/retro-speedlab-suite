from retrospeedlab.games.hushbeat.codes import CONFETTI, SPARK
from retrospeedlab.games.hushbeat.layout import (
    BANNER,
    BANNER_KIND,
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
    POPUP_X,
    POPUP_Y,
    POPUPS,
    RNG,
    SHAKE,
    SOUND_EVENTS,
)
from retrospeedlab.games.hushbeat.tuning import BANNER_FRAMES, COLUMNS, PARTICLE_SCALE, PLAYFIELD_TOP, TILE
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_byte, set_word, signed_byte, word

FALLING_KINDS = frozenset({SPARK, CONFETTI})
PARTICLE_GRAVITY = 1
PARTICLE_TERMINAL = 10
PARTICLES_END = PARTICLES + PARTICLE_SLOTS * PARTICLE_SIZE
POPUPS_END = POPUPS + POPUP_SLOTS * POPUP_SIZE
POPUP_FRAMES = 36
SPREAD_RANGE = 256
WORD_LIMIT = 0xFFFF
HALF_TILE = TILE // 2


def signal(ram: bytearray, event: int) -> None:
    set_word(ram, SOUND_EVENTS, word(ram, SOUND_EVENTS) | event)


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def banner(ram: bytearray, kind: int) -> None:
    ram[BANNER], ram[BANNER_KIND] = BANNER_FRAMES, kind


def cell_center(cell: int) -> tuple[int, int]:
    return cell % COLUMNS * TILE + HALF_TILE, PLAYFIELD_TOP + cell // COLUMNS * TILE + HALF_TILE


def pop(ram: bytearray, kind: int, cell: int) -> None:
    slot = ram[POPUP_NEXT]
    ram[POPUP_NEXT] = (slot + 1) % POPUP_SLOTS
    base = POPUPS + slot * POPUP_SIZE
    x, y = cell_center(cell)
    ram[base + POPUP_LIFE], ram[base + POPUP_KIND] = POPUP_FRAMES, kind
    ram[base + POPUP_X], ram[base + POPUP_Y] = x, y - TILE


def emit(ram: bytearray, center: tuple[int, int], velocity: tuple[int, int], kind: int, life: int) -> None:
    slot = ram[PARTICLE_NEXT]
    ram[PARTICLE_NEXT] = (slot + 1) % PARTICLE_SLOTS
    base = PARTICLES + slot * PARTICLE_SIZE
    ram[base + PARTICLE_LIFE], ram[base + PARTICLE_KIND] = life, kind
    set_word(ram, base + PARTICLE_X, max(0, min(WORD_LIMIT, center[0] * PARTICLE_SCALE)))
    set_word(ram, base + PARTICLE_Y, max(0, min(WORD_LIMIT, center[1] * PARTICLE_SCALE)))
    set_byte(ram, base + PARTICLE_VX, velocity[0])
    set_byte(ram, base + PARTICLE_VY, velocity[1])


def spread(ram: bytearray, speed: int) -> int:
    return next_random(ram, RNG) * (2 * speed + 1) // SPREAD_RANGE - speed


def burst(ram: bytearray, center: tuple[int, int], kind: int, count: int, speed: int) -> None:
    for _ in range(count):
        emit(ram, center, (spread(ram, speed), spread(ram, speed)), kind, 16 + spread(ram, 6))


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


def tick_effects(ram: bytearray) -> None:
    ram[SHAKE] = max(0, ram[SHAKE] - 1)
    ram[BANNER] = max(0, ram[BANNER] - 1)
    for base in range(PARTICLES, PARTICLES_END, PARTICLE_SIZE):
        if ram[base + PARTICLE_LIFE]:
            move_particle(ram, base)
    for base in range(POPUPS, POPUPS_END, POPUP_SIZE):
        ram[base + POPUP_LIFE] = max(0, ram[base + POPUP_LIFE] - 1)
