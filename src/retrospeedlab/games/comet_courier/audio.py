from dataclasses import dataclass

import pyxel

from retrospeedlab.games.comet_courier import codes, story
from retrospeedlab.games.comet_courier.epilogue import HOMECOMING, KNOCK
from retrospeedlab.games.comet_courier.layout import MODE, MODE_TIMER, SHOT, SOUND_EVENTS
from retrospeedlab.games.comet_courier.maps import DUSK
from retrospeedlab.games.comet_courier.takes import EXPRESS_LANE
from retrospeedlab.games.comet_courier.world import stage_of
from retrospeedlab.games.shared.cutscene import Shot, opens
from retrospeedlab.games.shared.ram import word

EFFECT_CHANNEL = 3
MUSIC_CHANNELS = (0, 1, 2)


@dataclass(slots=True, frozen=True)
class Track:
    tempo: int
    lead: str
    bass: str
    drums: str


EFFECTS: tuple[tuple[int, str], ...] = (
    (codes.DIE, "T200 Q100 @1 V100 O4 @GLI1{-2400,40} L16 B>C<B-A-G-E-C<A-1"),
    (codes.BOSS_HIT, "T240 Q100 @3 V127 O2 @ENV1{127,16,0} C4"),
    (codes.ONE_UP, "T240 Q100 @1 V88 O5 L32 EGEG>CEG>C8"),
    (codes.CHECKPOINT, "T200 Q100 @1 V88 O5 L32 CEG>C16"),
    (codes.HURT, "T240 Q100 @2 V112 O3 @GLI1{-1200,8} L16 C<G8"),
    (codes.SMASH, "T240 Q100 @3 V120 O3 @ENV1{127,20,0} C8"),
    (codes.BLAZE, "T240 Q100 @2 V96 O3 @GLI1{2400,24} L16 C8."),
    (codes.STOMP, "T240 Q100 @1 V100 O3 L32 G>C>G16"),
    (codes.SPRING, "T240 Q100 @0 V112 O3 @GLI1{2400,20} C8"),
    (codes.ORB, "T240 Q100 @1 V80 O5 L32 G>CEG"),
    (codes.DASH, "T240 Q100 @3 V80 O5 @ENV1{96,10,0} C16"),
    (codes.KICK, "T240 Q100 @2 V80 O4 L32 CG"),
    (codes.SHOOT, "T240 Q100 @2 V64 O5 @GLI1{-800,6} C16"),
    (codes.GEM, "T240 Q100 @1 V72 O6 L32 C+F+"),
    (codes.JUMP, "T240 Q100 @2 V80 O3 @GLI1{1600,6} L32 C8"),
)
CLEAR_JINGLE = "T150 Q90 @1 V96 O4 L16 CEGCEG>C8<G8>C4 R4"
OVER_JINGLE = "T100 Q90 @1 V96 O4 L8 GFED C4<G4 C2"
JINGLE_SOUND = len(EFFECTS)
OVER_SOUND = JINGLE_SOUND + 1
FIRST_CUE = {codes.STORY: OVER_SOUND + 1, codes.OUTRO: OVER_SOUND + 1 + len(story.INTRO.shots)}
MUSIC_BOX_SOUND = FIRST_CUE[codes.OUTRO] + len(story.OUTRO.shots)
FIRST_TRACK_SOUND = MUSIC_BOX_SOUND + 1
# The rests hold the tune back until the parcel opens; it is Pip's title motif, played by the music box.
MUSIC_BOX = (
    "T165 Q80 @0 V112 @ENV1{127,24,24} R1 R8 R32 L8 O5 C4 E8 G8 O6 C4. O5 B8 A4 G8 E8 G2 "
    "F4 A8 O6 C8 F4. E8 D4 C8 O5 B8 O6 C2"
)

KICK, HAT, SNARE = "O1 C", "O6 C", "O3 C"
DRIVE = f"[{KICK}8 {HAT}8 {SNARE}8 {HAT}8 {KICK}8 {KICK}8 {SNARE}8 {HAT}8]8"
STRAIGHT = f"[{KICK}8 {HAT}8 {SNARE}8 {HAT}8]16"
HALF = f"[{KICK}4 {SNARE}4]16"
GALLOP = f"[{KICK}8 {KICK}16 {KICK}16 {SNARE}8 {HAT}8]16"


def roots(*notes: str) -> str:
    return " ".join(f"[O2 {note}8 O3 {note}8]4" for note in notes)


def low_roots(*notes: str) -> str:
    return " ".join(f"[O1 {note}8 O2 {note}8]4" for note in notes)


TRACKS = (
    Track(
        126,
        "O4 C4 E8 G8 O5 C4. O4 B8 A4 G8 E8 G2 F4 A8 O5 C8 F4. E8 D4 C8 O4 B8 O5 C2 "
        "O4 C4 E8 G8 O5 C4. D8 E4 D8 C8 O4 A2 F8 G8 A8 B8 O5 C8 D8 E8 F8 G2 R2",
        roots("C", "A", "F", "G", "C", "A", "F", "G"),
        HALF,
    ),
    Track(
        152,
        "O4 G8 B8 O5 D8 O4 B8 O5 G4 F+8 E8 D4 O4 B8 G8 A4 R8 D8 "
        "E8 G8 B8 G8 O5 E4 D8 C8 O4 B4 G8 E8 F+4 R4 "
        "G8 B8 O5 D8 O4 B8 O5 G4 A8 B8 O6 C4 O5 B8 A8 G4 E8 F+8 "
        "G8 F+8 E8 D8 E8 F+8 G8 A8 G2 R4 O4 D4",
        roots("G", "D", "E", "D", "G", "C", "D", "G"),
        STRAIGHT,
    ),
    Track(
        160,
        "O4 A8 R8 A8 O5 C8 R8 E8 D8 C8 O4 B8 R8 G8 B8 R8 O5 D8 C8 O4 B8 "
        "A8 R8 A8 O5 C8 R8 E8 G8 E8 F8 E8 D8 C8 O4 B4 E4 "
        "A8 R8 A8 O5 C8 R8 E8 D8 C8 O4 B8 R8 G8 B8 R8 O5 D8 E8 F8 "
        "E8 D8 C8 O4 B8 A8 G8 F8 E8 A2 R2",
        roots("A", "G", "F", "E", "A", "G", "F", "E"),
        DRIVE,
    ),
    Track(
        138,
        "O3 D8 D8 F8 D8 A8 D8 G+8 A8 D8 D8 F8 D8 O4 C8 O3 B-8 A8 G8 "
        "D8 D8 F8 D8 A8 D8 G+8 A8 B-4 A4 G4 E4 "
        "D8 D8 F8 D8 A8 D8 G+8 A8 D8 D8 F8 D8 O4 D8 C8 O3 B-8 A8 "
        "B-8 A8 G8 F8 E8 F8 G8 E8 D2 R2",
        low_roots("D", "D", "B-", "A", "D", "D", "B-", "A"),
        GALLOP,
    ),
    Track(
        144,
        "O5 F4 A8 O6 C8 O5 A4 F4 G4 B-8 O6 D8 O5 B-4 G4 A4 O6 C8 O5 A8 F4 C4 D8 E8 F8 G8 A2 "
        "F4 A8 O6 C8 O5 A4 F4 G4 B-8 O6 D8 O5 B-4 G4 A8 G8 F8 E8 D8 E8 F8 G8 F2 R2",
        roots("F", "B-", "F", "C", "F", "B-", "C", "F"),
        STRAIGHT,
    ),
    Track(
        170,
        "O4 E8 G8 B8 O5 E8 D8 O4 B8 G8 B8 A8 O5 C8 E8 A8 G8 E8 C8 E8 "
        "O4 B8 O5 D+8 F+8 B8 A8 F+8 D+8 F+8 E8 F+8 G8 A8 B4 O4 B4 "
        "E8 G8 B8 O5 E8 D8 O4 B8 G8 B8 A8 O5 C8 E8 A8 G8 E8 C8 E8 "
        "D+8 F+8 A8 B8 O6 C8 O5 B8 A8 F+8 E2 R4 O4 B4",
        roots("E", "C", "B", "E", "E", "C", "B", "E"),
        DRIVE,
    ),
    Track(
        180,
        "O4 C8 C8 E-8 C8 G8 C8 F+8 G8 C8 C8 E-8 C8 B-8 A-8 G8 F8 "
        "C8 C8 E-8 C8 G8 C8 F+8 G8 A-4 G4 F4 D4 "
        "O5 C8 O4 B8 O5 C8 D8 E-8 D8 C8 O4 B8 A-8 G8 A-8 B8 O5 C4 O4 G4 "
        "A-8 B-8 O5 C8 D8 E-8 F8 G8 B8 O6 C2 R2",
        low_roots("C", "C", "A-", "G", "A-", "F", "G", "C"),
        GALLOP,
    ),
    Track(
        112,
        "O4 C4 E4 G4 O5 C4 O4 B4 G4 O5 D2 C4 O4 A4 F4 A4 G2 R2 C4 E4 G4 O5 C4 D4 E4 F4 D4 E2 D4 O4 B4 O5 C1",
        roots("C", "G", "F", "G", "C", "F", "G", "C"),
        HALF,
    ),
)
FANFARE = Track(
    132,
    "O5 C4 E8 G8 O6 C4. O5 B8 O6 C2",
    "O2 C4 G4 O3 C4 O2 G4 O3 C2",
    f"{KICK}4 {HAT}4 {SNARE}4 {HAT}4 {KICK}2",
)
TITLE_TRACK = 0
WIN_TRACK = len(TRACKS) - 1
STAGE_TRACKS = (1, 2, 3, 4, 5, 6)
VOICES = ("@1 V96 Q85 @ENV1{127,8,100}", "@0 V112 Q95", "@3 V72 Q60 @ENV1{127,4,0}")
FANFARE_SOUND = FIRST_TRACK_SOUND + len(TRACKS) * len(VOICES)
ROOFTOP_TRACK = STAGE_TRACKS[DUSK]


def track_voices(track: Track) -> tuple[str, ...]:
    parts = (track.lead, track.bass, track.drums)
    return tuple(f"T{track.tempo} {voice} L8 {part}" for voice, part in zip(VOICES, parts, strict=True))


TAKE_VOICES = {"current": track_voices(TRACKS[ROOFTOP_TRACK]), "express_lane": EXPRESS_LANE}
TAKES = tuple(TAKE_VOICES)


def load_voices(number: int, voices: tuple[str, ...]) -> None:
    first = FIRST_TRACK_SOUND + number * len(VOICES)
    for offset, voice in enumerate(voices):
        pyxel.sounds[first + offset].mml(voice)
    pyxel.musics[number].set(*([first + offset] for offset in range(len(voices))))


def load_take(take: str) -> None:
    load_voices(ROOFTOP_TRACK, TAKE_VOICES[take])


def load_sounds() -> None:
    for slot, (_, code) in enumerate(EFFECTS):
        pyxel.sounds[slot].mml(code)
    pyxel.sounds[JINGLE_SOUND].mml(CLEAR_JINGLE)
    pyxel.sounds[OVER_SOUND].mml(OVER_JINGLE)
    for mode, cutscene in story.CUTSCENES.items():
        for offset, shot in enumerate(cutscene.shots):
            pyxel.sounds[FIRST_CUE[mode] + offset].mml(shot.cue)
    pyxel.sounds[MUSIC_BOX_SOUND].mml(MUSIC_BOX)
    for offset, voice in enumerate(track_voices(FANFARE)):
        pyxel.sounds[FANFARE_SOUND + offset].mml(voice)
    for number, track in enumerate(TRACKS):
        load_voices(number, track_voices(track))


def cue_music(mode: int, theme: int) -> None:
    for channel in MUSIC_CHANNELS:
        pyxel.stop(channel)
    if mode == codes.TITLE:
        pyxel.playm(TITLE_TRACK, loop=True)
    elif mode == codes.PLAY:
        pyxel.playm(STAGE_TRACKS[theme], loop=True)
    elif mode == codes.WIN:
        pyxel.playm(WIN_TRACK, loop=True)
    elif mode == codes.CLEAR:
        pyxel.play(EFFECT_CHANNEL, JINGLE_SOUND)
    elif mode == codes.GAME_OVER:
        pyxel.play(EFFECT_CHANNEL, OVER_SOUND)


def score(shot: Shot) -> None:
    if shot == KNOCK:
        pyxel.play(MUSIC_CHANNELS[0], MUSIC_BOX_SOUND)
    elif shot == HOMECOMING:
        for channel in MUSIC_CHANNELS:
            pyxel.play(channel, FANFARE_SOUND + channel)


def play_sound(ram: bytes) -> None:
    events = word(ram, SOUND_EVENTS)
    if events & codes.MUSIC:
        cue_music(ram[MODE], stage_of(ram).theme)
    mode = ram[MODE]
    if mode in story.CUTSCENES and opens(story.CUTSCENES[mode], ram[SHOT], ram[MODE_TIMER]):
        pyxel.play(EFFECT_CHANNEL, FIRST_CUE[mode] + ram[SHOT])
        score(story.CUTSCENES[mode].shots[ram[SHOT]])
    for slot, (event, _) in enumerate(EFFECTS):
        if events & event:
            pyxel.play(EFFECT_CHANNEL, slot)
            return
