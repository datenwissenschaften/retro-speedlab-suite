from collections.abc import Callable

from retrospeedlab.games.caromfist import story
from retrospeedlab.games.caromfist.codes import (
    CLEAR,
    CONFETTI,
    DOWN,
    FINALE,
    INTRO,
    MUSIC,
    OUTRO,
    OVER,
    PLAY,
    STAND,
    STAR,
    STORY,
    TIMED,
    TITLE,
    WIN,
    WORLD,
    WRECKED,
)
from retrospeedlab.games.caromfist.districts import DISTRICTS
from retrospeedlab.games.caromfist.effects import burst, shake, signal, tick_effects
from retrospeedlab.games.caromfist.layout import (
    AI_RNG,
    BEST_CAROM,
    CAROMS,
    CLEARED,
    DISTRICT,
    DISTRICT_SPLITS,
    ENDLESS,
    FRAME,
    FX_RNG,
    HEALTH,
    HERO_STATE,
    HERO_VZ,
    HERO_Z,
    INVULNERABLE,
    KOS,
    LIVES,
    LIVES_LOST,
    MODE,
    MODE_TIMER,
    RUN_SEED,
    SHOT,
    SOUND_EVENTS,
    SPLIT_SIZE,
    SPLIT_START,
    TIMER,
    TITLE_CLOCK,
    UNLOCKED,
    WRECKS,
)
from retrospeedlab.games.caromfist.play import update_play
from retrospeedlab.games.caromfist.transitions import begin_district, cue, next_district, switch
from retrospeedlab.games.caromfist.tuning import (
    BYTE_LIMIT,
    CENTER,
    FULL_HEALTH,
    OVER_HOLD_FRAMES,
    RESPAWN_GRACE,
    START_LIVES,
    TIMER_LIMIT,
    WIN_HOLD_FRAMES,
    WRECKED_FRAMES,
)
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON, level_seed
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

FX_SEED = 0x5C3A
AI_SEED = 0x2B71
WORD_MASK = 0xFFFF
TITLE_CUE = 1
FIREWORK_EVERY = 12
FIREWORK_STEP = 53
FIREWORK_SPAN = 180
FIREWORK_RISE = 29
FIREWORK_TOP = 40
FIREWORK_HEIGHT = 70
SPLITS_SIZE = len(DISTRICTS) * SPLIT_SIZE


def new_run(ram: bytearray) -> None:
    ram[DISTRICT], ram[LIVES], ram[LIVES_LOST], ram[WRECKS], ram[BEST_CAROM] = 0, START_LIVES, 0, 0, 0
    set_word(ram, CAROMS, 0)
    set_word(ram, KOS, 0)
    set_triple(ram, TIMER, 0)
    set_triple(ram, SPLIT_START, 0)
    ram[DISTRICT_SPLITS : DISTRICT_SPLITS + SPLITS_SIZE] = bytes(SPLITS_SIZE)


def new_game(ram: bytearray) -> None:
    new_run(ram)
    begin_district(ram)


# No music cue here, so the title theme plays on under the intro.
def roll(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def open_endless(ram: bytearray) -> None:
    ram[ENDLESS] = 1
    set_word(ram, RUN_SEED, level_seed(word(ram, TITLE_CLOCK), ram[FRAME]))
    set_word(ram, AI_RNG, word(ram, RUN_SEED))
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
        begin_district(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        switch(ram, PLAY, 0)


def respawn(ram: bytearray) -> None:
    ram[HEALTH], ram[INVULNERABLE] = FULL_HEALTH, RESPAWN_GRACE
    ram[HERO_STATE], ram[HERO_Z], ram[HERO_VZ] = STAND, 0, 0
    switch(ram, PLAY, 0)


def down(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if ram[LIVES]:
        respawn(ram)
    elif ram[ENDLESS]:
        cue(ram, OVER, OVER_HOLD_FRAMES)
    else:
        shake(ram, WRECKED_FRAMES // 8)
        switch(ram, WRECKED, WRECKED_FRAMES)


def wrecked(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    ram[LIVES], ram[WRECKS] = START_LIVES, min(BYTE_LIMIT, ram[WRECKS] + 1)
    begin_district(ram)


def cleared_district(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        next_district(ram)


def finale(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % FIREWORK_EVERY == 0:
        step = ram[MODE_TIMER] // FIREWORK_EVERY
        spot = (
            CENTER - FIREWORK_SPAN // 2 + step * FIREWORK_STEP % FIREWORK_SPAN,
            FIREWORK_TOP + step * FIREWORK_RISE % FIREWORK_HEIGHT,
        )
        burst(ram, spot, CONFETTI, 10, 3)
        burst(ram, spot, STAR, 4, 2)
    if not ram[MODE_TIMER]:
        roll(ram, OUTRO, story.OUTRO)
        signal(ram, MUSIC)


def ending(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.OUTRO):
        switch(ram, WIN, WIN_HOLD_FRAMES)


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
    INTRO: intro,
    PLAY: update_play,
    DOWN: down,
    WRECKED: wrecked,
    CLEAR: cleared_district,
    FINALE: finale,
    OUTRO: ending,
    WIN: finished,
    OVER: endless_over,
}


def power_on(ram: bytearray, unlocked: bool) -> None:
    ram[:] = bytes(len(ram))
    ram[UNLOCKED] = int(unlocked)
    set_word(ram, FX_RNG, FX_SEED)
    set_word(ram, AI_RNG, AI_SEED)
    switch(ram, TITLE, 0)


def advance(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, SOUND_EVENTS, 0)
    ram[FRAME] = (ram[FRAME] + 1) & 0xFF
    mode = ram[MODE]
    ram[MODE_TIMER] = max(0, ram[MODE_TIMER] - 1)
    if mode in TIMED:
        set_triple(ram, TIMER, min(TIMER_LIMIT, triple(ram, TIMER) + 1))
    if mode in WORLD:
        tick_effects(ram)
    HANDLERS[mode](ram, held, pressed)
