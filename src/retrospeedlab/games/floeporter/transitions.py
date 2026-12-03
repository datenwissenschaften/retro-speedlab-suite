from retrospeedlab.games.floeporter.codes import (
    CLEAR,
    CONFETTI,
    FANFARE,
    FINALE,
    FLOE_DONE,
    INTRO,
    MUSIC,
    NO_MOVE,
    PAR_BANNER,
    ROOM_DONE,
    SPARKLE,
    UNDER_BANNER,
)
from retrospeedlab.games.floeporter.effects import banner, burst_at, signal
from retrospeedlab.games.floeporter.history import rewind
from retrospeedlab.games.floeporter.layout import (
    BUFFER,
    CLEARED,
    FLOE,
    FLOE_SPLITS,
    MODE,
    MODE_TIMER,
    MOVES,
    PAR,
    PARS_MET,
    PORTER,
    RESTART_HOLD,
    ROOM,
    SPLIT_SIZE,
    SPLIT_START,
    THAW,
    THAW_FULL,
    TIMER,
)
from retrospeedlab.games.floeporter.stage import at_finale, current_room, first_room, floe_index, in_endless, last_room
from retrospeedlab.games.floeporter.tuning import (
    BYTE_LIMIT,
    CLEAR_FRAMES,
    COUNT_LIMIT,
    FINALE_FRAMES,
    FLOE_CLEAR_FRAMES,
    FLOE_INTRO_FRAMES,
    INTRO_FRAMES,
    THAW_BASE,
    THAW_CAP,
    THAW_PER_MOVE,
)
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames


def cue(ram: bytearray, mode: int, frames: int) -> None:
    switch(ram, mode, frames)
    signal(ram, MUSIC)


def thaw_frames(par: int) -> int:
    return min(THAW_CAP, THAW_BASE + THAW_PER_MOVE * par)


def begin_room(ram: bytearray) -> None:
    rewind(ram, 0)
    ram[PAR], ram[BUFFER], ram[RESTART_HOLD] = min(BYTE_LIMIT, current_room(ram).par), NO_MOVE, 0
    if in_endless(ram):
        set_word(ram, THAW, thaw_frames(ram[PAR]))
        set_word(ram, THAW_FULL, thaw_frames(ram[PAR]))
    if first_room(ram):
        cue(ram, INTRO, FLOE_INTRO_FRAMES)
    else:
        switch(ram, INTRO, INTRO_FRAMES)


def begin_floe(ram: bytearray) -> None:
    set_triple(ram, SPLIT_START, triple(ram, TIMER))
    begin_room(ram)


def record_split(ram: bytearray) -> None:
    if in_endless(ram):
        return
    split = triple(ram, TIMER) - triple(ram, SPLIT_START)
    set_triple(ram, FLOE_SPLITS + floe_index(ram) * SPLIT_SIZE, split)


def judge(ram: bytearray) -> None:
    if ram[MOVES] > ram[PAR]:
        return
    ram[PARS_MET] = min(BYTE_LIMIT, ram[PARS_MET] + 1)
    banner(ram, UNDER_BANNER if ram[MOVES] < ram[PAR] else PAR_BANNER)


def room_cleared(ram: bytearray) -> None:
    judge(ram)
    burst_at(ram, ram[PORTER], SPARKLE, 10)
    if at_finale(ram) and last_room(ram):
        record_split(ram)
        burst_at(ram, ram[PORTER], CONFETTI, 16)
        signal(ram, FANFARE)
        switch(ram, FINALE, FINALE_FRAMES)
    elif last_room(ram):
        record_split(ram)
        signal(ram, FLOE_DONE)
        switch(ram, CLEAR, FLOE_CLEAR_FRAMES)
    else:
        signal(ram, ROOM_DONE)
        switch(ram, CLEAR, CLEAR_FRAMES)


def next_room(ram: bytearray) -> None:
    fresh_floe = last_room(ram)
    if in_endless(ram):
        set_word(ram, CLEARED, min(COUNT_LIMIT, word(ram, CLEARED) + 1))
    elif fresh_floe:
        ram[FLOE], ram[ROOM] = ram[FLOE] + 1, 0
    else:
        ram[ROOM] += 1
    if fresh_floe:
        begin_floe(ram)
    else:
        begin_room(ram)
