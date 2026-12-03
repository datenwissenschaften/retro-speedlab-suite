from retrospeedlab.games.milkhop.codes import (
    CLEAR,
    CONFETTI,
    DELIVERED,
    DELIVERY_BANNER,
    DISTRICT_DONE,
    FANFARE,
    FINALE,
    INTRO,
    MILK,
    MUSIC,
    PLAY,
    REVERSE_BANNER,
    SPARKLE,
)
from retrospeedlab.games.milkhop.effects import banner, burst_at, signal
from retrospeedlab.games.milkhop.girl import girl_px, girl_x, place_girl
from retrospeedlab.games.milkhop.layout import (
    CLEARED,
    CLOCK,
    DELIVERED_COUNT,
    DISTRICT,
    DISTRICT_SPLITS,
    GIRL_ROW,
    LIVES,
    MODE,
    MODE_TIMER,
    REVERSED,
    SPAWN_ROW,
    SPAWN_X,
    SPLIT_SIZE,
    SPLIT_START,
    TIMER,
)
from retrospeedlab.games.milkhop.stage import at_finale, current_district, district_index, in_endless, quota
from retrospeedlab.games.milkhop.traffic import reset_traffic
from retrospeedlab.games.milkhop.tuning import (
    CLEAR_FRAMES,
    COUNT_LIMIT,
    ENDLESS_CLEAR_FRAMES,
    FINALE_FRAMES,
    INTRO_FRAMES,
    MOST_LIVES,
    SOUTH_QUAY,
    START_COLUMN,
    SUBPIXELS,
    TILE,
)
from retrospeedlab.games.shared.ram import set_triple, set_word, signed_word, triple, word

START_X = START_COLUMN * TILE * SUBPIXELS


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames


def cue(ram: bytearray, mode: int, frames: int) -> None:
    switch(ram, mode, frames)
    signal(ram, MUSIC)


def start_street(ram: bytearray, spawn_x: int) -> None:
    reset_traffic(ram, current_district(ram))
    ram[REVERSED], ram[DELIVERED_COUNT], ram[SPAWN_ROW] = 0, 0, SOUTH_QUAY
    set_word(ram, CLOCK, 0)
    set_word(ram, SPAWN_X, spawn_x)
    place_girl(ram, spawn_x, SOUTH_QUAY)


def restart_district(ram: bytearray) -> None:
    start_street(ram, START_X)
    cue(ram, INTRO, INTRO_FRAMES)


def begin_district(ram: bytearray) -> None:
    set_triple(ram, SPLIT_START, triple(ram, TIMER))
    restart_district(ram)


def respawn(ram: bytearray) -> None:
    place_girl(ram, signed_word(ram, SPAWN_X), ram[SPAWN_ROW])
    switch(ram, PLAY, 0)


def record_split(ram: bytearray) -> None:
    split = triple(ram, TIMER) - triple(ram, SPLIT_START)
    set_triple(ram, DISTRICT_SPLITS + district_index(ram) * SPLIT_SIZE, split)


def finish_street(ram: bytearray) -> None:
    if in_endless(ram):
        switch(ram, CLEAR, ENDLESS_CLEAR_FRAMES)
        return
    record_split(ram)
    if at_finale(ram):
        burst_at(ram, girl_px(ram), ram[GIRL_ROW], CONFETTI, 20)
        signal(ram, FANFARE)
        switch(ram, FINALE, FINALE_FRAMES)
        return
    signal(ram, DISTRICT_DONE)
    switch(ram, CLEAR, CLEAR_FRAMES)


def deliver(ram: bytearray) -> None:
    ram[DELIVERED_COUNT] += 1
    set_word(ram, SPAWN_X, girl_x(ram))
    ram[SPAWN_ROW] = ram[GIRL_ROW]
    burst_at(ram, girl_px(ram), ram[GIRL_ROW], MILK, 12)
    burst_at(ram, girl_px(ram), ram[GIRL_ROW], SPARKLE, 6)
    signal(ram, DELIVERED)
    if ram[DELIVERED_COUNT] >= quota(ram):
        banner(ram, DELIVERY_BANNER)
        finish_street(ram)
        return
    ram[REVERSED] ^= 1
    banner(ram, REVERSE_BANNER)


def next_street(ram: bytearray) -> None:
    if in_endless(ram):
        spawn_x = girl_x(ram)
        set_word(ram, CLEARED, min(COUNT_LIMIT, word(ram, CLEARED) + 1))
        start_street(ram, spawn_x)
        switch(ram, PLAY, 0)
        return
    ram[DISTRICT] += 1
    ram[LIVES] = min(MOST_LIVES, ram[LIVES] + 1)
    begin_district(ram)
