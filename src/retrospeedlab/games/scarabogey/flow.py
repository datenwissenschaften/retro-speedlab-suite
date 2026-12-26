from collections.abc import Callable

from retrospeedlab.games.scarabogey import story
from retrospeedlab.games.scarabogey.codes import (
    AIM,
    BUST,
    CROWNED,
    ENDLESS_OVER,
    INTRO,
    METER,
    MUSIC,
    OUTRO,
    ROLL,
    SPLASH,
    STORY,
    SUNK,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.scarabogey.effects import signal, tick_effects
from retrospeedlab.games.scarabogey.layout import (
    ACES,
    CARD,
    CARD_SLOTS,
    ENDLESS,
    ENDLESS_CLEARED,
    ENDLESS_END,
    ENDLESS_SEED,
    FRAME,
    GARDEN,
    HOLE,
    MODE,
    MODE_TIMER,
    PARTICLES,
    RNG,
    SHOT,
    SOUND_EVENTS,
    SPLIT,
    SPLIT_SIZE,
    SPLITS,
    STROKES,
    TIMER,
    UNLOCKED,
)
from retrospeedlab.games.scarabogey.play import back_to_lie, rolling, tee_up
from retrospeedlab.games.scarabogey.shot import aiming, metering
from retrospeedlab.games.scarabogey.stage import LAST_GARDEN, card_index, hole_of, last_hole_of_garden
from retrospeedlab.games.scarabogey.tuning import CROWNED_FRAMES, INTRO_FRAMES, WIN_RETURN_FRAMES
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

TIMER_LIMIT = 0xFFFFFF
CLEARED_LIMIT = 0xFFFF
TITLE_SEED = 0x5CA2
TITLE_CUE = 1
BYTE = 0xFF


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames
    signal(ram, MUSIC)


def begin_garden(ram: bytearray) -> None:
    set_triple(ram, SPLIT, 0)
    switch(ram, INTRO, INTRO_FRAMES)


# No music cue here, so the title theme plays on under the intro.
def roll_story(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def new_run(ram: bytearray) -> None:
    ram[GARDEN] = 0
    ram[TIMER:PARTICLES] = bytes(PARTICLES - TIMER)
    ram[SPLITS : CARD + CARD_SLOTS] = bytes(CARD + CARD_SLOTS - SPLITS)


def new_game(ram: bytearray) -> None:
    new_run(ram)
    begin_garden(ram)


def title(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] == TITLE_CUE:
        signal(ram, MUSIC)
    if pressed & BEGIN:
        new_run(ram)
        roll_story(ram, STORY, story.INTRO)
    elif ram[UNLOCKED] and pressed & ENDLESS_BUTTON:
        ram[ENDLESS] = 1
        set_word(ram, ENDLESS_SEED, word(ram, RNG))
        set_word(ram, ENDLESS_CLEARED, 0)
        new_game(ram)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        begin_garden(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    tee_up(ram, hole_of(ram))
    signal(ram, MUSIC)


def roll(ram: bytearray, held: int, pressed: int) -> None:
    rolling(ram, hole_of(ram), pressed)
    if ram[MODE] != SUNK or ram[ENDLESS]:
        return
    index = card_index(ram)
    if index < CARD_SLOTS:
        ram[CARD + index] = ram[STROKES]
    if ram[STROKES] == 1:
        ram[ACES] = min(BYTE, ram[ACES] + 1)
    if ram[GARDEN] >= LAST_GARDEN and last_hole_of_garden(ram):
        set_triple(ram, SPLITS + LAST_GARDEN * SPLIT_SIZE, triple(ram, SPLIT))
        switch(ram, CROWNED, CROWNED_FRAMES)


def splash(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        back_to_lie(ram, hole_of(ram))


def sunk(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if ram[ENDLESS]:
        set_word(ram, ENDLESS_CLEARED, min(CLEARED_LIMIT, word(ram, ENDLESS_CLEARED) + 1))
        tee_up(ram, hole_of(ram))
        return
    if not last_hole_of_garden(ram):
        ram[HOLE] += 1
        tee_up(ram, hole_of(ram))
        return
    set_triple(ram, SPLITS + ram[GARDEN] * SPLIT_SIZE, triple(ram, SPLIT))
    ram[GARDEN], ram[HOLE] = min(LAST_GARDEN, ram[GARDEN] + 1), 0
    begin_garden(ram)


def busted(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if ram[ENDLESS]:
        switch(ram, ENDLESS_OVER, WIN_RETURN_FRAMES)
        return
    tee_up(ram, hole_of(ram))


def crowned(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        roll_story(ram, OUTRO, story.OUTRO)
        signal(ram, MUSIC)


def ending(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.OUTRO):
        switch(ram, WIN, WIN_RETURN_FRAMES)


def victory(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER] and pressed & START:
        power_on(ram, True)


def endless_over(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER] and pressed & START:
        ram[ENDLESS:ENDLESS_END] = bytes(ENDLESS_END - ENDLESS)
        switch(ram, TITLE, 0)


HANDLERS: dict[int, Callable[[bytearray, int, int], None]] = {
    TITLE: title,
    STORY: telling,
    INTRO: intro,
    AIM: aiming,
    METER: metering,
    ROLL: roll,
    SPLASH: splash,
    SUNK: sunk,
    BUST: busted,
    CROWNED: crowned,
    OUTRO: ending,
    WIN: victory,
    ENDLESS_OVER: endless_over,
}


def power_on(ram: bytearray, unlocked: bool) -> None:
    ram[:] = bytes(len(ram))
    ram[UNLOCKED] = unlocked
    set_word(ram, RNG, TITLE_SEED)
    switch(ram, TITLE, TITLE_CUE + 1)


def advance(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, SOUND_EVENTS, 0)
    ram[FRAME] = (ram[FRAME] + 1) & BYTE
    next_random(ram, RNG)
    ram[MODE_TIMER] = max(0, ram[MODE_TIMER] - 1)
    mode = ram[MODE]
    if mode in TIMED:
        set_triple(ram, TIMER, min(TIMER_LIMIT, triple(ram, TIMER) + 1))
        set_triple(ram, SPLIT, min(TIMER_LIMIT, triple(ram, SPLIT) + 1))
    if mode in WORLD:
        tick_effects(ram)
    HANDLERS[mode](ram, held, pressed)
