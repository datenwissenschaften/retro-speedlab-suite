from retrospeedlab.games.hailward.codes import DROP, FOAM, GLITTER, MUSIC, SPARK, SPLINTER
from retrospeedlab.games.hailward.layout import (
    BANNER,
    BANNER_KIND,
    BANNER_VALUE,
    FX_RNG,
    MODE,
    MODE_TIMER,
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
    POPUP_SIZE,
    POPUP_SLOTS,
    POPUP_TIMER,
    POPUP_VALUE,
    POPUP_X,
    POPUP_Y,
    POPUPS,
    SHAKE,
    SOUND_EVENTS,
)
from retrospeedlab.games.hailward.tuning import BANNER_FRAMES, POPUP_FRAMES
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_byte, set_word, signed_byte, word

QUARTER = 4
FALLING = frozenset({DROP, GLITTER, SPARK, SPLINTER, FOAM})
PARTICLES_END = PARTICLES + PARTICLE_SLOTS * PARTICLE_SIZE
POPUPS_END = POPUPS + POPUP_SLOTS * POPUP_SIZE
POPUP_RISE_EVERY = 2
FAR_OFF = 0x7FFF
BYTE = 0xFF


def signal(ram: bytearray, event: int) -> None:
    set_word(ram, SOUND_EVENTS, word(ram, SOUND_EVENTS) | event)


def cue(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames
    signal(ram, MUSIC)


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def banner(ram: bytearray, kind: int, value: int) -> None:
    ram[BANNER], ram[BANNER_KIND], ram[BANNER_VALUE] = BANNER_FRAMES, kind, value & BYTE


def fx_random(ram: bytearray) -> int:
    return next_random(ram, FX_RNG)


def particle(ram: bytearray, kind: int, spot: tuple[int, int], velocity: tuple[int, int], life: int) -> None:
    base = PARTICLES + ram[PARTICLE_NEXT] * PARTICLE_SIZE
    ram[PARTICLE_NEXT] = (ram[PARTICLE_NEXT] + 1) % PARTICLE_SLOTS
    ram[base + PARTICLE_LIFE], ram[base + PARTICLE_KIND] = life, kind
    set_word(ram, base + PARTICLE_X, spot[0] * QUARTER)
    set_word(ram, base + PARTICLE_Y, spot[1] * QUARTER)
    set_byte(ram, base + PARTICLE_VX, velocity[0])
    set_byte(ram, base + PARTICLE_VY, velocity[1])


def burst(ram: bytearray, kind: int, spot: tuple[int, int], count: int, speed: int) -> None:
    for _ in range(count):
        vx = fx_random(ram) % (2 * speed + 1) - speed
        vy = -(fx_random(ram) % (speed + 1)) - speed // 2
        particle(ram, kind, spot, (vx, vy), 14 + fx_random(ram) % 12)


def popup(ram: bytearray, spot: tuple[int, int], kind: int, value: int) -> None:
    timers = [ram[POPUPS + slot * POPUP_SIZE + POPUP_TIMER] for slot in range(POPUP_SLOTS)]
    base = POPUPS + timers.index(min(timers)) * POPUP_SIZE
    ram[base + POPUP_TIMER], ram[base + POPUP_KIND], ram[base + POPUP_VALUE] = POPUP_FRAMES, kind, value & BYTE
    ram[base + POPUP_X], ram[base + POPUP_Y] = max(0, min(BYTE, spot[0])), max(0, min(BYTE, spot[1]))


def tick_particle(ram: bytearray, base: int) -> None:
    ram[base + PARTICLE_LIFE] -= 1
    vx, vy = signed_byte(ram, base + PARTICLE_VX), signed_byte(ram, base + PARTICLE_VY)
    x, y = word(ram, base + PARTICLE_X) + vx, word(ram, base + PARTICLE_Y) + vy
    set_word(ram, base + PARTICLE_X, max(0, min(FAR_OFF, x)))
    set_word(ram, base + PARTICLE_Y, max(0, min(FAR_OFF, y)))
    if ram[base + PARTICLE_KIND] in FALLING:
        set_byte(ram, base + PARTICLE_VY, min(24, vy + 1))


def tick_effects(ram: bytearray, frame: int) -> None:
    ram[SHAKE] = max(0, ram[SHAKE] - 1)
    ram[BANNER] = max(0, ram[BANNER] - 1)
    for base in range(PARTICLES, PARTICLES_END, PARTICLE_SIZE):
        if ram[base + PARTICLE_LIFE]:
            tick_particle(ram, base)
    rise = int(frame % POPUP_RISE_EVERY == 0)
    for base in range(POPUPS, POPUPS_END, POPUP_SIZE):
        if ram[base + POPUP_TIMER]:
            ram[base + POPUP_TIMER] -= 1
            ram[base + POPUP_Y] = max(0, ram[base + POPUP_Y] - rise)
