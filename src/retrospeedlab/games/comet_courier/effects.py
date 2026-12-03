from retrospeedlab.games.comet_courier.layout import (
    BEST_COMBO,
    COMBO,
    COMBO_TIMER,
    EFFECT_SIZE,
    EFFECT_TIMER,
    EFFECT_VALUE,
    EFFECT_X,
    EFFECT_Y,
    POPUP_SLOTS,
    POPUPS,
    SCORE,
    SHAKE,
    SOUND_EVENTS,
    SPARK_NEXT,
    SPARK_SLOTS,
    SPARKS,
)
from retrospeedlab.games.comet_courier.tuning import COMBO_FRAMES, FOE_SCORE, POPUP_FRAMES, SPARK_FRAMES
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

SCORE_LIMIT = 9_999_999
COMBO_LIMIT = 99
POPUP_RISE_EVERY = 2


def add_score(ram: bytearray, points: int) -> None:
    set_triple(ram, SCORE, min(SCORE_LIMIT, triple(ram, SCORE) + points))


def signal(ram: bytearray, event: int) -> None:
    set_word(ram, SOUND_EVENTS, word(ram, SOUND_EVENTS) | event)


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def place(ram: bytearray, base: int, x: int, y: int, value: int, frames: int) -> None:
    ram[base + EFFECT_TIMER] = frames
    set_word(ram, base + EFFECT_X, x)
    ram[base + EFFECT_Y] = max(0, min(255, y))
    ram[base + EFFECT_VALUE] = value


def spark(ram: bytearray, x: int, y: int, kind: int) -> None:
    slot = ram[SPARK_NEXT]
    ram[SPARK_NEXT] = (slot + 1) % SPARK_SLOTS
    place(ram, SPARKS + slot * EFFECT_SIZE, x, y, kind, SPARK_FRAMES)


def popup(ram: bytearray, x: int, y: int, value: int) -> None:
    timers = [ram[POPUPS + slot * EFFECT_SIZE + EFFECT_TIMER] for slot in range(POPUP_SLOTS)]
    slot = timers.index(min(timers))
    place(ram, POPUPS + slot * EFFECT_SIZE, x, y, value, POPUP_FRAMES)


def chain(ram: bytearray, x: int, y: int) -> None:
    ram[COMBO] = min(COMBO_LIMIT, ram[COMBO] + 1)
    ram[COMBO_TIMER] = COMBO_FRAMES
    ram[BEST_COMBO] = max(ram[BEST_COMBO], ram[COMBO])
    add_score(ram, FOE_SCORE * ram[COMBO])
    popup(ram, x, y, ram[COMBO])


def tick_effects(ram: bytearray, frame: int) -> None:
    ram[SHAKE] = max(0, ram[SHAKE] - 1)
    if ram[COMBO_TIMER]:
        ram[COMBO_TIMER] -= 1
        ram[COMBO] = ram[COMBO] if ram[COMBO_TIMER] else 0
    for base in range(SPARKS, SPARKS + SPARK_SLOTS * EFFECT_SIZE, EFFECT_SIZE):
        ram[base + EFFECT_TIMER] = max(0, ram[base + EFFECT_TIMER] - 1)
    for base in range(POPUPS, POPUPS + POPUP_SLOTS * EFFECT_SIZE, EFFECT_SIZE):
        if ram[base + EFFECT_TIMER]:
            ram[base + EFFECT_TIMER] -= 1
            ram[base + EFFECT_Y] = max(0, ram[base + EFFECT_Y] - (frame % POPUP_RISE_EVERY == 0))
