import pyxel

from retrospeedlab.games.embercairn import layout as at
from retrospeedlab.games.embercairn.codes import (
    BANK,
    BOSS_CALL,
    BOSS_HIT,
    BREAK,
    BURN,
    CLEAR,
    CURSOR,
    DASH,
    DEFEAT,
    DENY,
    FIZZLE,
    HURT,
    INTRO,
    KILL,
    LEVEL,
    LIGHT,
    MUSIC,
    OUTRO,
    OVER,
    PICKUP,
    TAKE,
    TITLE,
    WIN,
)
from retrospeedlab.games.embercairn.songs import CLEAR_JINGLE, EFFECTS, OVER_JINGLE, SONGS, VICTORY_JINGLE
from retrospeedlab.games.embercairn.stage import night_plan
from retrospeedlab.games.embercairn.story_audio import MUSIC_CHANNELS, load_story_sounds, score
from retrospeedlab.games.shared.ram import word

EFFECT_CHANNEL = 3
VOICES = 3
TITLE_SONG = 0
CLEAR_SLOT, OVER_SLOT, VICTORY_SLOT = len(EFFECTS), len(EFFECTS) + 1, len(EFFECTS) + 2
SONG_BASE = len(EFFECTS) + 3
STORY_BASE = SONG_BASE + len(SONGS) * VOICES
EVENTS = (LIGHT, DENY, DASH, HURT, BURN, KILL, PICKUP, BANK, LEVEL, CURSOR, TAKE, BOSS_HIT, BOSS_CALL, BREAK, FIZZLE)
EFFECT_SLOTS = {event: slot for slot, event in enumerate(EVENTS)}
PRIORITY = (BREAK, HURT, BOSS_CALL, LEVEL, BANK, BOSS_HIT, KILL, LIGHT, FIZZLE, TAKE, CURSOR, DENY, DASH, PICKUP, BURN)


def load_sounds() -> None:
    for slot, code in enumerate(EFFECTS):
        pyxel.sounds[slot].mml(code)
    for slot, code in ((CLEAR_SLOT, CLEAR_JINGLE), (OVER_SLOT, OVER_JINGLE), (VICTORY_SLOT, VICTORY_JINGLE)):
        pyxel.sounds[slot].mml(code)
    for number, voices in enumerate(SONGS):
        first = SONG_BASE + number * VOICES
        for offset, code in enumerate(voices):
            pyxel.sounds[first + offset].mml(code)
        pyxel.musics[number].set(*([first + offset] for offset in range(VOICES)))
    load_story_sounds(STORY_BASE)


def jingle(slot: int) -> None:
    pyxel.stop()
    pyxel.play(EFFECT_CHANNEL, slot)


def change_music(ram: bytes) -> None:
    mode = ram[at.MODE]
    if mode == TITLE:
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode == INTRO:
        pyxel.playm(night_plan(ram).theme + 1, loop=True)
    elif mode == WIN:
        jingle(VICTORY_SLOT)
    elif mode == OVER:
        jingle(OVER_SLOT)
    elif mode in (CLEAR, DEFEAT):
        jingle(CLEAR_SLOT)
    elif mode == OUTRO:
        for channel in MUSIC_CHANNELS:
            pyxel.stop(channel)


def play_sound(ram: bytes) -> None:
    events = word(ram, at.SOUND_EVENTS)
    if events & MUSIC:
        change_music(ram)
    score(ram, STORY_BASE, EFFECT_CHANNEL)
    for event in PRIORITY:
        if events & event:
            pyxel.play(EFFECT_CHANNEL, EFFECT_SLOTS[event])
            return
