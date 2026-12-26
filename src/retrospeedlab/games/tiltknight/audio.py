import pyxel

from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import Memory, word
from retrospeedlab.games.tiltknight import codes, story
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
from retrospeedlab.games.tiltknight.epilogue import HOMECOMING, SERENADE
from retrospeedlab.games.tiltknight.songs import EFFECTS, LULLABY, OUTRO_FANFARE, SONGS, VICTORY
from retrospeedlab.games.tiltknight.stage import cleared, floor_index, in_endless

EFFECT_CHANNEL = 3
VOICES = 3
SONG_BASE = 16
VICTORY_BASE = SONG_BASE + len(SONGS) * VOICES
FIRST_CUE = {codes.STORY: VICTORY_BASE + VOICES, codes.OUTRO: VICTORY_BASE + VOICES + len(story.INTRO.shots)}
LULLABY_SOUND = FIRST_CUE[codes.OUTRO] + len(story.OUTRO.shots)
FANFARE_BASE = LULLABY_SOUND + 1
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
    for mode, cutscene in story.CUTSCENES.items():
        for offset, shot in enumerate(cutscene.shots):
            pyxel.sounds[FIRST_CUE[mode] + offset].mml(shot.cue)
    pyxel.sounds[LULLABY_SOUND].mml(LULLABY)
    for offset, code in enumerate(OUTRO_FANFARE):
        pyxel.sounds[FANFARE_BASE + offset].mml(code)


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


def score(shot: Shot) -> None:
    if shot == SERENADE:
        pyxel.play(0, LULLABY_SOUND)
    elif shot == HOMECOMING:
        for channel in range(VOICES):
            pyxel.play(channel, FANFARE_BASE + channel)


def play_sound(ram: bytes) -> None:
    events = word(ram, at.SOUND_EVENTS)
    if events & SILENCING:
        pyxel.stop()
    if events & FANFARE:
        play_victory()
    if events & MUSIC:
        change_music(ram)
    mode = ram[at.MODE]
    if mode in story.CUTSCENES and opens(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER]):
        pyxel.play(EFFECT_CHANNEL, FIRST_CUE[mode] + ram[at.SHOT])
        score(story.CUTSCENES[mode].shots[ram[at.SHOT]])
    for event in PRIORITY:
        if events & event:
            pyxel.play(EFFECT_CHANNEL, EFFECT_SLOTS[event])
            return
