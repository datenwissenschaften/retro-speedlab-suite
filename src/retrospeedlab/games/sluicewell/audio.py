import pyxel

from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import Memory, word
from retrospeedlab.games.sluicewell import codes, story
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
from retrospeedlab.games.sluicewell.epilogue import GATE_OPEN, HOMECOMING, WAITING, WHISTLE
from retrospeedlab.games.sluicewell.songs import EFFECTS, GATE_CHORD, HOMEWARD, KETTLE, SONGS, VICTORY
from retrospeedlab.games.sluicewell.stage import cleared, in_endless

EFFECT_CHANNEL = 3
VOICES = 3
SONG_BASE = 16
VICTORY_BASE = SONG_BASE + len(SONGS) * VOICES
FIRST_CUE = {codes.STORY: VICTORY_BASE + VOICES, codes.OUTRO: VICTORY_BASE + VOICES + len(story.INTRO.shots)}
KETTLE_SOUND = FIRST_CUE[codes.OUTRO] + len(story.OUTRO.shots)
CHORD_BASE = KETTLE_SOUND + 1
HOMECOMING_BASE = CHORD_BASE + VOICES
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
    for base, voices in ((VICTORY_BASE, VICTORY), (CHORD_BASE, GATE_CHORD), (HOMECOMING_BASE, HOMEWARD)):
        for offset, code in enumerate(voices):
            pyxel.sounds[base + offset].mml(code)
    for mode, cutscene in story.CUTSCENES.items():
        for offset, shot in enumerate(cutscene.shots):
            pyxel.sounds[FIRST_CUE[mode] + offset].mml(shot.cue)
    pyxel.sounds[KETTLE_SOUND].mml(KETTLE)


def lock_song(ram: Memory) -> int:
    index = cleared(ram) % LOCK_SONGS if in_endless(ram) else min(ram[at.LOCK], LOCK_SONGS - 1)
    return index + 1


def play_voices(base: int) -> None:
    for channel in range(VOICES):
        pyxel.play(channel, base + channel)


# The win fanfare resolves on a chord as the gate opens, then falls silent until Wren's kettle sings.
def score(shot: Shot) -> None:
    if shot == GATE_OPEN:
        play_voices(CHORD_BASE)
    elif shot == WAITING:
        for channel in range(VOICES):
            pyxel.stop(channel)
    elif shot == WHISTLE:
        pyxel.play(0, KETTLE_SOUND)
    elif shot == HOMECOMING:
        play_voices(HOMECOMING_BASE)


def play_cutscene(ram: Memory) -> None:
    mode = ram[at.MODE]
    if mode in story.CUTSCENES and opens(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER]):
        pyxel.play(EFFECT_CHANNEL, FIRST_CUE[mode] + ram[at.SHOT])
        score(story.CUTSCENES[mode].shots[ram[at.SHOT]])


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
        play_voices(VICTORY_BASE)
    if events & MUSIC:
        change_music(ram)
    play_cutscene(ram)
    for event in PRIORITY:
        if events & event:
            pyxel.play(EFFECT_CHANNEL, EFFECT_SLOTS[event])
            return
