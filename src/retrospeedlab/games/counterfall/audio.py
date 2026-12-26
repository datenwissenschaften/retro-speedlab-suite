import pyxel

from retrospeedlab.games.counterfall import layout as at
from retrospeedlab.games.counterfall import story
from retrospeedlab.games.counterfall.codes import (
    BELL,
    BLAST,
    BOSS_HIT,
    BOSS_ROAR,
    CLEAR,
    DIE,
    FINALE,
    FLIP_DOWN,
    FLIP_UP,
    GATE_OPENS,
    INTRO,
    JINGLE,
    LAND,
    MUSIC,
    OUTRO,
    OVER,
    PLATE_CLICK,
    SHATTER,
    SLAM,
    SPIT,
    STORY,
    TITLE,
    WIN,
)
from retrospeedlab.games.counterfall.epilogue import HOMECOMING, SINGING
from retrospeedlab.games.counterfall.songs import CHIMES, EFFECTS, FANFARE, SONGS, VICTORY
from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import word

EFFECT_CHANNEL = 3
VOICES = 3
SONG_BASE = 16
VICTORY_BASE = SONG_BASE + len(SONGS) * VOICES
TITLE_SONG, BOSS_SONG = 0, len(SONGS) - 1
EFFECT_SLOTS = {
    FLIP_UP: 0,
    FLIP_DOWN: 1,
    LAND: 2,
    DIE: 3,
    BELL: 4,
    SLAM: 5,
    SHATTER: 6,
    GATE_OPENS: 7,
    PLATE_CLICK: 8,
    BOSS_HIT: 9,
    BOSS_ROAR: 10,
    BLAST: 11,
    SPIT: 13,
}
JINGLE_SLOT = 12
FIRST_CUE = {STORY: VICTORY_BASE + VOICES, OUTRO: VICTORY_BASE + VOICES + len(story.INTRO.shots)}
CHIMES_SLOT = FIRST_CUE[OUTRO] + len(story.OUTRO.shots)
FANFARE_BASE = CHIMES_SLOT + 1
PRIORITY = (
    DIE,
    BOSS_HIT,
    GATE_OPENS,
    BLAST,
    SHATTER,
    SLAM,
    SPIT,
    BELL,
    PLATE_CLICK,
    BOSS_ROAR,
    FLIP_UP,
    FLIP_DOWN,
    LAND,
)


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
    pyxel.sounds[CHIMES_SLOT].mml(CHIMES)
    for offset, code in enumerate(FANFARE):
        pyxel.sounds[FANFARE_BASE + offset].mml(code)


def change_music(ram: bytes) -> None:
    mode = ram[at.MODE]
    if mode == TITLE:
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode == INTRO:
        pyxel.playm(ram[at.AREA] + 1, loop=True)
    elif mode == WIN:
        for channel in range(VOICES):
            pyxel.play(channel, VICTORY_BASE + channel)
    elif mode == CLEAR:
        pyxel.stop()
        pyxel.play(EFFECT_CHANNEL, JINGLE_SLOT)
    elif mode in (FINALE, OUTRO, OVER):
        pyxel.stop()


def score(shot: Shot) -> None:
    if shot == SINGING:
        pyxel.play(0, CHIMES_SLOT)
    elif shot == HOMECOMING:
        for channel in range(VOICES):
            pyxel.play(channel, FANFARE_BASE + channel)


def play_sound(ram: bytes) -> None:
    events = word(ram, at.SOUND_EVENTS)
    if events & MUSIC:
        change_music(ram)
    mode = ram[at.MODE]
    if mode in story.CUTSCENES and opens(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER]):
        pyxel.play(EFFECT_CHANNEL, FIRST_CUE[mode] + ram[at.SHOT])
        score(story.CUTSCENES[mode].shots[ram[at.SHOT]])
    if events & BOSS_ROAR:
        pyxel.playm(BOSS_SONG, loop=True)
    if events & JINGLE:
        return
    for event in PRIORITY:
        if events & event:
            pyxel.play(EFFECT_CHANNEL, EFFECT_SLOTS[event])
            return
