from collections.abc import Callable

from retrospeedlab.games.hushbeat import story
from retrospeedlab.games.hushbeat.clock import reset_clock, tick
from retrospeedlab.games.hushbeat.codes import (
    CAUGHT,
    CLEAR,
    CONFETTI,
    FINALE,
    HUSH,
    INTRO,
    OUTRO,
    OVER,
    PLAY,
    SHIFT,
    SPARK,
    STORY,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.hushbeat.effects import burst, signal, tick_effects
from retrospeedlab.games.hushbeat.endless_flow import (
    close_endless,
    end_endless,
    next_endless_level,
    open_endless,
    struck_out,
)
from retrospeedlab.games.hushbeat.layout import (
    BAR_BEAT,
    BEST_STREAK,
    BUSTS,
    CLOSE_CALLS,
    FLASH,
    FRAME,
    GRADE_TIMER,
    HEIST,
    HEIST_BUSTS,
    HEIST_LOOT,
    HEIST_SPLITS,
    LOOT_TOTAL,
    MODE,
    MODE_TIMER,
    MOVE_TIMER,
    PENDING_TEMPO,
    RNG,
    SHOT,
    SONG,
    SOUND_EVENTS,
    SPLIT,
    SPLIT_SIZE,
    STREAK,
    TIMER,
    UNLOCK_TIMER,
    UNLOCKED,
)
from retrospeedlab.games.hushbeat.rooms import begin_play, enter_room, restart_room
from retrospeedlab.games.hushbeat.stage import in_endless, opening_tempo, song_for
from retrospeedlab.games.hushbeat.thief import update_thief
from retrospeedlab.games.hushbeat.tuning import INTRO_FRAMES, SCREEN_WIDTH, TIMER_LIMIT, TITLE_TEMPO, WIN_HOLD_FRAMES
from retrospeedlab.games.hushbeat.world_map import TITLE_SONG
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple

TITLE_SEED = 0xBEA7
TITLE_CUE = 1
SPLIT_MODES = frozenset({SHIFT, PLAY, CAUGHT})
FIREWORK_EVERY = 12
FIREWORK_HEIGHT = 90
FIREWORK_STEP = 53
HEIST_BYTES = 8
COUNTERS = (BUSTS, CLOSE_CALLS, STREAK, BEST_STREAK, LOOT_TOTAL)


def new_game(ram: bytearray) -> None:
    ram[HEIST] = 0
    for counter in COUNTERS:
        set_word(ram, counter, 0)
    set_triple(ram, TIMER, 0)
    ram[HEIST_LOOT : HEIST_LOOT + HEIST_BYTES] = bytes(HEIST_BYTES)
    ram[HEIST_BUSTS : HEIST_BUSTS + HEIST_BYTES] = bytes(HEIST_BYTES)
    ram[HEIST_SPLITS : HEIST_SPLITS + HEIST_BYTES * SPLIT_SIZE] = bytes(HEIST_BYTES * SPLIT_SIZE)


def roll(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def begin_intro(ram: bytearray) -> None:
    ram[MODE], ram[MODE_TIMER] = INTRO, INTRO_FRAMES
    signal(ram, HUSH)


def begin_heist(ram: bytearray) -> None:
    ram[PENDING_TEMPO] = opening_tempo(ram)
    set_triple(ram, SPLIT, 0)
    enter_room(ram, 0)
    ram[SONG] = song_for(ram)
    reset_clock(ram)


def start_title(ram: bytearray) -> None:
    ram[MODE], ram[MODE_TIMER] = TITLE, TITLE_CUE + 1
    ram[PENDING_TEMPO], ram[SONG] = TITLE_TEMPO, TITLE_SONG


def title(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] == TITLE_CUE:
        reset_clock(ram)
    tick(ram)
    if pressed & BEGIN:
        new_game(ram)
        roll(ram, STORY, story.INTRO)
        signal(ram, HUSH)
    elif ram[UNLOCKED] and pressed & ENDLESS_BUTTON:
        open_endless(ram)
        new_game(ram)
        begin_intro(ram)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        begin_intro(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        begin_heist(ram)


def shift(ram: bytearray, held: int, pressed: int) -> None:
    if tick(ram) and not ram[BAR_BEAT]:
        begin_play(ram)


def caught(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        if struck_out(ram):
            end_endless(ram)
            return
        restart_room(ram)


def clear(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        if in_endless(ram):
            next_endless_level(ram)
        else:
            ram[HEIST] += 1
        begin_intro(ram)


def finale(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % FIREWORK_EVERY == 0:
        step = ram[MODE_TIMER] // FIREWORK_EVERY
        center = (24 + step * FIREWORK_STEP % (SCREEN_WIDTH - 48), 40 + step * 37 % FIREWORK_HEIGHT)
        burst(ram, center, CONFETTI, 14, 12)
        burst(ram, center, SPARK, 6, 8)
    if not ram[MODE_TIMER]:
        roll(ram, OUTRO, story.OUTRO)


def ending(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.OUTRO):
        ram[MODE], ram[MODE_TIMER] = WIN, WIN_HOLD_FRAMES


def finished(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER] and pressed & START:
        ram[UNLOCKED] = 1
        start_title(ram)


def endless_over(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER] and pressed & START:
        close_endless(ram)
        start_title(ram)


HANDLERS: dict[int, Callable[[bytearray, int, int], None]] = {
    TITLE: title,
    STORY: telling,
    INTRO: intro,
    SHIFT: shift,
    PLAY: update_thief,
    CAUGHT: caught,
    CLEAR: clear,
    FINALE: finale,
    OUTRO: ending,
    WIN: finished,
    OVER: endless_over,
}


def power_on(ram: bytearray, unlocked: bool) -> None:
    ram[:] = bytes(len(ram))
    set_word(ram, RNG, TITLE_SEED)
    ram[UNLOCKED] = int(unlocked)
    start_title(ram)


def count_down(ram: bytearray) -> None:
    for address in (MODE_TIMER, MOVE_TIMER, GRADE_TIMER, UNLOCK_TIMER, FLASH):
        ram[address] = max(0, ram[address] - 1)


def advance(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, SOUND_EVENTS, 0)
    ram[FRAME] = (ram[FRAME] + 1) & 0xFF
    mode = ram[MODE]
    count_down(ram)
    if mode in TIMED:
        set_triple(ram, TIMER, min(TIMER_LIMIT, triple(ram, TIMER) + 1))
    if mode in SPLIT_MODES:
        set_triple(ram, SPLIT, min(TIMER_LIMIT, triple(ram, SPLIT) + 1))
    if mode in WORLD:
        tick_effects(ram)
    HANDLERS[mode](ram, held, pressed)
