from collections.abc import Callable

from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON, level_seed
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word
from retrospeedlab.games.tiltknight import story
from retrospeedlab.games.tiltknight.codes import (
    CONFETTI,
    DROP,
    FEATHER,
    FINALE,
    INTRO,
    LIFT,
    MUSIC,
    OUTRO,
    OVER,
    PLAY,
    PLUNGE,
    STORY,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.tiltknight.effects import burst, signal, tick_effects
from retrospeedlab.games.tiltknight.layout import (
    BALLS,
    BUMPS,
    CLEARED,
    DROPS,
    ENDLESS,
    FLOOR,
    FLOOR_LIT,
    FLOOR_SLOTS,
    FLOOR_SPLITS,
    FRAME,
    FX_RNG,
    LIT,
    MODE,
    MODE_TIMER,
    NUDGES,
    RUN_SEED,
    SHOT,
    SHOTS,
    SOUND_EVENTS,
    SPLIT_SIZE,
    TIMER,
    TITLE_CLOCK,
    TOP_FLOOR,
    UNLOCKED,
)
from retrospeedlab.games.tiltknight.nudge import cool_down
from retrospeedlab.games.tiltknight.play import update_intro, update_play, update_plunge
from retrospeedlab.games.tiltknight.stage import in_endless
from retrospeedlab.games.tiltknight.tables import TABLES
from retrospeedlab.games.tiltknight.transitions import begin_floor, climb, cue, fall, seat, switch
from retrospeedlab.games.tiltknight.tuning import (
    BELL_Y,
    CENTER,
    ENDLESS_BALLS,
    INTRO_FRAMES,
    OVER_HOLD_FRAMES,
    TIMER_LIMIT,
    WIN_HOLD_FRAMES,
)

FX_SEED = 0x7A11
WORD_MASK = 0xFFFF
TITLE_CUE = 1
FIREWORK_EVERY = 12
FIREWORK_STEP = 53
FIREWORK_SPAN = 140
FIREWORK_RISE = 29
FIREWORK_HEIGHT = 90
COUNTERS = (DROPS, NUDGES, BUMPS, SHOTS)


def new_run(ram: bytearray) -> None:
    ram[FLOOR], ram[TOP_FLOOR], ram[LIT], ram[BALLS] = 0, 0, 0, ENDLESS_BALLS
    for counter in COUNTERS:
        set_word(ram, counter, 0)
    set_triple(ram, TIMER, 0)
    ram[FLOOR_LIT : FLOOR_LIT + FLOOR_SLOTS] = bytes(FLOOR_SLOTS)
    ram[FLOOR_SPLITS : FLOOR_SPLITS + len(TABLES) * SPLIT_SIZE] = bytes(len(TABLES) * SPLIT_SIZE)


def first_floor(ram: bytearray) -> None:
    begin_floor(ram)
    seat(ram, INTRO_FRAMES)


def new_game(ram: bytearray) -> None:
    new_run(ram)
    first_floor(ram)


# No music cue here, so the title theme plays on under the intro.
def roll(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def open_endless(ram: bytearray) -> None:
    ram[ENDLESS] = 1
    set_word(ram, RUN_SEED, level_seed(word(ram, TITLE_CLOCK), ram[FRAME]))
    set_word(ram, CLEARED, 0)


def title(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, TITLE_CLOCK, (word(ram, TITLE_CLOCK) + 1) & WORD_MASK)
    if word(ram, TITLE_CLOCK) == TITLE_CUE:
        signal(ram, MUSIC)
    if pressed & BEGIN:
        new_run(ram)
        roll(ram, STORY, story.INTRO)
    elif ram[UNLOCKED] and pressed & ENDLESS_BUTTON:
        open_endless(ram)
        new_game(ram)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        first_floor(ram)


def lift(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        climb(ram)


def drop(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if in_endless(ram):
        ram[BALLS] = max(0, ram[BALLS] - 1)
        if not ram[BALLS]:
            cue(ram, OVER, OVER_HOLD_FRAMES)
            return
    fall(ram)


def finale(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % FIREWORK_EVERY == 0:
        step = ram[MODE_TIMER] // FIREWORK_EVERY
        spot = (
            CENTER - FIREWORK_SPAN // 2 + step * FIREWORK_STEP % FIREWORK_SPAN,
            BELL_Y + step * FIREWORK_RISE % FIREWORK_HEIGHT,
        )
        burst(ram, spot, CONFETTI, 10, 3)
        burst(ram, spot, FEATHER, 4, 2)
    if not ram[MODE_TIMER]:
        roll(ram, OUTRO, story.OUTRO)
        signal(ram, MUSIC)


def ending(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.OUTRO):
        cue(ram, WIN, WIN_HOLD_FRAMES)


def finished(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & START and not ram[MODE_TIMER]:
        ram[UNLOCKED] = 1
        cue(ram, TITLE, 0)


def endless_over(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & START and not ram[MODE_TIMER]:
        ram[ENDLESS] = 0
        cue(ram, TITLE, 0)


HANDLERS: dict[int, Callable[[bytearray, int, int], None]] = {
    TITLE: title,
    STORY: telling,
    INTRO: update_intro,
    PLUNGE: update_plunge,
    PLAY: update_play,
    LIFT: lift,
    DROP: drop,
    FINALE: finale,
    OUTRO: ending,
    WIN: finished,
    OVER: endless_over,
}


def power_on(ram: bytearray, unlocked: bool) -> None:
    ram[:] = bytes(len(ram))
    ram[UNLOCKED] = int(unlocked)
    set_word(ram, FX_RNG, FX_SEED)
    switch(ram, TITLE, 0)


def advance(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, SOUND_EVENTS, 0)
    ram[FRAME] = (ram[FRAME] + 1) & 0xFF
    mode = ram[MODE]
    ram[MODE_TIMER] = max(0, ram[MODE_TIMER] - 1)
    if mode in TIMED:
        set_triple(ram, TIMER, min(TIMER_LIMIT, triple(ram, TIMER) + 1))
        cool_down(ram)
    if mode in WORLD:
        tick_effects(ram)
    HANDLERS[mode](ram, held, pressed)
