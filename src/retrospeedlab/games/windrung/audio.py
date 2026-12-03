import pyxel

from retrospeedlab.games.shared.ram import Memory, word
from retrospeedlab.games.windrung import layout as at
from retrospeedlab.games.windrung.codes import (
    BUMP,
    BURNER,
    DELIVER,
    FANFARE,
    GROUNDED,
    GUST,
    INTRO,
    JETSTREAM,
    LIFE_UP,
    MUSIC,
    POP,
    THUNDER,
    TITLE,
    VENT,
)
from retrospeedlab.games.windrung.songs import EFFECTS, SONGS, VICTORY
from retrospeedlab.games.windrung.stage import at_storm_eye, sky_index

EFFECT_CHANNEL = 3
VOICES = 3
SONG_BASE = 16
VICTORY_BASE = SONG_BASE + len(SONGS) * VOICES
TITLE_TRACK = 0
EYE_TRACK = len(SONGS) - 1
EFFECT_ORDER = (BURNER, VENT, BUMP, POP, DELIVER, GUST, THUNDER, LIFE_UP, GROUNDED, JETSTREAM)
EFFECT_SLOTS = {event: slot for slot, event in enumerate(EFFECT_ORDER)}
PRIORITY = (GROUNDED, POP, DELIVER, LIFE_UP, THUNDER, GUST, JETSTREAM, BUMP, BURNER, VENT)
SILENCING = GROUNDED | FANFARE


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


def sky_song(ram: Memory) -> int:
    return EYE_TRACK if at_storm_eye(ram) else 1 + sky_index(ram)


def play_victory() -> None:
    for channel in range(VOICES):
        pyxel.play(channel, VICTORY_BASE + channel)


def change_music(ram: Memory) -> None:
    mode = ram[at.MODE]
    if mode == TITLE:
        pyxel.playm(TITLE_TRACK, loop=True)
    elif mode == INTRO:
        pyxel.playm(sky_song(ram), loop=True)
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
