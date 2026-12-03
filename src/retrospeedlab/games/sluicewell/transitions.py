from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word
from retrospeedlab.games.sluicewell.codes import CLEAR, FANFARE, FINALE, JAM, JAMMED, MUSIC, QUOTA
from retrospeedlab.games.sluicewell.effects import shake, signal
from retrospeedlab.games.sluicewell.layout import (
    CLEARED,
    JAMS,
    LOCK,
    LOCK_SPLITS,
    MODE,
    MODE_TIMER,
    SPLIT_SIZE,
    SPLIT_START,
    TIMER,
)
from retrospeedlab.games.sluicewell.locks import FINAL_LOCK
from retrospeedlab.games.sluicewell.stage import in_endless
from retrospeedlab.games.sluicewell.tuning import (
    BYTE_LIMIT,
    CLEAR_FRAMES,
    COUNT_LIMIT,
    FINALE_FRAMES,
    JAM_FRAMES,
    SHAKE_FRAMES,
)


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames


def cue(ram: bytearray, mode: int, frames: int) -> None:
    switch(ram, mode, frames)
    signal(ram, MUSIC)


def jam(ram: bytearray) -> None:
    ram[JAMS] = min(BYTE_LIMIT, ram[JAMS] + 1)
    shake(ram, SHAKE_FRAMES)
    signal(ram, JAMMED)
    switch(ram, JAM, JAM_FRAMES)


def record_split(ram: bytearray) -> None:
    if in_endless(ram):
        return
    split = triple(ram, TIMER) - triple(ram, SPLIT_START)
    set_triple(ram, LOCK_SPLITS + ram[LOCK] * SPLIT_SIZE, split)


def lock_cleared(ram: bytearray) -> None:
    record_split(ram)
    if not in_endless(ram) and ram[LOCK] == FINAL_LOCK:
        switch(ram, FINALE, FINALE_FRAMES)
        signal(ram, FANFARE)
        return
    switch(ram, CLEAR, CLEAR_FRAMES)
    signal(ram, QUOTA)


def next_lock(ram: bytearray) -> None:
    if in_endless(ram):
        set_word(ram, CLEARED, min(COUNT_LIMIT, word(ram, CLEARED) + 1))
    else:
        ram[LOCK] += 1
