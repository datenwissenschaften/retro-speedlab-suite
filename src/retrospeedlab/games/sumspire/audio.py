import pyxel

from retrospeedlab.games.shared.ram import Memory, word
from retrospeedlab.games.sumspire import codes
from retrospeedlab.games.sumspire.layout import MODE, SOUND_EVENTS
from retrospeedlab.games.sumspire.songs import THRONE_TRACK, TITLE_TRACK, TRACKS, Track
from retrospeedlab.games.sumspire.world import floor_of, tower_of

EFFECT_CHANNEL = 3
MUSIC_CHANNELS = (0, 1, 2)
FIRST_TRACK_SOUND = 24
VOICES = ("@1 V92 Q85 @ENV1{127,8,100}", "@0 V108 Q95", "@3 V68 Q60 @ENV1{127,4,0}")
EFFECTS: tuple[tuple[int, str], ...] = (
    (codes.DIE, "T200 Q100 @1 V100 O5 L16 C O4 B- G E- C O3 G2"),
    (codes.FEAST, "T240 Q100 @1 V104 O4 L64 C E G O5 C E G O6 C8"),
    (codes.GROW, "T180 Q100 @1 V100 O3 L32 C E G O4 C E G O5 C E G O6 C4"),
    (codes.UNLOCK, "T200 Q100 @1 V92 O5 L32 G O6 C E G O7 C8"),
    (codes.KING_GULP, "T200 Q100 @2 V112 O2 @GLI1{-900,12} L16 C8 O1 G8"),
    (codes.QUAKE, "T200 Q100 @3 V127 O1 @ENV1{127,30,0} C4"),
    (codes.HURT, "T240 Q100 @2 V112 O3 @GLI1{-1200,8} L16 C O2 G8"),
    (codes.CLASH, "T240 Q100 @3 V112 O4 @ENV1{127,6,0} L16 C O5 C"),
    (codes.CRUMBLE, "T240 Q100 @3 V120 O2 @ENV1{127,20,0} L8 C O1 C"),
    (codes.SPRING, "T240 Q100 @0 V100 O3 @GLI1{2400,18} C8"),
    (codes.CLOSE, "T240 Q100 @0 V72 O6 @GLI1{-600,8} L32 C8"),
    (codes.GULP, "T240 Q100 @1 V92 O4 L64 C E G O5 C16"),
    (codes.ENTER, "T200 Q100 @1 V84 O5 @GLI1{-1800,20} L16 C4"),
    (codes.LUNGE, "T240 Q100 @3 V84 O5 @ENV1{100,8,0} C16"),
    (codes.JUMP, "T240 Q100 @0 V72 O4 @GLI1{1200,5} L32 C16"),
)
JINGLES = {
    codes.INTRO: "T150 Q90 @1 V96 O4 L16 C E G O5 C4 O4 G8 O5 C4",
    codes.CLEAR: "T150 Q90 @1 V96 O4 L16 C E G O5 C O4 G O5 C E8 G4",
    codes.DEFEATED: "T140 Q90 @1 V100 O4 L8 C C C E4 G4 O5 C2",
    codes.GAME_OVER: "T100 Q90 @1 V96 O4 L8 G F E D C4 O3 G4 O4 C2",
}
JINGLE_SLOTS = {mode: len(EFFECTS) + index for index, mode in enumerate(JINGLES)}
JINGLE_SOUNDS = {**JINGLE_SLOTS, codes.ENDLESS_OVER: JINGLE_SLOTS[codes.GAME_OVER]}


def load_track(number: int, track: Track) -> None:
    first = FIRST_TRACK_SOUND + number * len(VOICES)
    for offset, (voice, part) in enumerate(zip(VOICES, (track.lead, track.bass, track.drums))):
        pyxel.sounds[first + offset].mml(f"T{track.tempo} {voice} L8 {part}")
    pyxel.musics[number].set(*([first + offset] for offset in range(len(VOICES))))


def load_sounds() -> None:
    for slot, (_, code) in enumerate(EFFECTS):
        pyxel.sounds[slot].mml(code)
    for mode, code in JINGLES.items():
        pyxel.sounds[JINGLE_SLOTS[mode]].mml(code)
    for number, track in enumerate(TRACKS):
        load_track(number, track)


def floor_track(ram: Memory) -> int:
    return THRONE_TRACK if floor_of(ram).king is not None else tower_of(ram).theme + 1


def cue_music(ram: Memory) -> None:
    mode = ram[MODE]
    for channel in MUSIC_CHANNELS:
        pyxel.stop(channel)
    if mode in (codes.TITLE, codes.WIN):
        pyxel.playm(TITLE_TRACK, loop=True)
    elif mode == codes.PLAY:
        pyxel.playm(floor_track(ram), loop=True)
    elif mode in JINGLE_SOUNDS:
        pyxel.play(EFFECT_CHANNEL, JINGLE_SOUNDS[mode])


def play_sound(ram: bytes) -> None:
    events = word(ram, SOUND_EVENTS)
    if events & codes.MUSIC:
        cue_music(ram)
    for slot, (event, _) in enumerate(EFFECTS):
        if events & event:
            pyxel.play(EFFECT_CHANNEL, slot)
            return
