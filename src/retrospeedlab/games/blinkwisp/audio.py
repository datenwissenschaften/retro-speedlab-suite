import pyxel

from retrospeedlab.games.blinkwisp import layout as at
from retrospeedlab.games.blinkwisp.areas import BOSS_AREA
from retrospeedlab.games.blinkwisp.codes import (
    BLINK,
    BOSS_HIT,
    BOUNCE,
    BURN,
    CLEAR,
    DEFEAT,
    DENY,
    DOOR,
    FALL,
    FIZZLE,
    FLIP,
    HURT,
    INTRO,
    JINGLE,
    LIGHT,
    MUSIC,
    OVER,
    SCORCH,
    THROW,
    TINK,
    TITLE,
    WIN,
)
from retrospeedlab.games.blinkwisp.songs import EFFECTS, SONGS
from retrospeedlab.games.shared.ram import word

EFFECT_CHANNEL = 3
SONG_BASE = len(EFFECTS)
VOICES = 3
TITLE_SONG, BOSS_SONG, VICTORY_SONG = 0, 6, 7
PRIORITY = (FALL, HURT, BOSS_HIT, DOOR, FLIP, LIGHT, SCORCH, BURN, BLINK, DENY, THROW, TINK, FIZZLE, BOUNCE)
EFFECT_SLOTS = {
    FALL: 1,
    HURT: 2,
    BOSS_HIT: 3,
    DOOR: 4,
    FLIP: 5,
    LIGHT: 6,
    SCORCH: 7,
    BURN: 8,
    BLINK: 9,
    DENY: 10,
    THROW: 11,
    TINK: 12,
    FIZZLE: 13,
    BOUNCE: 14,
}
JINGLE_SLOT = 15
DEFEAT_SLOT = 0


def load_sounds() -> None:
    for slot, code in enumerate(EFFECTS):
        pyxel.sounds[slot].mml(code)
    for number, voices in enumerate(SONGS):
        first = SONG_BASE + number * VOICES
        for offset, code in enumerate(voices):
            pyxel.sounds[first + offset].mml(code)
        pyxel.musics[number].set(*([first + offset] for offset in range(VOICES)))


def song_for(ram: bytes) -> int:
    area = ram[at.AREA]
    return BOSS_SONG if area == BOSS_AREA else area + 1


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
        pyxel.play(EFFECT_CHANNEL, DEFEAT_SLOT)
    elif mode in (CLEAR, DEFEAT):
        pyxel.stop()
        pyxel.play(EFFECT_CHANNEL, JINGLE_SLOT if mode == CLEAR else DEFEAT_SLOT)


def play_sound(ram: bytes) -> None:
    events = word(ram, at.SOUND_EVENTS)
    if events & MUSIC:
        change_music(ram)
    if events & JINGLE:
        return
    for event in PRIORITY:
        if events & event:
            pyxel.play(EFFECT_CHANNEL, EFFECT_SLOTS[event])
            return
