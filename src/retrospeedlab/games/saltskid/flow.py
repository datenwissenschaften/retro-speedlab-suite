from collections.abc import Callable

from retrospeedlab.games.saltskid import story
from retrospeedlab.games.saltskid.codes import (
    BEEP,
    COUNTDOWN,
    CROWNED,
    ENDLESS_OVER,
    FINISH,
    GO,
    GO_BANNER,
    INTRO,
    LOST,
    MUSIC,
    OUTRO,
    RACE,
    SAIL_START_BANNER,
    STORY,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.saltskid.courses import LAST_COURSE
from retrospeedlab.games.saltskid.effects import banner, flash, signal, tick_effects
from retrospeedlab.games.saltskid.layout import (
    BOOST,
    ENDLESS,
    ENDLESS_CLEARED,
    ENDLESS_END,
    ENDLESS_SEED,
    FRAME,
    LAP_START,
    LEVEL,
    MODE,
    MODE_TIMER,
    OVERTAKES,
    PREVIOUS_BUTTONS,
    RETRIES,
    RNG,
    SAILS_FIRED,
    SHOT,
    SOUND_EVENTS,
    SPLIT,
    SPLIT_SIZE,
    SPLITS,
    START_READY,
    TIMER,
    UNLOCKED,
    WIND_TIMER,
)
from retrospeedlab.games.saltskid.race import begin_race, race_frame
from retrospeedlab.games.saltskid.stage import course_of, track_now
from retrospeedlab.games.saltskid.standings import count_lap, crossed, gusts, outsailed, rank
from retrospeedlab.games.saltskid.tuning import (
    COUNT_STEP,
    COUNTDOWN_FRAMES,
    CROWNED_FRAMES,
    FINISH_FRAMES,
    INTRO_FRAMES,
    LOST_FRAMES,
    START_BOOST_FRAMES,
    START_WINDOW,
    WIN_RETURN_FRAMES,
)
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.pad import BEGIN, START, A
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

TIMER_LIMIT = 0xFFFFFF
CLEARED_LIMIT = 0xFFFF
TITLE_SEED = 0x5A17
TITLE_CUE = 1
COURSE_COUNT = LAST_COURSE + 1


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames
    signal(ram, MUSIC)


def begin_course(ram: bytearray) -> None:
    set_triple(ram, SPLIT, 0)
    switch(ram, INTRO, INTRO_FRAMES)


# No music cue here, so the title theme plays on under the intro.
def roll(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def new_run(ram: bytearray) -> None:
    ram[LEVEL], ram[RETRIES] = 0, 0
    set_word(ram, SAILS_FIRED, 0)
    set_word(ram, OVERTAKES, 0)
    set_triple(ram, TIMER, 0)
    ram[SPLITS : SPLITS + COURSE_COUNT * SPLIT_SIZE] = bytes(COURSE_COUNT * SPLIT_SIZE)


def new_game(ram: bytearray) -> None:
    new_run(ram)
    begin_course(ram)


def title(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] == TITLE_CUE:
        signal(ram, MUSIC)
    if pressed & BEGIN:
        new_run(ram)
        roll(ram, STORY, story.INTRO)
    elif ram[UNLOCKED] and pressed & ENDLESS_BUTTON:
        ram[ENDLESS] = 1
        set_word(ram, ENDLESS_SEED, word(ram, RNG))
        set_word(ram, ENDLESS_CLEARED, 0)
        new_game(ram)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        begin_course(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    begin_race(ram)
    switch(ram, COUNTDOWN, COUNTDOWN_FRAMES)


def countdown(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & A and ram[MODE_TIMER] <= START_WINDOW:
        ram[START_READY] = 1
    if not held & A:
        ram[START_READY] = 0
    if ram[MODE_TIMER] % COUNT_STEP == 0 and ram[MODE_TIMER]:
        signal(ram, BEEP)
    if ram[MODE_TIMER]:
        return
    banner(ram, GO_BANNER)
    if ram[START_READY]:
        ram[BOOST] = START_BOOST_FRAMES
        banner(ram, SAIL_START_BANNER)
    ram[WIND_TIMER] = 1
    set_triple(ram, LAP_START, triple(ram, SPLIT))
    signal(ram, GO)
    switch(ram, RACE, 0)


def race(ram: bytearray, held: int, pressed: int) -> None:
    race_frame(ram, held, ram[PREVIOUS_BUTTONS] & ~held)
    set_triple(ram, SPLIT, min(TIMER_LIMIT, triple(ram, SPLIT) + 1))
    course, track = course_of(ram), track_now(ram)
    count_lap(ram, course, track)
    rank(ram)
    gusts(ram, course)
    if crossed(ram, course, track):
        win_race(ram)
    elif outsailed(ram):
        switch(ram, LOST, LOST_FRAMES)


def win_race(ram: bytearray) -> None:
    flash(ram)
    if not ram[ENDLESS]:
        set_triple(ram, SPLITS + ram[LEVEL] * SPLIT_SIZE, triple(ram, SPLIT))
    if not ram[ENDLESS] and ram[LEVEL] == LAST_COURSE:
        switch(ram, CROWNED, CROWNED_FRAMES)
        return
    switch(ram, FINISH, FINISH_FRAMES)


def coast(ram: bytearray) -> None:
    race_frame(ram, 0, 0)


def finish(ram: bytearray, held: int, pressed: int) -> None:
    coast(ram)
    if ram[MODE_TIMER]:
        return
    if ram[ENDLESS]:
        set_word(ram, ENDLESS_CLEARED, min(CLEARED_LIMIT, word(ram, ENDLESS_CLEARED) + 1))
    else:
        ram[LEVEL] = min(LAST_COURSE, ram[LEVEL] + 1)
    begin_course(ram)


def lost(ram: bytearray, held: int, pressed: int) -> None:
    coast(ram)
    if ram[MODE_TIMER]:
        return
    ram[RETRIES] = min(0xFF, ram[RETRIES] + 1)
    if ram[ENDLESS]:
        switch(ram, ENDLESS_OVER, WIN_RETURN_FRAMES)
        return
    switch(ram, INTRO, INTRO_FRAMES)


def crowned(ram: bytearray, held: int, pressed: int) -> None:
    coast(ram)
    if not ram[MODE_TIMER]:
        roll(ram, OUTRO, story.OUTRO)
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
    COUNTDOWN: countdown,
    RACE: race,
    FINISH: finish,
    LOST: lost,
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
    ram[FRAME] = (ram[FRAME] + 1) & 0xFF
    mode = ram[MODE]
    # The dice hold still through the intro, so the races are the same whether it is watched or skipped.
    if mode != STORY:
        next_random(ram, RNG)
    ram[MODE_TIMER] = max(0, ram[MODE_TIMER] - 1)
    if mode in TIMED:
        set_triple(ram, TIMER, min(TIMER_LIMIT, triple(ram, TIMER) + 1))
    if mode in WORLD:
        tick_effects(ram)
    HANDLERS[mode](ram, held, pressed)
