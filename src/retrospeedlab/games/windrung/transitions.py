from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word
from retrospeedlab.games.windrung.balloon import balloon_point, place_balloon
from retrospeedlab.games.windrung.codes import (
    CLEAR,
    CONFETTI,
    DELIVER,
    FANFARE,
    FINALE,
    INTRO,
    LIFE_BANNER,
    LIFE_UP,
    MUSIC,
    PAPER,
)
from retrospeedlab.games.windrung.effects import banner, burst, shake, signal
from retrospeedlab.games.windrung.field import start_point
from retrospeedlab.games.windrung.gusts import calm_gusts
from retrospeedlab.games.windrung.layout import (
    BANNER_TIMER,
    CLEARED,
    COURSE_CLOCK,
    DELIVERY,
    IN_JET,
    LIVES,
    MODE,
    MODE_TIMER,
    SKY,
    SKY_SPLITS,
    SPLIT_SIZE,
    SPLIT_START,
    TIMER,
)
from retrospeedlab.games.windrung.stage import at_storm_eye, current_course, in_endless, last_delivery, sky_index
from retrospeedlab.games.windrung.tuning import CLEAR_FRAMES, COUNT_LIMIT, FINALE_FRAMES, INTRO_FRAMES, MOST_LIVES

FINALE_SHAKE = 24


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames


def cue(ram: bytearray, mode: int, frames: int) -> None:
    switch(ram, mode, frames)
    signal(ram, MUSIC)


def begin_course(ram: bytearray) -> None:
    place_balloon(ram, start_point(current_course(ram)))
    calm_gusts(ram)
    set_word(ram, COURSE_CLOCK, 0)
    ram[BANNER_TIMER], ram[IN_JET] = 0, 0
    cue(ram, INTRO, INTRO_FRAMES)


def begin_sky(ram: bytearray) -> None:
    set_triple(ram, SPLIT_START, triple(ram, TIMER))
    begin_course(ram)


def record_split(ram: bytearray) -> None:
    if in_endless(ram):
        return
    split = triple(ram, TIMER) - triple(ram, SPLIT_START)
    set_triple(ram, SKY_SPLITS + sky_index(ram) * SPLIT_SIZE, split)


def mail_delivered(ram: bytearray) -> None:
    x, y = balloon_point(ram)
    burst(ram, (x, y), PAPER, 14, 2)
    if at_storm_eye(ram):
        record_split(ram)
        burst(ram, (x, y), CONFETTI, 16, 3)
        shake(ram, FINALE_SHAKE)
        signal(ram, FANFARE)
        switch(ram, FINALE, FINALE_FRAMES)
        return
    if last_delivery(ram):
        record_split(ram)
        ram[LIVES] = min(MOST_LIVES, ram[LIVES] + 1)
        banner(ram, LIFE_BANNER, ram[LIVES])
        signal(ram, LIFE_UP)
    signal(ram, DELIVER)
    switch(ram, CLEAR, CLEAR_FRAMES)


def next_course(ram: bytearray) -> None:
    fresh = last_delivery(ram)
    if in_endless(ram):
        set_word(ram, CLEARED, min(COUNT_LIMIT, word(ram, CLEARED) + 1))
    elif fresh:
        ram[SKY], ram[DELIVERY] = ram[SKY] + 1, 0
    else:
        ram[DELIVERY] += 1
    if fresh:
        begin_sky(ram)
    else:
        begin_course(ram)
