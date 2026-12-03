import pyxel

from retrospeedlab.games.shared.ram import Memory, word
from retrospeedlab.games.sluicewell import layout as at
from retrospeedlab.games.sluicewell.codes import (
    DOUBLE,
    FANFARE,
    INTRO,
    JAMMED,
    LAND,
    MUSIC,
    PLUNGE,
    QUOTA,
    ROW,
    SHIFT,
    SLUICE,
    SPLASH,
    SURGE,
    TITLE,
    TURN,
)
from retrospeedlab.games.sluicewell.songs import EFFECTS, SONGS, VICTORY
from retrospeedlab.games.sluicewell.stage import cleared, in_endless

EFFECT_CHANNEL = 3
VOICES = 3
SONG_BASE = 16
VICTORY_BASE = SONG_BASE + len(SONGS) * VOICES
TITLE_SONG = 0
LOCK_SONGS = len(SONGS) - 1
EFFECT_SLOTS = {
    TURN: 0,
    SHIFT: 1,
    LAND: 2,
    SPLASH: 3,
    ROW: 4,
    DOUBLE: 5,
    SLUICE: 6,
    JAMMED: 7,
    SURGE: 8,
    PLUNGE: 9,
    QUOTA: 10,
}
PRIORITY = (JAMMED, QUOTA, SLUICE, DOUBLE, ROW, SURGE, SPLASH, LAND, PLUNGE, TURN, SHIFT)
SILENCING = JAMMED | QUOTA | FANFARE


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


def lock_song(ram: Memory) -> int:
    index = cleared(ram) % LOCK_SONGS if in_endless(ram) else min(ram[at.LOCK], LOCK_SONGS - 1)
    return index + 1


def play_victory() -> None:
    for channel in range(VOICES):
        pyxel.play(channel, VICTORY_BASE + channel)


def change_music(ram: Memory) -> None:
    mode = ram[at.MODE]
    if mode == TITLE:
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode == INTRO:
        pyxel.playm(lock_song(ram), loop=True)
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
