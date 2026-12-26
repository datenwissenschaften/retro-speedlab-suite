import pyxel

from retrospeedlab.games.keytooth import layout as at
from retrospeedlab.games.keytooth import story
from retrospeedlab.games.keytooth.codes import (
    BARS,
    BITE,
    BOSS_HIT,
    BREAK,
    CHOMP,
    CLEAR,
    DASH,
    DEFEAT,
    DENY,
    GUARD,
    HURT,
    INTRO,
    KILL,
    MUSIC,
    OUTRO,
    OVER,
    PICKUP,
    PIN,
    RELIC,
    SNAP,
    STORY,
    TITLE,
    WIN,
)
from retrospeedlab.games.keytooth.epilogue import HOMECOMING, JINGLE
from retrospeedlab.games.keytooth.songs import EFFECTS, FANFARE, KEY_RING, SONGS
from retrospeedlab.games.keytooth.stage import floor_plan
from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import word

EFFECT_CHANNEL = 3
MUSIC_CHANNELS = (0, 1, 2)
SONG_BASE = len(EFFECTS)
VOICES = 3
FIRST_CUE = {STORY: SONG_BASE + len(SONGS) * VOICES}
FIRST_CUE[OUTRO] = FIRST_CUE[STORY] + len(story.INTRO.shots)
KEY_RING_SOUND = FIRST_CUE[OUTRO] + len(story.OUTRO.shots)
FANFARE_SOUND = KEY_RING_SOUND + 1
TITLE_SONG, VICTORY_SONG = 0, 7
CLEAR_SLOT, OVER_SLOT = 14, 15
PRIORITY = (BREAK, HURT, SNAP, RELIC, BOSS_HIT, KILL, GUARD, BARS, DENY, PICKUP, CHOMP, DASH, BITE, PIN)
EFFECT_SLOTS = {
    BITE: 0,
    CHOMP: 1,
    KILL: 2,
    DASH: 3,
    HURT: 4,
    SNAP: 5,
    DENY: 6,
    PICKUP: 7,
    RELIC: 8,
    PIN: 9,
    BARS: 10,
    BOSS_HIT: 11,
    GUARD: 12,
    BREAK: 13,
}


def load_sounds() -> None:
    for slot, code in enumerate(EFFECTS):
        pyxel.sounds[slot].mml(code)
    for number, voices in enumerate(SONGS):
        first = SONG_BASE + number * VOICES
        for offset, code in enumerate(voices):
            pyxel.sounds[first + offset].mml(code)
        pyxel.musics[number].set(*([first + offset] for offset in range(VOICES)))
    for mode, cutscene in story.CUTSCENES.items():
        for offset, shot in enumerate(cutscene.shots):
            pyxel.sounds[FIRST_CUE[mode] + offset].mml(shot.cue)
    pyxel.sounds[KEY_RING_SOUND].mml(KEY_RING)
    for offset, voice in enumerate(FANFARE):
        pyxel.sounds[FANFARE_SOUND + offset].mml(voice)


def song_for(ram: bytes) -> int:
    return floor_plan(ram).theme + 1


def change_music(ram: bytes) -> None:
    mode = ram[at.MODE]
    if mode == TITLE:
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode == INTRO:
        pyxel.playm(song_for(ram), loop=True)
    elif mode == WIN:
        pyxel.playm(VICTORY_SONG)
    elif mode == OVER:
        pyxel.stop()
        pyxel.play(EFFECT_CHANNEL, OVER_SLOT)
    elif mode in (CLEAR, DEFEAT):
        pyxel.stop()
        pyxel.play(EFFECT_CHANNEL, CLEAR_SLOT)


def score(shot: Shot) -> None:
    if shot == JINGLE:
        pyxel.play(MUSIC_CHANNELS[0], KEY_RING_SOUND)
    elif shot == HOMECOMING:
        for channel in MUSIC_CHANNELS:
            pyxel.play(channel, FANFARE_SOUND + channel)


def play_sound(ram: bytes) -> None:
    events = word(ram, at.SOUND_EVENTS)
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
