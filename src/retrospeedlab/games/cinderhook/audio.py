import pyxel

from retrospeedlab.games.cinderhook import layout as at
from retrospeedlab.games.cinderhook import story
from retrospeedlab.games.cinderhook.codes import (
    BLAST,
    BOSS_HIT,
    BOSS_ROAR,
    BOUNCE,
    CLEAR,
    DIE,
    FINALE,
    FIRE,
    INTRO,
    JINGLE,
    JUMP,
    LAND,
    LATCH,
    LIGHT,
    MUSIC,
    OUTRO,
    OVER,
    RELEASE,
    ROPE_TAUT,
    SNAP,
    SPOOL,
    STORY,
    TITLE,
    WHIFF,
    WIN,
)
from retrospeedlab.games.cinderhook.songs import EFFECTS, HOMECOMING_FANFARE, LATCH_SOUNDS, SONGS, VICTORY, WHISTLE
from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import word

EFFECT_CHANNEL = 3
VOICES = 3
SONG_BASE = 20
VICTORY_BASE = SONG_BASE + len(SONGS) * VOICES
FIRST_CUE = {
    STORY: VICTORY_BASE + VOICES,
    OUTRO: VICTORY_BASE + VOICES + len(story.INTRO.shots),
}
WHISTLE_SOUND = FIRST_CUE[OUTRO] + len(story.OUTRO.shots)
FANFARE_BASE = WHISTLE_SOUND + 1
TITLE_SONG = 0
LATCH_SLOT = 1
EFFECT_SLOTS = {
    FIRE: 0,
    RELEASE: 5,
    SNAP: 6,
    JUMP: 7,
    LAND: 8,
    DIE: 9,
    LIGHT: 10,
    SPOOL: 11,
    WHIFF: 12,
    BOSS_HIT: 13,
    BOSS_ROAR: 14,
    BLAST: 15,
    BOUNCE: 16,
}
JINGLE_SLOT = 17
CRACKLE_SLOT = 18
CRACKLE_EVERY = 8
PRIORITY = (
    DIE,
    BOSS_HIT,
    LIGHT,
    SNAP,
    SPOOL,
    BOSS_ROAR,
    BLAST,
    LATCH,
    BOUNCE,
    JUMP,
    FIRE,
    RELEASE,
    WHIFF,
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
    pyxel.sounds[WHISTLE_SOUND].mml(WHISTLE)
    for offset, code in enumerate(HOMECOMING_FANFARE):
        pyxel.sounds[FANFARE_BASE + offset].mml(code)


def change_music(ram: bytes) -> None:
    mode = ram[at.MODE]
    if mode == TITLE:
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode == INTRO:
        pyxel.playm(ram[at.STAGE] + 1, loop=True)
    elif mode == WIN:
        for channel in range(VOICES):
            pyxel.play(channel, VICTORY_BASE + channel)
    elif mode == CLEAR:
        pyxel.stop()
        pyxel.play(EFFECT_CHANNEL, JINGLE_SLOT)
    elif mode in (FINALE, OVER):
        pyxel.stop()


def effect_slot(ram: bytes, event: int) -> int:
    if event == LATCH:
        return LATCH_SLOT + min(len(LATCH_SOUNDS) - 1, max(0, ram[at.CHAIN] - 1))
    return EFFECT_SLOTS[event]


def score(shot: Shot) -> None:
    if shot == story.MIDNIGHT:
        pyxel.play(0, WHISTLE_SOUND)
    elif shot == story.HOMECOMING:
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
    if events & JINGLE:
        return
    for event in PRIORITY:
        if events & event:
            pyxel.play(EFFECT_CHANNEL, effect_slot(ram, event))
            return
    if ram[at.ROPE] == ROPE_TAUT and ram[at.HANG] % CRACKLE_EVERY == 1:
        pyxel.play(EFFECT_CHANNEL, CRACKLE_SLOT)
