import pyxel

from retrospeedlab.games.quilt_night.codes import (
    BIG_SEW,
    CAUGHT,
    DONE,
    DUST,
    EMPTY,
    FANFARE,
    FRAY,
    HURT,
    INTRO,
    MUSIC,
    NOTHING_SEWN,
    OVER,
    REEL,
    SEW,
    TICK,
    TITLE,
    UNRAVEL,
    WIN,
    YANK,
)
from retrospeedlab.games.quilt_night.layout import MODE, SOUND_EVENTS
from retrospeedlab.games.quilt_night.songs import DAWN, DUSK, EFFECTS, SONGS, TITLE_SONG
from retrospeedlab.games.quilt_night.stage import current_quilt
from retrospeedlab.games.shared.ram import Memory, word

EFFECT_CHANNEL = 3
VOICES = 3
SONG_BASE = 16
DAWN_BASE = SONG_BASE + len(SONGS) * VOICES
DUSK_SLOT = DAWN_BASE + VOICES
EFFECT_ORDER = (TICK, SEW, BIG_SEW, CAUGHT, HURT, YANK, FRAY, EMPTY, REEL, DONE, DUST, NOTHING_SEWN)
EFFECT_SLOTS = {event: slot for slot, event in enumerate(EFFECT_ORDER)}
PRIORITY = (HURT, DONE, BIG_SEW, CAUGHT, SEW, NOTHING_SEWN, YANK, EMPTY, DUST, REEL, FRAY, TICK)
TITLE_MODES = frozenset({TITLE, WIN})
SAD_MODES = frozenset({UNRAVEL, OVER})


def load_sounds() -> None:
    if len(EFFECTS) != len(EFFECT_ORDER):
        raise ValueError("Every sound event needs exactly one effect")
    for slot, code in enumerate(EFFECTS):
        pyxel.sounds[slot].mml(code)
    for number, parts in enumerate(SONGS):
        first = SONG_BASE + number * VOICES
        for offset, code in enumerate(parts):
            pyxel.sounds[first + offset].mml(code)
        pyxel.musics[number].set(*([first + offset] for offset in range(VOICES)))
    for offset, code in enumerate(DAWN):
        pyxel.sounds[DAWN_BASE + offset].mml(code)
    pyxel.sounds[DUSK_SLOT].mml(DUSK)


def change_music(ram: Memory) -> None:
    mode = ram[MODE]
    pyxel.stop()
    if mode in TITLE_MODES:
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode == INTRO:
        pyxel.playm(1 + current_quilt(ram).pattern, loop=True)
    elif mode in SAD_MODES:
        pyxel.play(EFFECT_CHANNEL, DUSK_SLOT)


def play_dawn() -> None:
    pyxel.stop()
    for channel in range(VOICES):
        pyxel.play(channel, DAWN_BASE + channel)


def play_sound(ram: bytes) -> None:
    events = word(ram, SOUND_EVENTS)
    if events & MUSIC:
        change_music(ram)
    if events & FANFARE:
        play_dawn()
    for event in PRIORITY:
        if events & event:
            pyxel.play(EFFECT_CHANNEL, EFFECT_SLOTS[event])
            return
