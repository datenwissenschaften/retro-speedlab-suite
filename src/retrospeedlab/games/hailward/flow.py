from collections.abc import Callable

from retrospeedlab.games.hailward import story
from retrospeedlab.games.hailward.begin import begin_wave
from retrospeedlab.games.hailward.codes import (
    CLEAR,
    FINALE,
    INTRO,
    LOST,
    MUSIC,
    OUTRO,
    OVER,
    PLAY,
    SNOW,
    STORY,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.hailward.effects import burst, cue, signal, tick_effects
from retrospeedlab.games.hailward.layout import (
    ENDLESS,
    ENDLESS_CLEARED,
    ENDLESS_SEED,
    FLASHES,
    FRAME,
    FX_RNG,
    MELTED,
    MODE,
    MODE_TIMER,
    RETRIES,
    SAVED,
    SHOT,
    SOUND_EVENTS,
    SPLIT,
    SPLIT_SIZE,
    SUNK,
    TIMER,
    TITLE_CLOCK,
    UNLOCKED,
    WAVE,
    WAVE_SPLITS,
)
from retrospeedlab.games.hailward.play import update_play
from retrospeedlab.games.hailward.stage import cleared, in_endless
from retrospeedlab.games.hailward.tuning import COUNT_LIMIT, OVER_HOLD_FRAMES, TIMER_LIMIT, WIN_HOLD_FRAMES
from retrospeedlab.games.hailward.waves import LAST_WAVE, WAVES
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON, level_seed
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

FX_SEED = 0x51D3
TITLE_CUE = 1
SPLIT_MODES = frozenset({INTRO, PLAY, LOST})
STATS = (MELTED, SAVED, FLASHES)
SPLIT_BYTES = len(WAVES) * SPLIT_SIZE
SNOW_EVERY = 6
SNOW_STEP = 37
BYTE = 0xFF


def new_run(ram: bytearray) -> None:
    ram[WAVE], ram[RETRIES], ram[SUNK] = 0, 0, 0
    for stat in STATS:
        set_word(ram, stat, 0)
    set_triple(ram, TIMER, 0)
    set_triple(ram, SPLIT, 0)
    ram[WAVE_SPLITS : WAVE_SPLITS + SPLIT_BYTES] = bytes(SPLIT_BYTES)


def new_game(ram: bytearray) -> None:
    new_run(ram)
    begin_wave(ram)


# No music cue here, so the title theme plays on under the intro.
def roll(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def open_endless(ram: bytearray) -> None:
    ram[ENDLESS] = 1
    set_word(ram, ENDLESS_SEED, level_seed(word(ram, TITLE_CLOCK), ram[FRAME]))
    set_word(ram, ENDLESS_CLEARED, 0)


def title(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, TITLE_CLOCK, (word(ram, TITLE_CLOCK) + 1) & COUNT_LIMIT)
    if ram[MODE_TIMER] == TITLE_CUE:
        signal(ram, MUSIC)
    if pressed & BEGIN:
        new_run(ram)
        roll(ram, STORY, story.INTRO)
    elif ram[UNLOCKED] and pressed & ENDLESS_BUTTON:
        open_endless(ram)
        new_game(ram)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        begin_wave(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        cue(ram, PLAY, 0)


def next_wave(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if in_endless(ram):
        set_word(ram, ENDLESS_CLEARED, min(COUNT_LIMIT, cleared(ram) + 1))
    else:
        ram[WAVE] = min(LAST_WAVE, ram[WAVE] + 1)
    set_triple(ram, SPLIT, 0)
    begin_wave(ram)


def lost(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if in_endless(ram):
        cue(ram, OVER, OVER_HOLD_FRAMES)
        return
    ram[RETRIES] = min(BYTE, ram[RETRIES] + 1)
    begin_wave(ram)


def finale(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % SNOW_EVERY == 0:
        x = 96 + ram[MODE_TIMER] * SNOW_STEP % 150
        burst(ram, SNOW, (x, 30 + ram[MODE_TIMER] % 40), 3, 4)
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
    INTRO: intro,
    PLAY: update_play,
    CLEAR: next_wave,
    LOST: lost,
    FINALE: finale,
    OUTRO: ending,
    WIN: finished,
    OVER: endless_over,
}


def power_on(ram: bytearray, unlocked: bool) -> None:
    ram[:] = bytes(len(ram))
    ram[UNLOCKED] = int(unlocked)
    set_word(ram, FX_RNG, FX_SEED)
    ram[MODE], ram[MODE_TIMER] = TITLE, TITLE_CUE + 1


def advance(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, SOUND_EVENTS, 0)
    ram[FRAME] = (ram[FRAME] + 1) & BYTE
    mode = ram[MODE]
    ram[MODE_TIMER] = max(0, ram[MODE_TIMER] - 1)
    if mode in TIMED:
        set_triple(ram, TIMER, min(TIMER_LIMIT, triple(ram, TIMER) + 1))
    if mode in SPLIT_MODES:
        set_triple(ram, SPLIT, min(TIMER_LIMIT, triple(ram, SPLIT) + 1))
    if mode in WORLD:
        tick_effects(ram, ram[FRAME])
    HANDLERS[mode](ram, held, pressed)
