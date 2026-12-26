import pyxel

from retrospeedlab.games.duskstep import layout as at
from retrospeedlab.games.duskstep import story
from retrospeedlab.games.duskstep.codes import (
    BLOCKED,
    CHECKPOINT,
    DROPPED,
    FALL,
    FANFARE,
    FLIT,
    INTRO,
    JUMP,
    LAND,
    MUSIC,
    OUTRO,
    ROUTE_DONE,
    SPIKE,
    STORY,
    STUMBLE,
    SWAP,
    TITLE,
    TOP_SPEED,
)
from retrospeedlab.games.duskstep.songs import EFFECTS, MOTIF, OUTRO_FANFARE, SONG_BACK_TUNE, SONGS, VICTORY
from retrospeedlab.games.duskstep.stage import in_endless, route_index
from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import Memory, word

EFFECT_CHANNEL = 3
VOICES = 3
SONG_BASE = 16
VICTORY_BASE = SONG_BASE + len(SONGS) * VOICES
TITLE_SONG = 0
ENDLESS_SONG = len(SONGS) - 1
EFFECT_ORDER = (JUMP, LAND, SWAP, BLOCKED, STUMBLE, FALL, SPIKE, CHECKPOINT, ROUTE_DONE, DROPPED, TOP_SPEED, FLIT)
EFFECT_SLOTS = {event: slot for slot, event in enumerate(EFFECT_ORDER)}
PRIORITY = (DROPPED, ROUTE_DONE, SPIKE, FALL, STUMBLE, CHECKPOINT, TOP_SPEED, FLIT, BLOCKED, SWAP, JUMP, LAND)
SILENCING = DROPPED | FANFARE
FIRST_CUE = {STORY: VICTORY_BASE + VOICES, OUTRO: VICTORY_BASE + VOICES + len(story.INTRO.shots)}
MOTIF_SOUND = FIRST_CUE[OUTRO] + len(story.OUTRO.shots)
FANFARE_SOUND = MOTIF_SOUND + len(MOTIF) + 1
SONG_BACK_SOUND = MOTIF_SOUND + len(MOTIF)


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
    for offset, code in enumerate((*MOTIF, SONG_BACK_TUNE, *OUTRO_FANFARE)):
        pyxel.sounds[MOTIF_SOUND + offset].mml(code)


def route_song(ram: Memory) -> int:
    return ENDLESS_SONG if in_endless(ram) else 1 + route_index(ram)


def play_victory() -> None:
    for channel in range(VOICES):
        pyxel.play(channel, VICTORY_BASE + channel)


def change_music(ram: Memory) -> None:
    mode = ram[at.MODE]
    if mode == TITLE:
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode == INTRO:
        pyxel.playm(route_song(ram), loop=True)
    else:
        pyxel.stop()


# Vesper's song is the title motif; the magpie answers it, learns it and sings it back.
def score(shot: Shot) -> None:
    if shot == story.SINGING:
        for channel in range(len(MOTIF)):
            pyxel.play(channel, MOTIF_SOUND + channel)
    elif shot == story.THEFT:
        pyxel.playm(TITLE_SONG, loop=True)
    elif shot == story.SONG_BACK:
        pyxel.play(0, SONG_BACK_SOUND)
    elif shot == story.HOMECOMING:
        for channel in range(len(OUTRO_FANFARE)):
            pyxel.play(channel, FANFARE_SOUND + channel)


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
