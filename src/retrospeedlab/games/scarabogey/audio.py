import pyxel

from retrospeedlab.games.scarabogey import codes, story
from retrospeedlab.games.scarabogey.epilogue import HOMECOMING, KAZOO
from retrospeedlab.games.scarabogey.layout import MODE, MODE_TIMER, SHOT, SOUND_EVENTS
from retrospeedlab.games.scarabogey.songs import FANFARE, KAZOO_TUNE, SONGS, TITLE_SONG, Song
from retrospeedlab.games.scarabogey.stage import hole_of
from retrospeedlab.games.scarabogey.themes import THEMES
from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import Memory, word

EFFECT_CHANNEL = 3
MUSIC_CHANNELS = (0, 1, 2)
VOICES = ("@1 V84 Q85 @ENV1{127,8,100}", "@0 V100 Q95", "@3 V60 Q60 @ENV1{127,4,0}")
EFFECTS: tuple[tuple[int, str], ...] = (
    (codes.ACE, "T150 Q90 @1 V104 O5 L16 C E G O6 C E G O7 C4"),
    (codes.SINK, "T200 Q100 @3 V90 O4 @ENV1{127,6,0} C32 R32 C32 @1 V96 O6 L16 C G O7 C8"),
    (codes.SPLOSH, "T240 Q100 @3 V120 O3 @ENV1{127,30,0} @GLI1{-1600,24} C4"),
    (codes.BOING, "T240 Q100 @2 V96 O4 @GLI1{2400,8} C8 @GLI1{-1200,6} C16"),
    (codes.HOP, "T240 Q100 @0 V88 O4 @GLI1{2000,10} C8"),
    (codes.PUTT, "T240 Q100 @3 V110 O5 @ENV1{127,3,0} C16"),
    (codes.RATTLE, "T240 Q100 @3 V80 O5 @ENV1{127,2,0} C32 R32 C32"),
    (codes.TOCK, "T240 Q100 @2 V92 O5 @ENV1{127,4,0} E32"),
    (codes.LAND, "T240 Q100 @3 V84 O2 @ENV1{127,6,0} C16"),
    (codes.CHARGE, "T240 Q100 @1 V64 O5 L32 C E G"),
)
JINGLES = {
    codes.INTRO: "T150 Q90 @1 V92 O4 L16 C E G O5 C4 O4 G8 O5 C4",
    codes.CROWNED: "T140 Q90 @1 V100 O4 L8 G G G O5 C4 E4 G2",
    codes.ENDLESS_OVER: "T100 Q90 @1 V92 O4 L8 E D C O3 B A2",
}
JINGLE_SLOTS = {mode: len(EFFECTS) + index for index, mode in enumerate(JINGLES)}
FIRST_CUE = {codes.STORY: len(EFFECTS) + len(JINGLES)}
FIRST_CUE[codes.OUTRO] = FIRST_CUE[codes.STORY] + len(story.INTRO.shots)
KAZOO_SOUND = FIRST_CUE[codes.OUTRO] + len(story.OUTRO.shots)
FANFARE_SOUND = KAZOO_SOUND + 1
FIRST_SONG_SOUND = FANFARE_SOUND + len(VOICES)
WORLD_MUSIC = frozenset({codes.AIM, codes.METER, codes.ROLL, codes.SPLASH, codes.SUNK, codes.BUST})


def song_voices(song: Song) -> tuple[str, ...]:
    parts = (song.lead, song.bass, song.drums)
    return tuple(f"T{song.tempo} {voice} L8 {part}" for voice, part in zip(VOICES, parts, strict=True))


def load_song(number: int, song: Song) -> None:
    first = FIRST_SONG_SOUND + number * len(VOICES)
    for offset, voice in enumerate(song_voices(song)):
        pyxel.sounds[first + offset].mml(voice)
    pyxel.musics[number].set(*([first + offset] for offset in range(len(VOICES))))


def load_sounds() -> None:
    for slot, (_, code) in enumerate(EFFECTS):
        pyxel.sounds[slot].mml(code)
    for mode, code in JINGLES.items():
        pyxel.sounds[JINGLE_SLOTS[mode]].mml(code)
    for mode, cutscene in story.CUTSCENES.items():
        for offset, shot in enumerate(cutscene.shots):
            pyxel.sounds[FIRST_CUE[mode] + offset].mml(shot.cue)
    pyxel.sounds[KAZOO_SOUND].mml(KAZOO_TUNE)
    for offset, voice in enumerate(song_voices(FANFARE)):
        pyxel.sounds[FANFARE_SOUND + offset].mml(voice)
    for number, song in enumerate(SONGS):
        load_song(number, song)


def cue_music(ram: Memory) -> None:
    mode = ram[MODE]
    for channel in MUSIC_CHANNELS:
        pyxel.stop(channel)
    if mode in (codes.TITLE, codes.WIN):
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode in WORLD_MUSIC:
        pyxel.playm(THEMES[hole_of(ram).theme].song, loop=True)
    elif mode in JINGLE_SLOTS:
        pyxel.play(EFFECT_CHANNEL, JINGLE_SLOTS[mode])


def score(shot: Shot) -> None:
    if shot == KAZOO:
        pyxel.play(MUSIC_CHANNELS[0], KAZOO_SOUND)
    elif shot == HOMECOMING:
        for channel in MUSIC_CHANNELS:
            pyxel.play(channel, FANFARE_SOUND + channel)


def play_sound(ram: bytes) -> None:
    events = word(ram, SOUND_EVENTS)
    if events & codes.MUSIC:
        cue_music(ram)
    mode = ram[MODE]
    if mode in story.CUTSCENES and opens(story.CUTSCENES[mode], ram[SHOT], ram[MODE_TIMER]):
        pyxel.play(EFFECT_CHANNEL, FIRST_CUE[mode] + ram[SHOT])
        score(story.CUTSCENES[mode].shots[ram[SHOT]])
    for slot, (event, _) in enumerate(EFFECTS):
        if events & event:
            pyxel.play(EFFECT_CHANNEL, slot)
            return
