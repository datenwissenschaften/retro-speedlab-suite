from retrospeedlab.games.duskstep.codes import (
    CHECKPOINT,
    CHECKPOINT_BANNER,
    CLEAR,
    CONFETTI,
    FANFARE,
    FINALE,
    INTRO,
    MUSIC,
    NOON,
    PLAY,
    ROUTE_DONE,
    STAR,
)
from retrospeedlab.games.duskstep.effects import banner, burst, signal
from retrospeedlab.games.duskstep.fox import fox_px, layer, place_fox, screen_spot
from retrospeedlab.games.duskstep.layout import (
    CHECKPOINT_SEGMENT,
    CLEARED,
    LIVES,
    MODE,
    MODE_TIMER,
    ROUTE,
    ROUTE_SPLITS,
    SPLIT_SIZE,
    SPLIT_START,
    TIMER,
)
from retrospeedlab.games.duskstep.magpie import release_magpie
from retrospeedlab.games.duskstep.stage import at_finale, in_endless, route_index
from retrospeedlab.games.duskstep.tuning import (
    CHECKPOINT_EVERY,
    CLEAR_FRAMES,
    COUNT_LIMIT,
    FINALE_FRAMES,
    INTRO_FRAMES,
    MOST_LIVES,
    SEGMENT_WIDTH,
    SPAWN_OFFSET,
)
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames


def cue(ram: bytearray, mode: int, frames: int) -> None:
    switch(ram, mode, frames)
    signal(ram, MUSIC)


def spawn_at(ram: bytearray, segment: int) -> None:
    place_fox(ram, segment * SEGMENT_WIDTH + SPAWN_OFFSET, NOON)


def restart_route(ram: bytearray) -> None:
    set_triple(ram, CHECKPOINT_SEGMENT, 0)
    spawn_at(ram, 0)
    if at_finale(ram):
        release_magpie(ram, fox_px(ram))
    cue(ram, INTRO, INTRO_FRAMES)


def begin_route(ram: bytearray) -> None:
    set_triple(ram, SPLIT_START, triple(ram, TIMER))
    restart_route(ram)


def respawn(ram: bytearray) -> None:
    spawn_at(ram, triple(ram, CHECKPOINT_SEGMENT))
    switch(ram, PLAY, 0)


def pass_checkpoint(ram: bytearray) -> None:
    segment = fox_px(ram) // SEGMENT_WIDTH
    if segment % CHECKPOINT_EVERY or segment <= triple(ram, CHECKPOINT_SEGMENT):
        return
    set_triple(ram, CHECKPOINT_SEGMENT, segment)
    burst(ram, screen_spot(ram, layer(ram)), STAR, 8, 2)
    signal(ram, CHECKPOINT)
    banner(ram, CHECKPOINT_BANNER)
    if in_endless(ram):
        set_word(ram, CLEARED, min(COUNT_LIMIT, word(ram, CLEARED) + 1))


def record_split(ram: bytearray) -> None:
    split = triple(ram, TIMER) - triple(ram, SPLIT_START)
    set_triple(ram, ROUTE_SPLITS + route_index(ram) * SPLIT_SIZE, split)


def finish_route(ram: bytearray) -> None:
    record_split(ram)
    burst(ram, screen_spot(ram, layer(ram)), CONFETTI, 20, 3)
    if at_finale(ram):
        signal(ram, FANFARE)
        switch(ram, FINALE, FINALE_FRAMES)
        return
    signal(ram, ROUTE_DONE)
    switch(ram, CLEAR, CLEAR_FRAMES)


def next_route(ram: bytearray) -> None:
    ram[ROUTE] += 1
    ram[LIVES] = min(MOST_LIVES, ram[LIVES] + 1)
    begin_route(ram)
