from retrospeedlab.games.shared.ram import set_triple, set_word, word
from retrospeedlab.games.sumspire.layout import (
    BANNER,
    BANNER_TIMER,
    CHAIN_TIMER,
    FLASH,
    POPUP_SIZE,
    POPUP_SLOTS,
    POPUP_STYLE,
    POPUP_TIMER,
    POPUP_VALUE,
    POPUP_X,
    POPUP_Y,
    POPUPS,
    SHAKE,
    SOUND_EVENTS,
    SPARK_KIND,
    SPARK_NEXT,
    SPARK_SIZE,
    SPARK_SLOTS,
    SPARK_TIMER,
    SPARK_X,
    SPARK_Y,
    SPARKS,
    SWALLOW_KIND,
    SWALLOW_SIZE,
    SWALLOW_SLOTS,
    SWALLOW_TIMER,
    SWALLOW_X,
    SWALLOW_Y,
    SWALLOWS,
)
from retrospeedlab.games.sumspire.tuning import BANNER_FRAMES, FLASH_FRAMES, POPUP_FRAMES, SPARK_FRAMES, SWALLOW_FRAMES

POPUP_RISE_EVERY = 2
POPUP_TOP = 4


def signal(ram: bytearray, event: int) -> None:
    set_word(ram, SOUND_EVENTS, word(ram, SOUND_EVENTS) | event)


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def flash(ram: bytearray) -> None:
    ram[FLASH] = FLASH_FRAMES


def banner(ram: bytearray, kind: int) -> None:
    ram[BANNER], ram[BANNER_TIMER] = kind, BANNER_FRAMES


def spark(ram: bytearray, x: int, y: int, kind: int) -> None:
    slot = ram[SPARK_NEXT]
    ram[SPARK_NEXT] = (slot + 1) % SPARK_SLOTS
    base = SPARKS + slot * SPARK_SIZE
    ram[base + SPARK_TIMER] = SPARK_FRAMES
    set_word(ram, base + SPARK_X, max(0, x))
    ram[base + SPARK_Y] = max(0, min(255, y))
    ram[base + SPARK_KIND] = kind


def oldest(ram: bytearray, base: int, slots: int, size: int, timer: int) -> int:
    timers = [ram[base + slot * size + timer] for slot in range(slots)]
    return base + timers.index(min(timers)) * size


def popup(ram: bytearray, x: int, y: int, value: int, style: int) -> None:
    base = oldest(ram, POPUPS, POPUP_SLOTS, POPUP_SIZE, POPUP_TIMER)
    ram[base + POPUP_TIMER] = POPUP_FRAMES
    set_word(ram, base + POPUP_X, max(0, x))
    ram[base + POPUP_Y] = max(POPUP_TOP, min(255, y))
    set_triple(ram, base + POPUP_VALUE, value)
    ram[base + POPUP_STYLE] = style


def swallow(ram: bytearray, x: int, y: int, kind: int) -> None:
    base = oldest(ram, SWALLOWS, SWALLOW_SLOTS, SWALLOW_SIZE, SWALLOW_TIMER)
    ram[base + SWALLOW_TIMER] = SWALLOW_FRAMES
    set_word(ram, base + SWALLOW_X, max(0, x))
    ram[base + SWALLOW_Y] = max(0, min(255, y))
    ram[base + SWALLOW_KIND] = kind


def countdown(ram: bytearray, base: int, slots: int, size: int) -> None:
    for address in range(base, base + slots * size, size):
        ram[address] = max(0, ram[address] - 1)


def tick_effects(ram: bytearray, frame: int) -> None:
    for address in (SHAKE, FLASH, BANNER_TIMER, CHAIN_TIMER):
        ram[address] = max(0, ram[address] - 1)
    countdown(ram, SPARKS + SPARK_TIMER, SPARK_SLOTS, SPARK_SIZE)
    countdown(ram, SWALLOWS + SWALLOW_TIMER, SWALLOW_SLOTS, SWALLOW_SIZE)
    for base in range(POPUPS, POPUPS + POPUP_SLOTS * POPUP_SIZE, POPUP_SIZE):
        if ram[base + POPUP_TIMER]:
            ram[base + POPUP_TIMER] -= 1
            rise = frame % POPUP_RISE_EVERY == 0
            ram[base + POPUP_Y] = max(POPUP_TOP, ram[base + POPUP_Y] - rise)
