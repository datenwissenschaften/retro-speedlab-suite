import pyxel

from retrospeedlab.games.shared.ram import Memory, word
from retrospeedlab.games.tiltknight import layout as at
from retrospeedlab.games.tiltknight.codes import (
    BELL_HIT,
    BUMP,
    CHARGE,
    FANFARE,
    FELL,
    FLIP,
    INTRO,
    KICK,
    KNOCK,
    LIFTED,
    LIGHT,
    MUSIC,
    NUDGED,
    OPENED,
    PLUNGE,
    PLUNGED,
    TILTED,
    TITLE,
)
from retrospeedlab.games.tiltknight.songs import EFFECTS, SONGS, VICTORY
from retrospeedlab.games.tiltknight.stage import cleared, floor_index, in_endless

EFFECT_CHANNEL = 3
VOICES = 3
SONG_BASE = 16
VICTORY_BASE = SONG_BASE + len(SONGS) * VOICES
TITLE_SONG = 0
FLOOR_SONGS = len(SONGS) - 1
EFFECT_ORDER = (BUMP, KICK, LIGHT, FLIP, KNOCK, PLUNGED, NUDGED, TILTED, OPENED, LIFTED, FELL, BELL_HIT, CHARGE)
EFFECT_SLOTS = {event: slot for slot, event in enumerate(EFFECT_ORDER)}
PRIORITY = (FELL, TILTED, LIFTED, OPENED, BELL_HIT, LIGHT, PLUNGED, NUDGED, BUMP, KICK, FLIP, KNOCK, CHARGE)
SILENCING = FELL | FANFARE
FLOOR_MODES = (INTRO, PLUNGE)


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


def floor_song(ram: Memory) -> int:
    if in_endless(ram):
        return 1 + cleared(ram) % (FLOOR_SONGS - 1)
    return 1 + floor_index(ram)


def play_victory() -> None:
    for channel in range(VOICES):
        pyxel.play(channel, VICTORY_BASE + channel)


def change_music(ram: Memory) -> None:
    mode = ram[at.MODE]
    if mode == TITLE:
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode in FLOOR_MODES:
        pyxel.playm(floor_song(ram), loop=True)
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
