from retrospeedlab.games.fusehop.blast import BLAST_SLOT_ADDRESSES
from retrospeedlab.games.fusehop.borer import start_borer
from retrospeedlab.games.fusehop.codes import CLEAR, CONFETTI, FANFARE, FINALE, INTRO, LIFT_UP, MUSIC, SPARK, START
from retrospeedlab.games.fusehop.effects import burst, shake, signal
from retrospeedlab.games.fusehop.foes import spawn_foes
from retrospeedlab.games.fusehop.grid import find, foe_spawns, load_chamber, screen_point
from retrospeedlab.games.fusehop.hero import place_hero
from retrospeedlab.games.fusehop.jars import clear_jars
from retrospeedlab.games.fusehop.layout import (
    BANNER_TIMER,
    BLAST_TIMER,
    CHAIN_TIMER,
    CHAMBER,
    CHAMBER_CLOCK,
    CLEARED,
    HERO_X,
    HERO_Y,
    LIVES,
    MINE,
    MINE_SPLITS,
    MODE,
    MODE_TIMER,
    SPLIT_SIZE,
    SPLIT_START,
    TIMER,
)
from retrospeedlab.games.fusehop.stage import current_chamber, in_endless, last_chamber
from retrospeedlab.games.fusehop.tuning import CLEAR_FRAMES, COUNT_LIMIT, FINALE_FRAMES, INTRO_FRAMES, MOST_LIVES
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

FINALE_SHAKE = 24


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames


def cue(ram: bytearray, mode: int, frames: int) -> None:
    switch(ram, mode, frames)
    signal(ram, MUSIC)


def begin_chamber(ram: bytearray) -> None:
    chamber = current_chamber(ram)
    load_chamber(ram, chamber)
    place_hero(ram, find(ram, START))
    spawn_foes(ram, foe_spawns(chamber))
    start_borer(ram, chamber)
    clear_jars(ram)
    for slot in BLAST_SLOT_ADDRESSES:
        ram[slot + BLAST_TIMER] = 0
    set_word(ram, CHAMBER_CLOCK, 0)
    ram[BANNER_TIMER], ram[CHAIN_TIMER] = 0, 0
    cue(ram, INTRO, INTRO_FRAMES)


def begin_mine(ram: bytearray) -> None:
    set_triple(ram, SPLIT_START, triple(ram, TIMER))
    begin_chamber(ram)


def record_split(ram: bytearray) -> None:
    if in_endless(ram):
        return
    split = triple(ram, TIMER) - triple(ram, SPLIT_START)
    set_triple(ram, MINE_SPLITS + ram[MINE] * SPLIT_SIZE, split)


def hero_spot(ram: bytearray) -> tuple[int, int]:
    return screen_point((ram[HERO_X], ram[HERO_Y]))


def borer_down(ram: bytearray) -> None:
    record_split(ram)
    burst(ram, hero_spot(ram), CONFETTI, 16, 3)
    shake(ram, FINALE_SHAKE)
    signal(ram, FANFARE)
    switch(ram, FINALE, FINALE_FRAMES)


def chamber_done(ram: bytearray) -> None:
    if last_chamber(ram):
        record_split(ram)
        ram[LIVES] = min(MOST_LIVES, ram[LIVES] + 1)
    burst(ram, hero_spot(ram), SPARK, 12, 2)
    signal(ram, LIFT_UP)
    switch(ram, CLEAR, CLEAR_FRAMES)


def next_chamber(ram: bytearray) -> None:
    fresh = last_chamber(ram)
    if in_endless(ram):
        set_word(ram, CLEARED, min(COUNT_LIMIT, word(ram, CLEARED) + 1))
    elif fresh:
        ram[MINE], ram[CHAMBER] = ram[MINE] + 1, 0
    else:
        ram[CHAMBER] += 1
    if fresh:
        begin_mine(ram)
    else:
        begin_chamber(ram)
