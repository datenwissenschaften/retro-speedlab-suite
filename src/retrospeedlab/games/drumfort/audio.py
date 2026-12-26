from dataclasses import dataclass

import pyxel

from retrospeedlab.games.drumfort import layout as at
from retrospeedlab.games.drumfort import story
from retrospeedlab.games.drumfort.assault import stage_of
from retrospeedlab.games.drumfort.codes import (
    BOOMED,
    BREACHED,
    BROKEN,
    CALLED,
    CHIMED,
    CHOMPED,
    CLEAR,
    CORKED,
    CRACKED,
    DEFEATED,
    DENIED,
    GAME_OVER,
    HORN,
    MUSIC,
    OUTRO,
    PICKED,
    PLANTED,
    POPPED,
    SPUN,
    STOMPED,
    STORY,
    STRUCK,
    TITLE,
    TURNED,
    WARNED,
    WIN,
    ZAPPED,
)
from retrospeedlab.games.drumfort.finale import HOMECOMING, TUNE
from retrospeedlab.games.drumfort.songs import FANFARE, HARMONICA, JINGLES, SONGS, bass_mml, drum_mml, lead_mml
from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import triple

CHANNELS = 3
SFX_CHANNEL = 3
SFX_BASE = 40
JINGLE_BASE = 24
TITLE_TRACK = 0
CLEAR_JINGLE, WIN_JINGLE, OVER_JINGLE = 100, 101, 102
FRAMES_PER_SECOND = 60
NO_TRACK = -1
CUE_BASE = 64
FIRST_CUE = {STORY: CUE_BASE, OUTRO: CUE_BASE + len(story.INTRO.shots)}
HARMONICA_SOUND = FIRST_CUE[OUTRO] + len(story.OUTRO.shots)
FANFARE_SOUND = HARMONICA_SOUND + 1

EFFECTS = (
    (BREACHED, "T150 Q100 @3 V127 O2 @ENV1{127,40,0} C2"),
    (BOOMED, "T200 Q100 @3 V127 O1 @ENV1{127,30,0} C4"),
    (STOMPED, "T200 Q100 @3 V120 O1 @ENV1{127,16,0} C8"),
    (WARNED, "T200 Q60 @1 V84 O5 L16 A R A R"),
    (CALLED, "T200 Q100 @2 V100 O4 L16 C E G O5 C8"),
    (HORN, "T160 Q100 @2 V90 O3 L8 G O4 C4"),
    (CRACKED, "T240 Q100 @3 V110 O4 @ENV1{127,8,0} C16 @1 O6 C16"),
    (BROKEN, "T240 Q100 @3 V100 O2 @GLI1{-600,8} L8 C"),
    (SPUN, "T240 Q100 @1 V80 O6 L32 C E G O7 C"),
    (POPPED, "T240 Q100 @3 V100 O3 @ENV1{127,10,0} C8"),
    (TURNED, "T240 Q100 @3 V90 O2 L32 C O3 C O2 C O3 C"),
    (PLANTED, "T240 Q100 @3 V100 O3 @ENV1{127,6,0} C16 @1 O5 C32 G32"),
    (CHIMED, "T240 Q100 @1 V70 O6 L32 E B"),
    (ZAPPED, "T240 Q100 @2 V70 O6 @GLI1{-1500,8} L16 C C"),
    (DENIED, "T240 Q100 @2 V60 O3 L16 C O2 B"),
    (PICKED, "T240 Q100 @1 V60 O5 L32 C G"),
    (STRUCK, "T240 Q100 @3 V45 O5 L64 C"),
    (CORKED, "T240 Q80 @1 V36 O6 L64 C O5 G"),
    (CHOMPED, "T240 Q100 @3 V32 O4 L64 C"),
)


@dataclass(slots=True)
class Jukebox:
    track: int
    priority: int
    remaining: int


JUKEBOX = Jukebox(NO_TRACK, 0, 0)


def load_sounds() -> None:
    for index, song in enumerate(SONGS):
        for channel, code in enumerate((lead_mml(song), bass_mml(song), drum_mml(song))):
            pyxel.sounds[index * CHANNELS + channel].mml(code)
        pyxel.musics[index].set(*([index * CHANNELS + channel] for channel in range(CHANNELS)))
    for index, jingle in enumerate(JINGLES):
        for channel, code in enumerate(jingle):
            pyxel.sounds[JINGLE_BASE + index * CHANNELS + channel].mml(code)
    for index, (_, code) in enumerate(EFFECTS):
        pyxel.sounds[SFX_BASE + index].mml(code)
    while len(pyxel.sounds) < FANFARE_SOUND + CHANNELS:
        pyxel.sounds.append(pyxel.Sound())
    for mode, cutscene in story.CUTSCENES.items():
        for offset, shot in enumerate(cutscene.shots):
            pyxel.sounds[FIRST_CUE[mode] + offset].mml(shot.cue)
    pyxel.sounds[HARMONICA_SOUND].mml(HARMONICA)
    for channel, code in enumerate(FANFARE):
        pyxel.sounds[FANFARE_SOUND + channel].mml(code)
    JUKEBOX.track, JUKEBOX.priority, JUKEBOX.remaining = NO_TRACK, 0, 0


def wanted_track(ram: bytes) -> int:
    mode = ram[at.MODE]
    if mode in (TITLE, STORY, WIN):
        return TITLE_TRACK
    if mode == OUTRO:
        return NO_TRACK
    if mode == CLEAR:
        return CLEAR_JINGLE
    if mode == DEFEATED:
        return WIN_JINGLE
    if mode == GAME_OVER:
        return OVER_JINGLE
    return stage_of(ram).theme + 1


def change_music(ram: bytes) -> None:
    track = wanted_track(ram)
    if track == JUKEBOX.track:
        return
    JUKEBOX.track = track
    if track == NO_TRACK:
        for channel in range(CHANNELS):
            pyxel.stop(channel)
        return
    if track >= CLEAR_JINGLE:
        first = JINGLE_BASE + (track - CLEAR_JINGLE) * CHANNELS
        for channel in range(CHANNELS):
            pyxel.play(channel, first + channel)
        return
    pyxel.playm(track, loop=True)


def sound_frames(slot: int) -> int:
    seconds = pyxel.sounds[slot].total_sec()
    return 0 if seconds is None else round(seconds * FRAMES_PER_SECOND)


def play_effect(events: int) -> None:
    JUKEBOX.remaining = max(0, JUKEBOX.remaining - 1)
    for rank, (event, _) in enumerate(EFFECTS):
        if not events & event:
            continue
        priority = len(EFFECTS) - rank
        if JUKEBOX.remaining and priority < JUKEBOX.priority:
            return
        pyxel.play(SFX_CHANNEL, SFX_BASE + rank)
        JUKEBOX.priority, JUKEBOX.remaining = priority, sound_frames(SFX_BASE + rank)
        return


def score(shot: Shot) -> None:
    if shot == TUNE:
        pyxel.play(0, HARMONICA_SOUND)
    elif shot == HOMECOMING:
        for channel in range(CHANNELS):
            pyxel.play(channel, FANFARE_SOUND + channel)


def play_cue(ram: bytes) -> None:
    mode = ram[at.MODE]
    if mode in story.CUTSCENES and opens(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER]):
        pyxel.play(SFX_CHANNEL, FIRST_CUE[mode] + ram[at.SHOT])
        score(story.CUTSCENES[mode].shots[ram[at.SHOT]])


def play_sound(ram: bytes) -> None:
    events = triple(ram, at.SOUND_EVENTS)
    if events & MUSIC:
        change_music(ram)
    play_cue(ram)
    play_effect(events)
