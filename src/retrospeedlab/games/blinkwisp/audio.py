import pyxel

from retrospeedlab.games.blinkwisp import layout as at
from retrospeedlab.games.blinkwisp import story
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
    OUTRO,
    OVER,
    SCORCH,
    STORY,
    THROW,
    TINK,
    TITLE,
    WIN,
)
from retrospeedlab.games.blinkwisp.songs import EFFECTS, FANFARE, HUM, HUM_BACK, SONGS
from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import word

EFFECT_CHANNEL = 3
SONG_BASE = len(EFFECTS)
VOICES = 3
TITLE_SONG, HALL_SONG, BOSS_SONG, VICTORY_SONG = 0, 1, 6, 7
MUSIC_CHANNELS = (0, 1, 2)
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
FIRST_CUE = {STORY: SONG_BASE + len(SONGS) * VOICES}
FIRST_CUE[OUTRO] = FIRST_CUE[STORY] + len(story.INTRO.shots)
HUM_SOUND = FIRST_CUE[OUTRO] + len(story.OUTRO.shots)
HUM_BACK_SOUND = HUM_SOUND + 1
FANFARE_SOUND = HUM_BACK_SOUND + 1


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
    pyxel.sounds[HUM_SOUND].mml(HUM)
    pyxel.sounds[HUM_BACK_SOUND].mml(HUM_BACK)
    for offset, voice in enumerate(FANFARE):
        pyxel.sounds[FANFARE_SOUND + offset].mml(voice)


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


# The lamp song is Nell's title motif: she hums it to Fen, he hums it back, and the fanfare plays it in major.
def score(shot: Shot) -> None:
    if shot in (story.LULLABY, story.SNUFFED):
        pyxel.stop()
    if shot == story.LULLABY:
        pyxel.play(MUSIC_CHANNELS[0], HUM_SOUND)
    elif shot == story.CORRIDOR:
        pyxel.playm(HALL_SONG, loop=True)
    elif shot == story.GLOAM:
        pyxel.playm(BOSS_SONG, loop=True)
    elif shot == story.BLOOM:
        pyxel.play(MUSIC_CHANNELS[0], HUM_BACK_SOUND)
    elif shot == story.HOMECOMING:
        for channel in MUSIC_CHANNELS:
            pyxel.play(channel, FANFARE_SOUND + channel)


def play_story(ram: bytes) -> None:
    mode = ram[at.MODE]
    if mode in story.CUTSCENES and opens(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER]):
        score(story.CUTSCENES[mode].shots[ram[at.SHOT]])
        pyxel.play(EFFECT_CHANNEL, FIRST_CUE[mode] + ram[at.SHOT])


def play_sound(ram: bytes) -> None:
    events = word(ram, at.SOUND_EVENTS)
    if events & MUSIC:
        change_music(ram)
    play_story(ram)
    if events & JINGLE:
        return
    for event in PRIORITY:
        if events & event:
            pyxel.play(EFFECT_CHANNEL, EFFECT_SLOTS[event])
            return
