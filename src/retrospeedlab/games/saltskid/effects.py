from retrospeedlab.games.saltskid.layout import (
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
    POPUP_VALUE,
    SHAKE,
    SOUND_EVENTS,
    TRAIL,
    TRAIL_KIND,
    TRAIL_NEXT,
    TRAIL_SIZE,
    TRAIL_SLOTS,
    TRAIL_X,
    TRAIL_Y,
)
from retrospeedlab.games.saltskid.tuning import BANNER_FRAMES, FLASH_FRAMES, PARTICLE_FRAMES, POPUP_FRAMES
from retrospeedlab.games.shared.ram import set_word, word


def signal(ram: bytearray, event: int) -> None:
    set_word(ram, SOUND_EVENTS, word(ram, SOUND_EVENTS) | event)


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def flash(ram: bytearray) -> None:
    ram[FLASH] = FLASH_FRAMES


def banner(ram: bytearray, kind: int) -> None:
    ram[BANNER], ram[BANNER_TIMER] = kind, BANNER_FRAMES


def popup(ram: bytearray, kind: int, value: int) -> None:
    ram[POPUP], ram[POPUP_TIMER], ram[POPUP_VALUE] = kind, POPUP_FRAMES, value


def particle(ram: bytearray, x: int, y: int, kind: int) -> None:
    slot = ram[PARTICLE_NEXT]
    ram[PARTICLE_NEXT] = (slot + 1) % PARTICLE_SLOTS
    base = PARTICLES + slot * PARTICLE_SIZE
    ram[base + PARTICLE_TIMER], ram[base + PARTICLE_KIND] = PARTICLE_FRAMES, kind
    set_word(ram, base + PARTICLE_X, max(0, x))
    set_word(ram, base + PARTICLE_Y, max(0, y))


def mark(ram: bytearray, x: int, y: int, kind: int) -> None:
    slot = ram[TRAIL_NEXT]
    ram[TRAIL_NEXT] = (slot + 1) % TRAIL_SLOTS
    base = TRAIL + slot * TRAIL_SIZE
    set_word(ram, base + TRAIL_X, max(0, x))
    set_word(ram, base + TRAIL_Y, max(0, y))
    ram[base + TRAIL_KIND] = kind


def tick_effects(ram: bytearray) -> None:
    for address in (SHAKE, FLASH, BANNER_TIMER, POPUP_TIMER):
        ram[address] = max(0, ram[address] - 1)
    for slot in range(PARTICLE_SLOTS):
        base = PARTICLES + slot * PARTICLE_SIZE
        ram[base + PARTICLE_TIMER] = max(0, ram[base + PARTICLE_TIMER] - 1)
