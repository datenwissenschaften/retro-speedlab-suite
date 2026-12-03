from retrospeedlab.games.embercairn.layout import (
    BANNER,
    BANNER_KIND,
    BANNER_VALUE,
    EFFECT_KIND,
    EFFECT_SIZE,
    EFFECT_TIMER,
    EFFECT_VALUE,
    EFFECT_X,
    EFFECT_Y,
    POPUP_SLOTS,
    POPUPS,
    SHAKE,
    SOUND_EVENTS,
    SPARK_NEXT,
    SPARK_SLOTS,
    SPARKS,
)
from retrospeedlab.games.embercairn.tuning import ARENA_HEIGHT, BANNER_FRAMES, POPUP_FRAMES, SPARK_FRAMES
from retrospeedlab.games.shared.ram import set_word, word

POPUP_RISE_EVERY = 2
SPARKS_END = SPARKS + SPARK_SLOTS * EFFECT_SIZE
POPUPS_END = POPUPS + POPUP_SLOTS * EFFECT_SIZE
BYTE = 0xFF
CORNERS = ((-1, -1), (1, -1), (-1, 1), (1, 1))


def signal(ram: bytearray, event: int) -> None:
    if event:
        set_word(ram, SOUND_EVENTS, word(ram, SOUND_EVENTS) | event)


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def banner(ram: bytearray, kind: int, value: int) -> None:
    ram[BANNER], ram[BANNER_KIND], ram[BANNER_VALUE] = BANNER_FRAMES, kind, value & BYTE


def place(ram: bytearray, base: int, x: int, y: int, kind: int, value: int, frames: int) -> None:
    ram[base + EFFECT_TIMER] = frames
    ram[base + EFFECT_X] = max(0, min(BYTE, x))
    ram[base + EFFECT_Y] = max(0, min(ARENA_HEIGHT - 1, y))
    ram[base + EFFECT_KIND] = kind
    ram[base + EFFECT_VALUE] = value & BYTE


def spark(ram: bytearray, x: int, y: int, kind: int, value: int) -> None:
    slot = ram[SPARK_NEXT] % SPARK_SLOTS
    ram[SPARK_NEXT] = (slot + 1) % SPARK_SLOTS
    place(ram, SPARKS + slot * EFFECT_SIZE, x, y, kind, value, SPARK_FRAMES)


def burst(ram: bytearray, x: int, y: int, kind: int, spread: int) -> None:
    for index, (dx, dy) in enumerate(CORNERS):
        spark(ram, x + dx * spread, y + dy * spread, kind, index)


def popup(ram: bytearray, x: int, y: int, kind: int, value: int) -> None:
    timers = [ram[POPUPS + slot * EFFECT_SIZE + EFFECT_TIMER] for slot in range(POPUP_SLOTS)]
    slot = timers.index(min(timers))
    place(ram, POPUPS + slot * EFFECT_SIZE, x, y, kind, value, POPUP_FRAMES)


def clear_effects(ram: bytearray) -> None:
    ram[SPARKS:SPARKS_END] = bytes(SPARKS_END - SPARKS)
    ram[POPUPS:POPUPS_END] = bytes(POPUPS_END - POPUPS)
    ram[BANNER] = 0


def tick_effects(ram: bytearray, frame: int) -> None:
    ram[SHAKE] = max(0, ram[SHAKE] - 1)
    ram[BANNER] = max(0, ram[BANNER] - 1)
    for base in range(SPARKS, SPARKS_END, EFFECT_SIZE):
        if ram[base]:
            ram[base] -= 1
    rise = frame % POPUP_RISE_EVERY == 0
    for base in range(POPUPS, POPUPS_END, EFFECT_SIZE):
        if ram[base]:
            ram[base] -= 1
            ram[base + EFFECT_Y] = max(0, ram[base + EFFECT_Y] - rise)
