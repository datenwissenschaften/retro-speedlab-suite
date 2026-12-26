import pyxel

from retrospeedlab.games.fusehop import layout as at
from retrospeedlab.games.fusehop import story
from retrospeedlab.games.fusehop.codes import (
    BORER_HIT,
    BREAK,
    CAVE_IN,
    CLANG,
    DROP,
    FANFARE,
    FOE_DOWN,
    FREED,
    HURT,
    INTRO,
    KICK,
    LAND,
    LAUNCH,
    LIFT_UP,
    MUSIC,
    OUTRO,
    PICKUP,
    POP,
    STORY,
    TITLE,
)
from retrospeedlab.games.fusehop.epilogue import HOMECOMING, SINGS
from retrospeedlab.games.fusehop.songs import BIRDSONG, EFFECTS, REPRISE, SONGS, VICTORY
from retrospeedlab.games.fusehop.stage import at_borer, cleared, in_endless, mine_index
from retrospeedlab.games.fusehop.tuning import CHAMBERS_PER_MINE
from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import Memory, word

EFFECT_CHANNEL = 3
VOICES = 3
SONG_BASE = 16
VICTORY_BASE = SONG_BASE + len(SONGS) * VOICES
FIRST_CUE = {STORY: VICTORY_BASE + VOICES, OUTRO: VICTORY_BASE + VOICES + len(story.INTRO.shots)}
BIRDSONG_SOUND = FIRST_CUE[OUTRO] + len(story.OUTRO.shots)
REPRISE_SOUND = BIRDSONG_SOUND + 1
TITLE_TRACK = 0
BORER_TRACK = len(SONGS) - 1
MINE_SONGS = len(SONGS) - 2
EFFECT_ORDER = (DROP, KICK, POP, LAUNCH, LAND, BREAK, PICKUP, HURT, FOE_DOWN, BORER_HIT, LIFT_UP, CAVE_IN, CLANG, FREED)
EFFECT_SLOTS = {event: slot for slot, event in enumerate(EFFECT_ORDER)}
PRIORITY = (CAVE_IN, HURT, BORER_HIT, FREED, LIFT_UP, CLANG, PICKUP, LAUNCH, POP, FOE_DOWN, BREAK, KICK, DROP, LAND)
SILENCING = CAVE_IN | FANFARE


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
    pyxel.sounds[BIRDSONG_SOUND].mml(BIRDSONG)
    for offset, code in enumerate(REPRISE):
        pyxel.sounds[REPRISE_SOUND + offset].mml(code)


def mine_song(ram: Memory) -> int:
    if in_endless(ram):
        return 1 + cleared(ram) // CHAMBERS_PER_MINE % MINE_SONGS
    if at_borer(ram):
        return BORER_TRACK
    return 1 + mine_index(ram)


def play_victory() -> None:
    for channel in range(VOICES):
        pyxel.play(channel, VICTORY_BASE + channel)


def change_music(ram: Memory) -> None:
    mode = ram[at.MODE]
    if mode == TITLE:
        pyxel.playm(TITLE_TRACK, loop=True)
    elif mode == INTRO:
        pyxel.playm(mine_song(ram), loop=True)
    else:
        pyxel.stop()


def score(shot: Shot) -> None:
    if shot == SINGS:
        pyxel.play(0, BIRDSONG_SOUND)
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
