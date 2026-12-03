from retrospeedlab.games.scarabogey.layout import (
    BANNER,
    BANNER_TIMER,
    FLASH,
    PARTICLE_KIND,
    PARTICLE_NEXT,
    PARTICLE_SIZE,
    PARTICLE_SLOTS,
    PARTICLE_TIMER,
    PARTICLE_X,
    PARTICLE_Y,
    PARTICLES,
    POPUP,
    POPUP_TIMER,
    POPUP_X,
    POPUP_Y,
    SHAKE,
    SOUND_EVENTS,
    TRAIL,
    TRAIL_AIR,
    TRAIL_COUNT,
    TRAIL_NEXT,
    TRAIL_SIZE,
    TRAIL_SLOTS,
    TRAIL_X,
    TRAIL_Y,
)
from retrospeedlab.games.scarabogey.tuning import BANNER_FRAMES, FLASH_FRAMES, PARTICLE_FRAMES, POPUP_FRAMES
from retrospeedlab.games.shared.ram import set_word, word


def signal(ram: bytearray, event: int) -> None:
    set_word(ram, SOUND_EVENTS, word(ram, SOUND_EVENTS) | event)


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def flash(ram: bytearray) -> None:
    ram[FLASH] = FLASH_FRAMES


def banner(ram: bytearray, kind: int) -> None:
    ram[BANNER], ram[BANNER_TIMER] = kind, BANNER_FRAMES


def popup(ram: bytearray, kind: int, x: int, y: int) -> None:
    ram[POPUP], ram[POPUP_TIMER] = kind, POPUP_FRAMES
    set_word(ram, POPUP_X, max(0, x))
    set_word(ram, POPUP_Y, max(0, y))


def particle(ram: bytearray, x: int, y: int, kind: int) -> None:
    slot = ram[PARTICLE_NEXT] % PARTICLE_SLOTS
    ram[PARTICLE_NEXT] = (slot + 1) % PARTICLE_SLOTS
    base = PARTICLES + slot * PARTICLE_SIZE
    ram[base + PARTICLE_TIMER], ram[base + PARTICLE_KIND] = PARTICLE_FRAMES, kind
    set_word(ram, base + PARTICLE_X, max(0, x))
    set_word(ram, base + PARTICLE_Y, max(0, y))


def burst(ram: bytearray, x: int, y: int, kind: int, count: int) -> None:
    for _ in range(count):
        particle(ram, x, y, kind)


def clear_trail(ram: bytearray) -> None:
    ram[TRAIL : TRAIL + TRAIL_SLOTS * TRAIL_SIZE] = bytes(TRAIL_SLOTS * TRAIL_SIZE)
    ram[TRAIL_COUNT], ram[TRAIL_NEXT] = 0, 0


def mark(ram: bytearray, x: int, y: int, air: int) -> None:
    slot = ram[TRAIL_NEXT] % TRAIL_SLOTS
    ram[TRAIL_NEXT] = (slot + 1) % TRAIL_SLOTS
    ram[TRAIL_COUNT] = min(TRAIL_SLOTS, ram[TRAIL_COUNT] + 1)
    base = TRAIL + slot * TRAIL_SIZE
    set_word(ram, base + TRAIL_X, max(0, x))
    set_word(ram, base + TRAIL_Y, max(0, y))
    ram[base + TRAIL_AIR] = min(0xFF, air)


def tick_effects(ram: bytearray) -> None:
    for address in (SHAKE, FLASH, BANNER_TIMER, POPUP_TIMER):
        ram[address] = max(0, ram[address] - 1)
    for slot in range(PARTICLE_SLOTS):
        base = PARTICLES + slot * PARTICLE_SIZE
        ram[base + PARTICLE_TIMER] = max(0, ram[base + PARTICLE_TIMER] - 1)
