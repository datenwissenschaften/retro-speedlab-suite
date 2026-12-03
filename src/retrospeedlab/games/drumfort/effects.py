from retrospeedlab.games.drumfort.layout import (
    BANNER,
    BANNER_KIND,
    BANNER_VALUE,
    COGS,
    EFFECT_SIZE,
    EFFECT_STYLE,
    EFFECT_TIMER,
    EFFECT_VALUE,
    EFFECT_X,
    EFFECT_Y,
    FLASH,
    FLYER_SLOTS,
    FLYERS,
    POPUP_SLOTS,
    POPUPS,
    SCORE,
    SHAKE,
    SOUND_EVENTS,
    SPARK_NEXT,
    SPARK_SLOTS,
    SPARKS,
    ZAP_FROM,
    ZAP_LANE,
    ZAP_SIZE,
    ZAP_SLOTS,
    ZAP_TIMER,
    ZAP_TO,
    ZAPS,
)
from retrospeedlab.games.drumfort.tuning import (
    BANNER_FRAMES,
    COG_LIMIT,
    FLYER_FRAMES,
    POPUP_FRAMES,
    SCORE_LIMIT,
    SPARK_FRAMES,
    ZAP_FRAMES,
)
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

BYTE_TOP = 255
POPUP_RISE_EVERY = 2


def clamp_byte(value: int) -> int:
    return max(0, min(BYTE_TOP, value))


def signal(ram: bytearray, event: int) -> None:
    set_triple(ram, SOUND_EVENTS, triple(ram, SOUND_EVENTS) | event)


def add_score(ram: bytearray, points: int) -> None:
    set_triple(ram, SCORE, min(SCORE_LIMIT, triple(ram, SCORE) + points))


def add_cogs(ram: bytearray, cogs: int) -> None:
    set_word(ram, COGS, max(0, min(COG_LIMIT, word(ram, COGS) + cogs)))


def shake(ram: bytearray, frames: int) -> None:
    ram[SHAKE] = max(ram[SHAKE], frames)


def flash(ram: bytearray, frames: int) -> None:
    ram[FLASH] = max(ram[FLASH], frames)


def banner(ram: bytearray, kind: int, value: int) -> None:
    ram[BANNER], ram[BANNER_KIND], ram[BANNER_VALUE] = BANNER_FRAMES, kind, value


def place(ram: bytearray, base: int, x: int, y: int, value: int, style: int, frames: int) -> None:
    ram[base + EFFECT_TIMER] = frames
    ram[base + EFFECT_X], ram[base + EFFECT_Y] = clamp_byte(x), clamp_byte(y)
    ram[base + EFFECT_VALUE], ram[base + EFFECT_STYLE] = clamp_byte(value), style


def oldest(ram: bytearray, table: int, slots: int) -> int:
    timers = [ram[table + slot * EFFECT_SIZE + EFFECT_TIMER] for slot in range(slots)]
    return table + timers.index(min(timers)) * EFFECT_SIZE


def spark(ram: bytearray, x: int, y: int, kind: int) -> None:
    slot = ram[SPARK_NEXT]
    ram[SPARK_NEXT] = (slot + 1) % SPARK_SLOTS
    place(ram, SPARKS + slot * EFFECT_SIZE, x, y, 0, kind, SPARK_FRAMES)


def popup(ram: bytearray, x: int, y: int, value: int, style: int) -> None:
    place(ram, oldest(ram, POPUPS, POPUP_SLOTS), x, y, value, style, POPUP_FRAMES)


def flyer(ram: bytearray, x: int, y: int) -> None:
    place(ram, oldest(ram, FLYERS, FLYER_SLOTS), x, y, 0, 0, FLYER_FRAMES)


def zap(ram: bytearray, lane: int, start: int, end: int) -> None:
    timers = [ram[ZAPS + slot * ZAP_SIZE + ZAP_TIMER] for slot in range(ZAP_SLOTS)]
    base = ZAPS + timers.index(min(timers)) * ZAP_SIZE
    ram[base + ZAP_TIMER], ram[base + ZAP_LANE] = ZAP_FRAMES, lane
    ram[base + ZAP_FROM], ram[base + ZAP_TO] = clamp_byte(start), clamp_byte(end)


def tick_table(ram: bytearray, table: int, slots: int, size: int) -> None:
    for base in range(table, table + slots * size, size):
        ram[base] = max(0, ram[base] - 1)


def tick_effects(ram: bytearray, frame: int) -> None:
    ram[SHAKE] = max(0, ram[SHAKE] - 1)
    ram[FLASH] = max(0, ram[FLASH] - 1)
    ram[BANNER] = max(0, ram[BANNER] - 1)
    tick_table(ram, SPARKS, SPARK_SLOTS, EFFECT_SIZE)
    tick_table(ram, FLYERS, FLYER_SLOTS, EFFECT_SIZE)
    tick_table(ram, ZAPS, ZAP_SLOTS, ZAP_SIZE)
    for base in range(POPUPS, POPUPS + POPUP_SLOTS * EFFECT_SIZE, EFFECT_SIZE):
        if ram[base + EFFECT_TIMER]:
            ram[base + EFFECT_TIMER] -= 1
            ram[base + EFFECT_Y] = max(0, ram[base + EFFECT_Y] - (frame % POPUP_RISE_EVERY == 0))
