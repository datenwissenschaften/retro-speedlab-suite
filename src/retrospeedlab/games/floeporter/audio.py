import pyxel

from retrospeedlab.games.floeporter import layout as at
from retrospeedlab.games.floeporter import story
from retrospeedlab.games.floeporter.codes import (
    BUMP,
    CRACK,
    DOCKED,
    FANFARE,
    FLOE_DONE,
    INTRO,
    MELTED,
    MUSIC,
    OUTRO,
    RESTART,
    ROOM_DONE,
    SLIDE,
    STEP,
    STORY,
    TICK,
    TITLE,
    UNDO,
)
from retrospeedlab.games.floeporter.epilogue import HOMECOMING, SONG
from retrospeedlab.games.floeporter.songs import EFFECTS, FIDDLE, REPRISE, SONGS, VICTORY
from retrospeedlab.games.floeporter.stage import cleared, floe_index, in_endless
from retrospeedlab.games.floeporter.tuning import ROOMS_PER_FLOE
from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import Memory, word

EFFECT_CHANNEL = 3
VOICES = 3
SONG_BASE = 16
VICTORY_BASE = SONG_BASE + len(SONGS) * VOICES
FIRST_CUE = {STORY: VICTORY_BASE + VOICES, OUTRO: VICTORY_BASE + VOICES + len(story.INTRO.shots)}
FIDDLE_SOUND = FIRST_CUE[OUTRO] + len(story.OUTRO.shots)
REPRISE_SOUND = FIDDLE_SOUND + 1
TITLE_SONG = 0
FLOE_SONGS = len(SONGS) - 2
EFFECT_ORDER = (STEP, SLIDE, DOCKED, CRACK, BUMP, UNDO, RESTART, ROOM_DONE, FLOE_DONE, MELTED, TICK)
EFFECT_SLOTS = {event: slot for slot, event in enumerate(EFFECT_ORDER)}
PRIORITY = (MELTED, FLOE_DONE, ROOM_DONE, CRACK, DOCKED, RESTART, UNDO, SLIDE, BUMP, TICK, STEP)
SILENCING = MELTED | FANFARE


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
    pyxel.sounds[FIDDLE_SOUND].mml(FIDDLE)
    for offset, code in enumerate(REPRISE):
        pyxel.sounds[REPRISE_SOUND + offset].mml(code)


def floe_song(ram: Memory) -> int:
    if in_endless(ram):
        return 1 + cleared(ram) // ROOMS_PER_FLOE % FLOE_SONGS
    return 1 + floe_index(ram)


def play_victory() -> None:
    for channel in range(VOICES):
        pyxel.play(channel, VICTORY_BASE + channel)


def change_music(ram: Memory) -> None:
    mode = ram[at.MODE]
    if mode == TITLE:
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode == INTRO:
        pyxel.playm(floe_song(ram), loop=True)
    else:
        pyxel.stop()


def score(shot: Shot) -> None:
    if shot == SONG:
        pyxel.play(0, FIDDLE_SOUND)
    elif shot == HOMECOMING:
        for channel in range(VOICES):
            pyxel.play(channel, REPRISE_SOUND + channel)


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
