from dataclasses import dataclass

import pyxel

from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.zenith_rush import layout as at
from retrospeedlab.games.zenith_rush import story
from retrospeedlab.games.zenith_rush.codes import (
    ALARM,
    BLAST,
    BOSS_DOWN,
    BOSS_HIT,
    CLEAR,
    CRACK,
    DEFEATED,
    DIE,
    ENTERING,
    FIGHTING,
    FOE_FIRE,
    GAME_OVER,
    HIT,
    KILL,
    MUSIC,
    OUTRO,
    PARRY,
    SHOOT,
    STORY,
    STRIKE,
    SWING,
    TINK,
    TITLE,
    WARN,
    WIN,
)
from retrospeedlab.games.zenith_rush.course import current_stage
from retrospeedlab.games.zenith_rush.epilogue import CRACKLE, HOMECOMING
from retrospeedlab.games.zenith_rush.songs import FANFARE, JINGLES, SONGS, WHISTLE_TUNE, bass_mml, drum_mml, lead_mml
from retrospeedlab.games.zenith_rush.stages import FINAL_LEVEL

CHANNELS = 3
SFX_CHANNEL = 3
MUSIC_CHANNELS = (0, 1, 2)
JINGLE_BASE = len(SONGS) * CHANNELS
SFX_BASE = JINGLE_BASE + len(JINGLES) * CHANNELS
TITLE_TRACK, BOSS_TRACK, FINAL_TRACK = 0, 6, 7
CLEAR_JINGLE, WIN_JINGLE, OVER_JINGLE = 100, 101, 102
FRAMES_PER_SECOND = 60
NO_TRACK = -1

EFFECTS = (
    (DIE, "T200 Q100 @3 V127 O2 @ENV1{127,40,0} C2"),
    (BOSS_DOWN, "T150 Q100 @3 V127 O1 @ENV1{127,90,0} C1"),
    (ALARM, "T150 Q90 @1 V90 O5 L8 A O6D O5A O6D"),
    (PARRY, "T240 Q100 @1 V110 O6 L32 C G O7C E"),
    (BLAST, "T200 Q100 @3 V120 O1 @ENV1{127,30,0} C4"),
    (STRIKE, "T240 Q100 @3 V110 O5 @ENV1{127,20,0} C4"),
    (CRACK, "T240 Q100 @3 V110 O4 @ENV1{127,8,0} C16 @1 O6 C16"),
    (WARN, "T200 Q60 @1 V80 O5 L16 A R A R"),
    (KILL, "T240 Q100 @3 V100 O3 @ENV1{127,10,0} C8"),
    (SWING, "T240 Q100 @2 V60 O5 @GLI1{900,4} L32 C"),
    (TINK, "T240 Q50 @1 V70 O7 L64 C R C"),
    (BOSS_HIT, "T240 Q100 @3 V60 O2 L64 C"),
    (FOE_FIRE, "T240 Q100 @2 V45 O4 @GLI1{-800,4} L32 C"),
    (HIT, "T240 Q100 @3 V50 O5 L64 C"),
    (SHOOT, "T240 Q60 @1 V24 O6 L64 C O5G"),
)
FIRST_CUE = {STORY: SFX_BASE + len(EFFECTS), OUTRO: SFX_BASE + len(EFFECTS) + len(story.INTRO.shots)}
WHISTLE_SOUND = FIRST_CUE[OUTRO] + len(story.OUTRO.shots)
FANFARE_SOUND = WHISTLE_SOUND + 1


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
    for mode, cutscene in story.CUTSCENES.items():
        for offset, shot in enumerate(cutscene.shots):
            pyxel.sounds[FIRST_CUE[mode] + offset].mml(shot.cue)
    pyxel.sounds[WHISTLE_SOUND].mml(WHISTLE_TUNE)
    for channel, code in enumerate(FANFARE):
        pyxel.sounds[FANFARE_SOUND + channel].mml(code)
    JUKEBOX.track, JUKEBOX.priority, JUKEBOX.remaining = NO_TRACK, 0, 0


def wanted_track(ram: bytes) -> int:
    mode = ram[at.MODE]
    if mode in (TITLE, WIN):
        return TITLE_TRACK
    if mode == CLEAR:
        return CLEAR_JINGLE
    if mode == DEFEATED:
        return WIN_JINGLE
    if mode == GAME_OVER:
        return OVER_JINGLE
    if mode == OUTRO:
        return NO_TRACK
    theme = current_stage(ram).theme
    if theme == FINAL_LEVEL:
        return FINAL_TRACK
    return BOSS_TRACK if ram[at.BOSS_STATE] in (ENTERING, FIGHTING) else theme + 1


def change_music(ram: bytes) -> None:
    track = wanted_track(ram)
    if track == JUKEBOX.track:
        return
    JUKEBOX.track = track
    if track == NO_TRACK:
        for channel in MUSIC_CHANNELS:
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
    if shot == CRACKLE:
        pyxel.play(MUSIC_CHANNELS[0], WHISTLE_SOUND)
    elif shot == HOMECOMING:
        for channel in MUSIC_CHANNELS:
            pyxel.play(channel, FANFARE_SOUND + channel)


def play_sound(ram: bytes) -> None:
    events = word(ram, at.SOUND_EVENTS)
    if events & MUSIC:
        change_music(ram)
    mode = ram[at.MODE]
    if mode in story.CUTSCENES and opens(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER]):
        pyxel.play(SFX_CHANNEL, FIRST_CUE[mode] + ram[at.SHOT])
        score(story.CUTSCENES[mode].shots[ram[at.SHOT]])
    play_effect(events)
