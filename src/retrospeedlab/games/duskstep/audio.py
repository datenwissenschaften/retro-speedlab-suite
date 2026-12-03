import pyxel

from retrospeedlab.games.duskstep import layout as at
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
    ROUTE_DONE,
    SPIKE,
    STUMBLE,
    SWAP,
    TITLE,
    TOP_SPEED,
)
from retrospeedlab.games.duskstep.songs import EFFECTS, SONGS, VICTORY
from retrospeedlab.games.duskstep.stage import in_endless, route_index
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


def play_sound(ram: bytes) -> None:
    events = word(ram, at.SOUND_EVENTS)
    if events & SILENCING:
        pyxel.stop()
    if events & FANFARE:
        play_victory()
    if events & MUSIC:
        change_music(ram)
    for event in PRIORITY:
        if events & event:
            pyxel.play(EFFECT_CHANNEL, EFFECT_SLOTS[event])
            return
