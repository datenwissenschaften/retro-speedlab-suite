import pyxel

from retrospeedlab.games.milkhop import layout as at
from retrospeedlab.games.milkhop import story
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
    OUTRO,
    SPILLED,
    SPLASH,
    SQUASH,
    STORY,
    TITLE,
    WINDUP,
)
from retrospeedlab.games.milkhop.epilogue import CLIMB, HOMECOMING
from retrospeedlab.games.milkhop.epilogue import OUTRO as OUTRO_SCENES
from retrospeedlab.games.milkhop.prologue import INTRO as INTRO_SCENES
from retrospeedlab.games.milkhop.songs import EFFECTS, HOMECOMING_FANFARE, MOTIF, SONGS, VICTORY
from retrospeedlab.games.milkhop.stage import district_index, in_endless
from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import Memory, word

EFFECT_CHANNEL = 3
VOICES = 3
SONG_BASE = 16
VICTORY_BASE = SONG_BASE + len(SONGS) * VOICES
FIRST_CUE = {STORY: VICTORY_BASE + VOICES, OUTRO: VICTORY_BASE + VOICES + len(INTRO_SCENES.shots)}
MOTIF_SOUND = FIRST_CUE[OUTRO] + len(OUTRO_SCENES.shots)
FANFARE_BASE = MOTIF_SOUND + 1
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
    for mode, cutscene in story.CUTSCENES.items():
        for offset, shot in enumerate(cutscene.shots):
            pyxel.sounds[FIRST_CUE[mode] + offset].mml(shot.cue)
    pyxel.sounds[MOTIF_SOUND].mml(MOTIF)
    for offset, code in enumerate(HOMECOMING_FANFARE):
        pyxel.sounds[FANFARE_BASE + offset].mml(code)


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


def score(shot: Shot) -> None:
    if shot == CLIMB:
        pyxel.play(0, MOTIF_SOUND)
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
