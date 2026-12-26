import pyxel

from retrospeedlab.games.caromfist import layout as at
from retrospeedlab.games.caromfist import story
from retrospeedlab.games.caromfist.chippy import FEAST
from retrospeedlab.games.caromfist.codes import (
    BOSS_HIT,
    CAROM,
    CHARGE,
    FANFARE,
    FELL,
    GO,
    HIT,
    INTRO,
    JAB,
    JUMP,
    KNOCKOUT,
    LOCKED,
    MUNCH,
    MUSIC,
    OUTRO,
    PLAY,
    SMASH,
    STORY,
    TITLE,
    UPPER,
    WHIFF,
)
from retrospeedlab.games.caromfist.epilogue import HOMECOMING
from retrospeedlab.games.caromfist.songs import ACCORDION, EFFECTS, HOMECOMING_FANFARE, SONGS, VICTORY
from retrospeedlab.games.caromfist.stage import at_boss, theme
from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import Memory, word

EFFECT_CHANNEL = 3
VOICES = 3
SONG_BASE = 16
VICTORY_BASE = SONG_BASE + len(SONGS) * VOICES
FIRST_CUE = {STORY: VICTORY_BASE + VOICES, OUTRO: VICTORY_BASE + VOICES + len(story.INTRO.shots)}
ACCORDION_SOUND = FIRST_CUE[OUTRO] + len(story.OUTRO.shots)
FANFARE_BASE = ACCORDION_SOUND + 1
TITLE_SONG = 0
BOSS_SONG = len(SONGS) - 1
EFFECT_ORDER = (JAB, UPPER, CAROM, KNOCKOUT, HIT, JUMP, LOCKED, GO, CHARGE, FELL, SMASH, MUNCH, BOSS_HIT, WHIFF)
EFFECT_SLOTS = {event: slot for slot, event in enumerate(EFFECT_ORDER)}
PRIORITY = (FELL, HIT, KNOCKOUT, BOSS_HIT, CAROM, SMASH, CHARGE, UPPER, JAB, LOCKED, GO, MUNCH, JUMP, WHIFF)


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
    pyxel.sounds[ACCORDION_SOUND].mml(ACCORDION)
    for offset, code in enumerate(HOMECOMING_FANFARE):
        pyxel.sounds[FANFARE_BASE + offset].mml(code)


def play_victory() -> None:
    for channel in range(VOICES):
        pyxel.play(channel, VICTORY_BASE + channel)


def change_music(ram: Memory) -> None:
    mode = ram[at.MODE]
    if mode == TITLE:
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode == INTRO:
        pyxel.playm(1 + theme(ram), loop=True)
    elif mode == PLAY and at_boss(ram):
        pyxel.playm(BOSS_SONG, loop=True)
    else:
        pyxel.stop()


def score(shot: Shot) -> None:
    if shot == FEAST:
        pyxel.play(0, ACCORDION_SOUND)
    elif shot == HOMECOMING:
        for channel in range(VOICES):
            pyxel.play(channel, FANFARE_BASE + channel)


def play_sound(ram: bytes) -> None:
    events = word(ram, at.SOUND_EVENTS)
    if events & FANFARE:
        pyxel.stop()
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
