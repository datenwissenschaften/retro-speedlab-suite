from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word
from retrospeedlab.games.zenith_rush.layout import (
    BEST_CHAIN,
    CHAIN,
    CHAIN_TIMER,
    EFFECT_SIZE,
    EFFECT_TIMER,
    EFFECT_VALUE,
    EFFECT_X,
    EFFECT_Y,
    FLASH,
    POPUP_SLOTS,
    POPUPS,
    SCORE,
    SHAKE,
    SOUND_EVENTS,
    SPARK_NEXT,
    SPARK_SLOTS,
    SPARKS,
)
from retrospeedlab.games.zenith_rush.tuning import CHAIN_FRAMES, CHAIN_LIMIT, POPUP_FRAMES, SCORE_LIMIT, SPARK_FRAMES

POPUP_RISE_EVERY = 2
PARRY_POPUP = 0
SCREEN_BOTTOM = 255


def add_score(ram: bytearray, points: int) -> None:
    set_triple(ram, SCORE, min(SCORE_LIMIT, triple(ram, SCORE) + points))


def signal(ram: bytearray, event: int) -> None:
    set_word(ram, SOUND_EVENTS, word(ram, SOUND_EVENTS) | event)


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def flash(ram: bytearray, frames: int) -> None:
    ram[FLASH] = max(ram[FLASH], frames)


def place(ram: bytearray, base: int, x: int, y: int, value: int, frames: int) -> None:
    ram[base + EFFECT_TIMER] = frames
    set_word(ram, base + EFFECT_X, x & 0xFFFF)
    ram[base + EFFECT_Y] = max(0, min(SCREEN_BOTTOM, y))
    ram[base + EFFECT_VALUE] = value


def spark(ram: bytearray, x: int, y: int, kind: int) -> None:
    slot = ram[SPARK_NEXT]
    ram[SPARK_NEXT] = (slot + 1) % SPARK_SLOTS
    place(ram, SPARKS + slot * EFFECT_SIZE, x, y, kind, SPARK_FRAMES)


def popup(ram: bytearray, x: int, y: int, value: int) -> None:
    timers = [ram[POPUPS + slot * EFFECT_SIZE + EFFECT_TIMER] for slot in range(POPUP_SLOTS)]
    slot = timers.index(min(timers))
    place(ram, POPUPS + slot * EFFECT_SIZE, x, y, value, POPUP_FRAMES)


def chain(ram: bytearray, x: int, y: int, points: int, links: int) -> None:
    ram[CHAIN] = min(CHAIN_LIMIT, ram[CHAIN] + links)
    ram[CHAIN_TIMER] = CHAIN_FRAMES
    ram[BEST_CHAIN] = max(ram[BEST_CHAIN], ram[CHAIN])
    add_score(ram, points * ram[CHAIN])


def break_chain(ram: bytearray) -> None:
    ram[CHAIN], ram[CHAIN_TIMER] = 0, 0


def tick_effects(ram: bytearray, frame: int) -> None:
    ram[SHAKE] = max(0, ram[SHAKE] - 1)
    ram[FLASH] = max(0, ram[FLASH] - 1)
    if ram[CHAIN_TIMER]:
        ram[CHAIN_TIMER] -= 1
        ram[CHAIN] = ram[CHAIN] if ram[CHAIN_TIMER] else 0
    for base in range(SPARKS, SPARKS + SPARK_SLOTS * EFFECT_SIZE, EFFECT_SIZE):
        ram[base + EFFECT_TIMER] = max(0, ram[base + EFFECT_TIMER] - 1)
    for base in range(POPUPS, POPUPS + POPUP_SLOTS * EFFECT_SIZE, EFFECT_SIZE):
        if ram[base + EFFECT_TIMER]:
            ram[base + EFFECT_TIMER] -= 1
            ram[base + EFFECT_Y] = max(0, ram[base + EFFECT_Y] - (frame % POPUP_RISE_EVERY == 0))
