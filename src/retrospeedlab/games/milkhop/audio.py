import pyxel

from retrospeedlab.games.milkhop import layout as at
from retrospeedlab.games.milkhop.codes import (
    BELL,
    BUMP,
    DELIVERED,
    DISTRICT_DONE,
    FANFARE,
    HOP,
    INTRO,
    LONG_HOP,
    MUSIC,
    SPILLED,
    SPLASH,
    SQUASH,
    TITLE,
    WINDUP,
)
from retrospeedlab.games.milkhop.songs import EFFECTS, SONGS, VICTORY
from retrospeedlab.games.milkhop.stage import district_index, in_endless
from retrospeedlab.games.shared.ram import Memory, word

EFFECT_CHANNEL = 3
VOICES = 3
SONG_BASE = 16
VICTORY_BASE = SONG_BASE + len(SONGS) * VOICES
TITLE_SONG = 0
DISTRICT_SONGS = len(SONGS) - 1
EFFECT_ORDER = (HOP, LONG_HOP, WINDUP, DELIVERED, SQUASH, SPLASH, BUMP, DISTRICT_DONE, SPILLED, BELL)
EFFECT_SLOTS = {event: slot for slot, event in enumerate(EFFECT_ORDER)}
PRIORITY = (SPILLED, DISTRICT_DONE, SQUASH, SPLASH, DELIVERED, BELL, LONG_HOP, WINDUP, HOP, BUMP)
SILENCING = SPILLED | FANFARE


def load_sounds() -> None:
    for slot, code in enumerate(EFFECTS):
        pyxel.sounds[slot].mml(code)
    for number, voices in enumerate(SONGS):
        first = SONG_BASE + number * VOICES
        for offset, code in enumerate(voices):
            pyxel.sounds[first + offset].mml(code)
        pyxel.musics[number].set(*([first + offset] for offset in range(VOICES)))
    for offset, code in enumerate(VICTORY):
        pyxel.sounds[VICTORY_BASE + offset].mml(code)


def district_song(ram: Memory) -> int:
    return DISTRICT_SONGS if in_endless(ram) else 1 + district_index(ram)


def play_victory() -> None:
    for channel in range(VOICES):
        pyxel.play(channel, VICTORY_BASE + channel)


def change_music(ram: Memory) -> None:
    mode = ram[at.MODE]
    if mode == TITLE:
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode == INTRO:
        pyxel.playm(district_song(ram), loop=True)
    else:
        pyxel.stop()


def play_sound(ram: bytes) -> None:
    events = word(ram, at.SOUND_EVENTS)
    if events & SILENCING:
        pyxel.stop()
    if events & FANFARE:
        play_victory()
    if events & MUSIC:
        change_music(ram)
    for event in PRIORITY:
        if events & event:
            pyxel.play(EFFECT_CHANNEL, EFFECT_SLOTS[event])
            return
