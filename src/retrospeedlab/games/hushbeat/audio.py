import pyxel

from retrospeedlab.games.hushbeat import layout as at
from retrospeedlab.games.hushbeat.codes import (
    ALARM,
    BAR,
    BUMP,
    CLOSE,
    COIN,
    DASH,
    ESCAPE,
    FANFARE,
    HUSH,
    INTRO,
    JINGLE,
    OPEN,
    PRIZE,
    ROAR,
    STEP,
    TEMPO_UP,
    TRIP,
)
from retrospeedlab.games.hushbeat.music import song_voices
from retrospeedlab.games.hushbeat.songs import CLEAR_JINGLE, EFFECTS, INTRO_STING, SONGS, WIN_FANFARE
from retrospeedlab.games.hushbeat.tuning import BEAT_LADDER, STEPS_PER_BEAT
from retrospeedlab.games.shared.ram import word

VOICES = 3
EFFECT_CHANNEL = 3
JINGLE_BASE = 16
JINGLES = (CLEAR_JINGLE, WIN_FANFARE, INTRO_STING)
CLEAR_SLOT, FANFARE_SLOT, STING_SLOT = (JINGLE_BASE + index * VOICES for index in range(len(JINGLES)))
MUSIC_BASE = 64
BARS = len(SONGS[0].lead)
TEMPI = len(BEAT_LADDER)
TICKS_PER_FRAME = 2
EFFECT_ORDER = (ALARM, PRIZE, OPEN, TEMPO_UP, ROAR, TRIP, COIN, CLOSE, DASH, ESCAPE, BUMP, STEP)
EFFECT_SLOTS = {
    STEP: 0,
    DASH: 1,
    COIN: 2,
    PRIZE: 3,
    OPEN: 4,
    ALARM: 5,
    TRIP: 6,
    CLOSE: 7,
    BUMP: 8,
    TEMPO_UP: 9,
    ESCAPE: 10,
    ROAR: 11,
}


def bar_slot(song: int, bar: int, voice: int, tempo: int) -> int:
    return MUSIC_BASE + ((song * BARS + bar) * VOICES + voice) * TEMPI + tempo


def sound_at(slot: int) -> pyxel.Sound:
    while len(pyxel.sounds) <= slot:
        pyxel.sounds.append(pyxel.Sound())
    return pyxel.sounds[slot]


def load_music() -> None:
    for song_index, song in enumerate(SONGS):
        for bar, voices in enumerate(song_voices(song)):
            for voice_index, voice in enumerate(voices):
                for tempo, frames in enumerate(BEAT_LADDER):
                    speed = frames * TICKS_PER_FRAME // STEPS_PER_BEAT
                    sound = sound_at(bar_slot(song_index, bar, voice_index, tempo))
                    sound.set(voice.notes, voice.tones, voice.volumes, voice.effects, speed)


def load_sounds() -> None:
    for slot, code in enumerate(EFFECTS):
        pyxel.sounds[slot].mml(code)
    for index, jingle in enumerate(JINGLES):
        for voice, code in enumerate(jingle):
            pyxel.sounds[JINGLE_BASE + index * VOICES + voice].mml(code)
    load_music()


def play_bar(ram: bytes) -> None:
    bar = ram[at.SONG_BAR] % BARS
    for voice in range(VOICES):
        pyxel.play(voice, bar_slot(ram[at.SONG], bar, voice, ram[at.TEMPO]))


def play_jingle(first: int) -> None:
    for voice in range(VOICES):
        pyxel.play(voice, first + voice)


def play_music(ram: bytes, events: int) -> None:
    if events & (HUSH | ALARM):
        pyxel.stop()
    if events & HUSH and ram[at.MODE] == INTRO:
        play_jingle(STING_SLOT)
    if events & JINGLE:
        play_jingle(CLEAR_SLOT)
    if events & FANFARE:
        play_jingle(FANFARE_SLOT)
    if events & BAR:
        play_bar(ram)


def play_sound(ram: bytes) -> None:
    events = word(ram, at.SOUND_EVENTS)
    play_music(ram, events)
    for event in EFFECT_ORDER:
        if events & event:
            pyxel.play(EFFECT_CHANNEL, EFFECT_SLOTS[event])
            return
