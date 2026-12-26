import pyxel

from retrospeedlab.games.deepset import layout as at
from retrospeedlab.games.deepset import story
from retrospeedlab.games.deepset.codes import (
    BOSS_HIT,
    BOSS_RISE,
    CHIME,
    CLEAR,
    DIE,
    ENCASE,
    ENDED,
    FINALE,
    HURT,
    INTRO,
    JINGLE,
    JUMP,
    LAND,
    MUSIC,
    OUTRO,
    PAVE,
    SHOOT,
    SMASH,
    SPIT,
    SPLAT,
    STOMP,
    STORY,
    TITLE,
    WIN,
)
from retrospeedlab.games.deepset.prologue import INTRO as INTRO_SCENES
from retrospeedlab.games.deepset.songs import EFFECTS, HOMECOMING_FANFARE, SONGS, VICTORY
from retrospeedlab.games.shared.cutscene import opens
from retrospeedlab.games.shared.ram import word

EFFECT_CHANNEL = 3
VOICES = 3
SONG_BASE = 16
VICTORY_BASE = SONG_BASE + len(SONGS) * VOICES
FIRST_CUE = {STORY: VICTORY_BASE + VOICES, OUTRO: VICTORY_BASE + VOICES + len(INTRO_SCENES.shots)}
FANFARE_BASE = FIRST_CUE[OUTRO] + len(story.OUTRO.shots)
TITLE_SONG = 0
EFFECT_SLOTS = {
    JUMP: 0,
    SHOOT: 1,
    PAVE: 2,
    SPLAT: 3,
    STOMP: 4,
    ENCASE: 5,
    HURT: 6,
    DIE: 7,
    LAND: 8,
    SMASH: 9,
    CHIME: 10,
    SPIT: 11,
    BOSS_HIT: 12,
    BOSS_RISE: 13,
}
JINGLE_SLOT = 14
PRIORITY = (DIE, HURT, BOSS_HIT, PAVE, ENCASE, STOMP, SMASH, CHIME, BOSS_RISE, SPIT, SHOOT, SPLAT, JUMP, LAND)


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
    for offset, code in enumerate(HOMECOMING_FANFARE):
        pyxel.sounds[FANFARE_BASE + offset].mml(code)


def play_cue(ram: bytes) -> None:
    mode = ram[at.MODE]
    if mode not in story.CUTSCENES or not opens(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER]):
        return
    pyxel.play(EFFECT_CHANNEL, FIRST_CUE[mode] + ram[at.SHOT])
    if story.CUTSCENES[mode].shots[ram[at.SHOT]] == story.HOMECOMING:
        for channel in range(VOICES):
            pyxel.play(channel, FANFARE_BASE + channel)


def change_music(ram: bytes) -> None:
    mode = ram[at.MODE]
    if mode == TITLE:
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode == INTRO:
        pyxel.playm(ram[at.DEPTH] + 1, loop=True)
    elif mode == WIN:
        for channel in range(VOICES):
            pyxel.play(channel, VICTORY_BASE + channel)
    elif mode == CLEAR:
        pyxel.stop()
        pyxel.play(EFFECT_CHANNEL, JINGLE_SLOT)
    elif mode in (FINALE, ENDED):
        pyxel.stop()


def play_sound(ram: bytes) -> None:
    events = word(ram, at.SOUND_EVENTS)
    if events & MUSIC:
        change_music(ram)
    play_cue(ram)
    if events & JINGLE:
        pyxel.stop()
        pyxel.play(EFFECT_CHANNEL, JINGLE_SLOT)
        return
    for event in PRIORITY:
        if events & event:
            pyxel.play(EFFECT_CHANNEL, EFFECT_SLOTS[event])
            return
