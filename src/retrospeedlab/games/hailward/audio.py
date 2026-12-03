import pyxel

from retrospeedlab.games.hailward import layout as at
from retrospeedlab.games.hailward.codes import (
    BELL,
    BURST,
    CLEAR,
    CRASH,
    CROWN_HIT,
    DENY,
    FINALE,
    FLARE,
    FLOE_BREAK,
    ICEFALL,
    INTRO,
    KNOCK,
    LOST,
    MELT,
    MUSIC,
    OVER,
    PLAY,
    READY,
    SHATTER,
    SINK,
    SPLASH,
    THUNDER,
    TITLE,
    WIN,
)
from retrospeedlab.games.hailward.songs import (
    CLEAR_BELLS,
    DARK_FALL,
    DAWN_SONG,
    EFFECTS,
    NIGHT_HORN,
    OVER_TOLL,
    SONGS,
    Shanty,
)
from retrospeedlab.games.hailward.stage import current_wave
from retrospeedlab.games.shared.ram import Memory, word

EFFECT_CHANNEL = 3
VOICES = 3
TITLE_SONG = 0
EVENTS = (
    MELT,
    SHATTER,
    SPLASH,
    CRASH,
    KNOCK,
    SINK,
    BELL,
    FLARE,
    READY,
    BURST,
    THUNDER,
    FLOE_BREAK,
    ICEFALL,
    CROWN_HIT,
    DENY,
)
EFFECT_SLOTS = {event: slot for slot, event in enumerate(EVENTS)}
PRIORITY = (
    CRASH,
    SINK,
    FLARE,
    THUNDER,
    FLOE_BREAK,
    ICEFALL,
    BURST,
    BELL,
    SHATTER,
    KNOCK,
    READY,
    CROWN_HIT,
    MELT,
    SPLASH,
    DENY,
)
JINGLES = {INTRO: NIGHT_HORN, CLEAR: CLEAR_BELLS, LOST: DARK_FALL, FINALE: DAWN_SONG, OVER: OVER_TOLL}
JINGLE_SLOTS = {mode: len(EFFECTS) + index for index, mode in enumerate(JINGLES)}
SONG_BASE = len(EFFECTS) + len(JINGLES)
BASS = "@0 V92 Q85"
DRUMS = "@3 V34 Q40"


def bass_bar(root: str) -> str:
    return f"O2 {root}4 O3 {root}8 O2 {root}4 O3 {root}8"


def song_voices(song: Shanty) -> tuple[str, str, str]:
    sections = [song.verse if part == "V" else song.chorus for part in song.form]
    lead = " ".join(section.lead for section in sections)
    bass = " ".join(bass_bar(root) for section in sections for root in section.roots)
    drums = " ".join(song.groove for section in sections for _ in section.roots)
    head = f"T{song.tempo}"
    return f"{head} {song.tone} L8 {lead}", f"{head} {BASS} L8 {bass}", f"{head} {DRUMS} L8 {drums}"


def load_sounds() -> None:
    for slot, code in enumerate(EFFECTS):
        pyxel.sounds[slot].mml(code)
    for mode, code in JINGLES.items():
        pyxel.sounds[JINGLE_SLOTS[mode]].mml(code)
    for number, song in enumerate(SONGS):
        first = SONG_BASE + number * VOICES
        for offset, code in enumerate(song_voices(song)):
            pyxel.sounds[first + offset].mml(code)
        pyxel.musics[number].set(*([first + offset] for offset in range(VOICES)))


def change_music(ram: Memory) -> None:
    mode = ram[at.MODE]
    if mode in (TITLE, WIN):
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode == PLAY:
        pyxel.playm(current_wave(ram).song, loop=True)
    else:
        pyxel.stop()
    if mode in JINGLE_SLOTS:
        pyxel.play(0 if mode == FINALE else EFFECT_CHANNEL, JINGLE_SLOTS[mode])


def play_sound(ram: bytes) -> None:
    events = word(ram, at.SOUND_EVENTS)
    if events & MUSIC:
        change_music(ram)
    for event in PRIORITY:
        if events & event:
            pyxel.play(EFFECT_CHANNEL, EFFECT_SLOTS[event])
            return
