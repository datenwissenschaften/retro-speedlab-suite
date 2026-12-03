from retrospeedlab.games.hushbeat.codes import HUSH, OVER
from retrospeedlab.games.hushbeat.effects import signal
from retrospeedlab.games.hushbeat.layout import (
    CLEARED,
    ENDLESS,
    ENDLESS_SEED,
    FRAME,
    HEIST_BUSTS,
    HEIST_LOOT,
    MODE,
    MODE_TIMER,
    ROOM,
    SONG_BAR,
    STRIKES,
)
from retrospeedlab.games.hushbeat.tuning import COUNT_LIMIT
from retrospeedlab.games.shared.ram import set_word, word

STRIKE_LIMIT = 3
OVER_HOLD_FRAMES = 120
BYTE_SHIFT = 8


def open_endless(ram: bytearray) -> None:
    ram[ENDLESS] = 1
    set_word(ram, ENDLESS_SEED, ram[FRAME] | ram[SONG_BAR] << BYTE_SHIFT)
    set_word(ram, CLEARED, 0)
    ram[STRIKES] = 0


def struck_out(ram: bytearray) -> bool:
    return bool(ram[ENDLESS]) and ram[STRIKES] >= STRIKE_LIMIT


def end_endless(ram: bytearray) -> None:
    ram[MODE], ram[MODE_TIMER] = OVER, OVER_HOLD_FRAMES
    signal(ram, HUSH)


def next_endless_level(ram: bytearray) -> None:
    set_word(ram, CLEARED, min(COUNT_LIMIT, word(ram, CLEARED) + 1))
    ram[STRIKES] = max(0, ram[STRIKES] - 1)
    ram[HEIST_LOOT], ram[HEIST_BUSTS], ram[ROOM] = 0, 0, 0


def close_endless(ram: bytearray) -> None:
    ram[ENDLESS], ram[ROOM] = 0, 0
