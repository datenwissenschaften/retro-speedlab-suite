import pyxel

from retrospeedlab.games.saltskid import codes, story
from retrospeedlab.games.saltskid.intro import HUSH, VOW
from retrospeedlab.games.saltskid.layout import MODE, MODE_TIMER, SHOT, SOUND_EVENTS
from retrospeedlab.games.saltskid.songs import HAT, KICK, SNARE, SONGS, TITLE_SONG, Song
from retrospeedlab.games.saltskid.stage import course_of
from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import Memory, word

EFFECT_CHANNEL = 3
MUSIC_CHANNELS = (0, 1, 2)
FIRST_SONG_SOUND = 24
VOICES = ("@1 V88 Q85 @ENV1{127,8,100}", "@0 V104 Q95", "@3 V64 Q60 @ENV1{127,4,0}")
EFFECTS: tuple[tuple[int, str], ...] = (
    (codes.GO, "T240 Q100 @1 V100 O6 L4 C"),
    (codes.FIRE, "T240 Q100 @3 V110 O3 @ENV1{127,30,0} @GLI1{3600,20} C4"),
    (codes.LAP, "T200 Q100 @1 V92 O5 L16 C G O6 C8"),
    (codes.OVERTAKE, "T240 Q100 @1 V84 O5 L32 E G B O6 E8"),
    (codes.CHARGE, "T240 Q100 @1 V80 O5 L32 C E G O6 C"),
    (codes.THUD, "T240 Q100 @3 V112 O1 @ENV1{127,8,0} C8"),
    (codes.BUMP, "T240 Q100 @3 V100 O3 @ENV1{127,6,0} C16"),
    (codes.JUMP, "T240 Q100 @0 V84 O3 @GLI1{1600,12} C8"),
    (codes.LAND, "T240 Q100 @3 V96 O2 @ENV1{127,8,0} C16"),
    (codes.BEEP, "T240 Q100 @1 V84 O5 L8 A"),
    (codes.GUST, "T160 Q100 @3 V36 O5 @ENV1{40,40,0} C4"),
)
JINGLES = {
    codes.INTRO: "T150 Q90 @1 V92 O4 L16 D F+ A O5 D4 O4 A8 O5 D4",
    codes.FINISH: "T150 Q90 @1 V96 O4 L16 C E G O5 C O4 G O5 C E8 G4",
    codes.LOST: "T100 Q90 @1 V92 O4 L8 G F E D C2",
    codes.CROWNED: "T140 Q90 @1 V100 O4 L8 C C C E4 G4 O5 C2",
    codes.ENDLESS_OVER: "T100 Q90 @1 V92 O4 L8 E D C O3 B A2",
}
JINGLE_SLOTS = {mode: len(EFFECTS) + index for index, mode in enumerate(JINGLES)}
SILENT = frozenset({codes.COUNTDOWN})
CUE_SOUND = FIRST_SONG_SOUND + len(SONGS) * len(VOICES)
FIRST_CUE = {codes.STORY: CUE_SOUND, codes.OUTRO: CUE_SOUND + len(story.INTRO.shots)}
SHANTY_SOUND = FIRST_CUE[codes.OUTRO] + len(story.OUTRO.shots)
FANFARE_SOUND = SHANTY_SOUND + 1
# Rosa's shanty is the title theme's opening phrase; Pell sings it up the street and Rosa takes it up.
SHANTY = "T150 Q90 @2 V100 R4 L8 O4 F+4 A8 O5 D8 C+4 O4 A4 B4 A8 G8 F+2 E4 F+8 G8 A4 B4 A2 F+8 A8 O5 D2"
FANFARE = Song(
    132,
    "O5 F+4 A8 O6 D8 C+4 E4 D2",
    "O2 D4 A4 O3 D4 O2 A4 O3 D2",
    f"{KICK}4 {HAT}4 {SNARE}4 {HAT}4 {KICK}2",
)


def load_song(number: int, song: Song) -> None:
    first = FIRST_SONG_SOUND + number * len(VOICES)
    for offset, (voice, part) in enumerate(zip(VOICES, (song.lead, song.bass, song.drums))):
        pyxel.sounds[first + offset].mml(f"T{song.tempo} {voice} L8 {part}")
    pyxel.musics[number].set(*([first + offset] for offset in range(len(VOICES))))


def load_sounds() -> None:
    for slot, (_, code) in enumerate(EFFECTS):
        pyxel.sounds[slot].mml(code)
    for mode, code in JINGLES.items():
        pyxel.sounds[JINGLE_SLOTS[mode]].mml(code)
    for number, song in enumerate(SONGS):
        load_song(number, song)
    for mode, cutscene in story.CUTSCENES.items():
        for offset, shot in enumerate(cutscene.shots):
            pyxel.sounds[FIRST_CUE[mode] + offset].mml(shot.cue)
    pyxel.sounds[SHANTY_SOUND].mml(SHANTY)
    for offset, (voice, part) in enumerate(zip(VOICES, (FANFARE.lead, FANFARE.bass, FANFARE.drums))):
        pyxel.sounds[FANFARE_SOUND + offset].mml(f"T{FANFARE.tempo} {voice} L8 {part}")


def cue_music(ram: Memory) -> None:
    mode = ram[MODE]
    for channel in MUSIC_CHANNELS:
        pyxel.stop(channel)
    if mode in (codes.TITLE, codes.WIN):
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode == codes.RACE:
        pyxel.playm(course_of(ram).song, loop=True)
    elif mode in JINGLE_SLOTS:
        pyxel.play(EFFECT_CHANNEL, JINGLE_SLOTS[mode])


def score(shot: Shot) -> None:
    if shot == HUSH:
        for channel in MUSIC_CHANNELS:
            pyxel.stop(channel)
    elif shot == VOW:
        pyxel.playm(TITLE_SONG, loop=True)
    elif shot == story.SHANTY:
        pyxel.play(MUSIC_CHANNELS[0], SHANTY_SOUND)
    elif shot == story.HOMECOMING:
        for channel in MUSIC_CHANNELS:
            pyxel.play(channel, FANFARE_SOUND + channel)


def play_sound(ram: bytes) -> None:
    events = word(ram, SOUND_EVENTS)
    if events & codes.MUSIC and ram[MODE] not in SILENT:
        cue_music(ram)
    elif events & codes.MUSIC:
        for channel in MUSIC_CHANNELS:
            pyxel.stop(channel)
    mode = ram[MODE]
    if mode in story.CUTSCENES and opens(story.CUTSCENES[mode], ram[SHOT], ram[MODE_TIMER]):
        pyxel.play(EFFECT_CHANNEL, FIRST_CUE[mode] + ram[SHOT])
        score(story.CUTSCENES[mode].shots[ram[SHOT]])
    for slot, (event, _) in enumerate(EFFECTS):
        if events & event:
            pyxel.play(EFFECT_CHANNEL, slot)
            return
