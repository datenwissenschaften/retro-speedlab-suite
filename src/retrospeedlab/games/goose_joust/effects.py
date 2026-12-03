from retrospeedlab.games.goose_joust.codes import FEATHER
from retrospeedlab.games.goose_joust.layout import (
    BANNER,
    BANNER_KIND,
    BANNER_VALUE,
    EFFECT_KIND,
    EFFECT_SIZE,
    EFFECT_TIMER,
    EFFECT_VALUE,
    EFFECT_X,
    EFFECT_Y,
    PARTICLE_NEXT,
    PARTICLE_SLOTS,
    PARTICLES,
    POPUP_SLOTS,
    POPUPS,
    SHAKE,
    SOUND_EVENTS,
)
from retrospeedlab.games.goose_joust.tuning import (
    ARENA_HEIGHT,
    ARENA_WIDTH,
    BANNER_FRAMES,
    PARTICLE_FRAMES,
    POPUP_FRAMES,
)
from retrospeedlab.games.shared.ram import set_word, word

PARTICLES_END = PARTICLES + PARTICLE_SLOTS * EFFECT_SIZE
POPUPS_END = POPUPS + POPUP_SLOTS * EFFECT_SIZE
POPUP_RISE_EVERY = 2
BYTE = 0xFF
FEATHER_SPREAD = ((-6, -4), (5, -6), (-3, 3), (7, 2), (0, -8))


def signal(ram: bytearray, event: int) -> None:
    if event:
        set_word(ram, SOUND_EVENTS, word(ram, SOUND_EVENTS) | event)


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def banner(ram: bytearray, kind: int, value: int) -> None:
    ram[BANNER], ram[BANNER_KIND], ram[BANNER_VALUE] = BANNER_FRAMES, kind, value & BYTE


def put(ram: bytearray, base: int, x: int, y: int, kind: int, value: int, frames: int) -> None:
    ram[base + EFFECT_TIMER] = frames
    ram[base + EFFECT_X] = x % ARENA_WIDTH
    ram[base + EFFECT_Y] = max(0, min(ARENA_HEIGHT - 1, y))
    ram[base + EFFECT_KIND] = kind
    ram[base + EFFECT_VALUE] = value & BYTE


def particle(ram: bytearray, x: int, y: int, kind: int, value: int) -> None:
    slot = ram[PARTICLE_NEXT] % PARTICLE_SLOTS
    ram[PARTICLE_NEXT] = (slot + 1) % PARTICLE_SLOTS
    put(ram, PARTICLES + slot * EFFECT_SIZE, x, y, kind, value, PARTICLE_FRAMES)


def feathers(ram: bytearray, x: int, y: int, color: int) -> None:
    for index, (dx, dy) in enumerate(FEATHER_SPREAD):
        particle(ram, x + dx, y + dy, FEATHER, color | index << 4)


def popup(ram: bytearray, x: int, y: int, kind: int, value: int) -> None:
    timers = [ram[POPUPS + slot * EFFECT_SIZE + EFFECT_TIMER] for slot in range(POPUP_SLOTS)]
    slot = timers.index(min(timers))
    put(ram, POPUPS + slot * EFFECT_SIZE, x, y, kind, value, POPUP_FRAMES)


def clear_effects(ram: bytearray) -> None:
    ram[PARTICLES:PARTICLES_END] = bytes(PARTICLES_END - PARTICLES)
    ram[POPUPS:POPUPS_END] = bytes(POPUPS_END - POPUPS)
    ram[BANNER] = 0


def tick_effects(ram: bytearray, frame: int) -> None:
    ram[SHAKE] = max(0, ram[SHAKE] - 1)
    ram[BANNER] = max(0, ram[BANNER] - 1)
    for base in range(PARTICLES, PARTICLES_END, EFFECT_SIZE):
        if ram[base]:
            ram[base] -= 1
    rise = frame % POPUP_RISE_EVERY == 0
    for base in range(POPUPS, POPUPS_END, EFFECT_SIZE):
        if ram[base]:
            ram[base] -= 1
            ram[base + EFFECT_Y] = max(0, ram[base + EFFECT_Y] - rise)
