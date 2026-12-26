import pyxel

from retrospeedlab.games.goose_joust import codes, story
from retrospeedlab.games.goose_joust.epilogue import HOMECOMING, HONK
from retrospeedlab.games.goose_joust.layout import MODE, MODE_TIMER, SHOT, SOUND_EVENTS
from retrospeedlab.games.goose_joust.songs import HONK_MOTIF, REPRISE, SONGS, TITLE_SONG, Song
from retrospeedlab.games.goose_joust.stage import current_arena
from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import Memory, word

EFFECT_CHANNEL = 3
MUSIC_CHANNELS = (0, 1, 2)
FIRST_SONG_SOUND = 24
VOICES = ("@1 V72 Q80 @ENV1{127,10,90}", "@0 V100 Q90", "@3 V56 Q50 @ENV1{127,4,0}")
EFFECTS: tuple[tuple[int, str], ...] = (
    (codes.HURT, "T200 Q100 @1 V110 O4 @GLI1{-1800,30} L8 A-4"),
    (codes.QUEEN_HIT, "T180 Q100 @1 V110 O3 @GLI1{-600,10} L16 B-8 @3 V120 O3 C8"),
    (codes.BONUS, "T240 Q100 @1 V90 O5 L32 C E G >C E G >C8"),
    (codes.ERUPT, "T240 Q100 @3 V120 O2 @ENV1{127,30,0} C4"),
    (codes.TOLL, "T120 Q100 @0 V127 O3 @ENV1{127,90,0} D2 @1 V40 O5 D4"),
    (codes.UNSEAT, "T240 Q100 @2 V110 O5 @GLI1{-900,10} L16 E @1 V90 O6 C8"),
    (codes.CATCH, "T240 Q100 @1 V90 O5 L32 E G >C E8"),
    (codes.EGG, "T240 Q100 @1 V80 O5 L32 B >E8"),
    (codes.HATCH, "T240 Q100 @3 V90 O5 L64 C<C @1 V70 O6 L32 C D C8"),
    (codes.GUST, "T150 Q100 @3 V50 O4 @ENV1{30,60,0} @GLI1{600,40} C2"),
    (codes.CLANG, "T240 Q100 @2 V90 O6 L64 C<C>C<C"),
    (codes.SPLASH, "T240 Q100 @3 V80 O5 @ENV1{127,20,0} @GLI1{-1200,20} C8"),
    (codes.SPAWN, "T240 Q100 @2 V60 O4 @GLI1{1200,20} L16 C4"),
    (codes.LAND, "T240 Q100 @3 V70 O2 @ENV1{127,6,0} C16"),
    (codes.FLAP, "T240 Q100 @3 V40 O6 @ENV1{90,5,0} L64 C<C"),
)
JINGLES = {
    codes.CLEAR: "T160 Q90 @1 V96 O4 L16 G >C E G E8 G4",
    codes.CROWN: "T132 Q90 @1 V100 O4 L8 C E G >C4 <G >C E G2",
    codes.WIN: "T120 Q90 @1 V90 O4 L8 G4 G A B4 >D4 C2 <B4 >C2",
    codes.OVER: "T100 Q90 @1 V90 O4 L8 G F E- D C2",
}
JINGLE_SLOTS = {mode: len(EFFECTS) + index for index, mode in enumerate(JINGLES)}
SONG_MODES = frozenset({codes.PLAY, codes.INTRO})
FIRST_CUE = {codes.STORY: FIRST_SONG_SOUND + len(SONGS) * len(VOICES)}
FIRST_CUE[codes.OUTRO] = FIRST_CUE[codes.STORY] + len(story.INTRO.shots)
HONK_SOUND = FIRST_CUE[codes.OUTRO] + len(story.OUTRO.shots)
REPRISE_SOUND = HONK_SOUND + 1


def load_song(number: int, song: Song) -> None:
    first = FIRST_SONG_SOUND + number * len(VOICES)
    for offset, (voice, part) in enumerate(zip(VOICES, (song.lead, song.bass, song.drums))):
        pyxel.sounds[first + offset].mml(f"T{song.tempo} {voice} {part}")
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
    pyxel.sounds[HONK_SOUND].mml(HONK_MOTIF)
    for offset, code in enumerate(REPRISE):
        pyxel.sounds[REPRISE_SOUND + offset].mml(code)


def cue_music(ram: Memory) -> None:
    mode = ram[MODE]
    for channel in MUSIC_CHANNELS:
        pyxel.stop(channel)
    if mode == codes.TITLE:
        pyxel.playm(TITLE_SONG, loop=True)
    elif mode in SONG_MODES:
        pyxel.playm(current_arena(ram).piece + 1, loop=True)
    elif mode in JINGLE_SLOTS:
        pyxel.play(EFFECT_CHANNEL, JINGLE_SLOTS[mode])


def score(shot: Shot) -> None:
    if shot == HONK:
        pyxel.play(MUSIC_CHANNELS[0], HONK_SOUND)
    elif shot == HOMECOMING:
        for channel in MUSIC_CHANNELS:
            pyxel.play(channel, REPRISE_SOUND + channel)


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
