from dataclasses import dataclass

Chord = tuple[str, str, str]
Bar = tuple[str, Chord]

C: Chord = ("C", "E", "G")
D: Chord = ("D", "F+", "A")
E: Chord = ("E", "G+", "B")
F: Chord = ("F", "A", "C")
G: Chord = ("G", "B", "D")
A: Chord = ("A", "C+", "E")
B: Chord = ("B", "D+", "F+")
AM: Chord = ("A", "C", "E")
DM: Chord = ("D", "F", "A")
EM: Chord = ("E", "G", "B")
GM: Chord = ("G", "B-", "D")
BB: Chord = ("B-", "D", "F")

MUSIC_BOX = "@0 V112 Q80 @ENV1{127,10,60}"
OOM_PAH = "@1 V52 Q55"
BRUSH = "@3 V22 Q25"
REST_BAR = "R2."


@dataclass(slots=True, frozen=True)
class Tune:
    tempo: int
    jig: bool
    first: tuple[Bar, ...]
    second: tuple[Bar, ...]
    bridge: tuple[Bar, ...]

    def bars(self) -> tuple[Bar, ...]:
        intro = ((REST_BAR, self.first[0][1]),) * 2
        return intro + self.first + self.second + self.bridge + self.first + self.second


def bass_bar(chord: Chord, jig: bool) -> str:
    root, third, fifth = chord
    if jig:
        return f"O2 {root}4 O3 {fifth}8 O2 {root}4 O3 {third}8"
    return f"O2 {root}4 O3 {third}4 {fifth}4"


def brush_bar(jig: bool) -> str:
    return "O1 C8 R8 O6 C8 O1 C8 R8 O6 C8" if jig else "O1 C8 R8 O6 C8 R8 O6 C8 R8"


def voices(tune: Tune) -> tuple[str, str, str]:
    bars = tune.bars()
    head = f"T{tune.tempo} L8"
    lead = " ".join(melody for melody, _ in bars)
    bass = " ".join(bass_bar(chord, tune.jig) for _, chord in bars)
    brush = " ".join(brush_bar(tune.jig) for _ in bars)
    return f"{head} {MUSIC_BOX} {lead}", f"{head} {OOM_PAH} {bass}", f"{head} {BRUSH} {brush}"


LULLABY = Tune(
    92,
    False,
    (("O4 E4 G4 E4", C), ("O4 D4 C4 D4", G), ("O4 E4 G4 O5 C4", C), ("O4 B2.", G)),
    (("O4 A4 G4 F4", F), ("O4 E4 D4 C4", C), ("O4 D4 E4 D4", G), ("O4 C2.", C)),
    (
        ("O5 C4 O4 B4 A4", C),
        ("O4 G2 E4", EM),
        ("O4 F4 G4 A4", F),
        ("O4 G2.", G),
        ("O5 C4 O4 B4 A4", C),
        ("O4 G2 E4", EM),
        ("O4 D4 E4 F4", G),
        ("O4 G2.", G),
    ),
)
HEARTH_WALTZ = Tune(
    120,
    False,
    (("O4 D4 G4 B4", G), ("O5 D4 O4 B4 G4", G), ("O4 A4 B4 A4", D), ("O4 G2 D4", G)),
    (("O4 E4 G4 O5 C4", C), ("O4 B4 G4 E4", EM), ("O4 D4 F+4 A4", D), ("O4 G2.", G)),
    (
        ("O5 D4 C4 O4 B4", D),
        ("O4 A2 F+4", D),
        ("O4 G4 A4 B4", G),
        ("O5 C2.", C),
        ("O5 D4 C4 O4 B4", D),
        ("O4 A2 O5 D4", D),
        ("O4 B4 A4 F+4", D),
        ("O4 G2.", G),
    ),
)
GEESE_JIG = Tune(
    132,
    True,
    (("O4 D4 F+8 A4 F+8", D), ("O4 G4 B8 A4 F+8", G), ("O4 E4 F+8 G4 E8", A), ("O4 F+4 E8 D4.", D)),
    (("O4 A4 B8 O5 C+4 D8", A), ("O4 B4 A8 G4 F+8", G), ("O4 E4 G8 F+4 E8", A), ("O4 D2.", D)),
    (
        ("O5 D4 C+8 O4 B4 A8", D),
        ("O4 G4 A8 B4 G8", G),
        ("O4 A4 F+8 D4 F+8", D),
        ("O4 E2.", A),
        ("O5 D4 C+8 O4 B4 A8", D),
        ("O4 G4 B8 O5 D4 O4 B8", G),
        ("O4 A4 G8 F+4 E8", A),
        ("O4 D2.", D),
    ),
)
PIN_WALTZ = Tune(
    126,
    False,
    (("O4 A4 O5 C4 E4", AM), ("O5 D4 C4 O4 B4", DM), ("O4 A4 G+4 A4", AM), ("O4 B2 E4", E)),
    (("O4 A4 O5 C4 E4", AM), ("O5 F4 E4 D4", F), ("O5 C4 O4 B4 G+4", E), ("O4 A2.", AM)),
    (
        ("O5 E4 F4 E4", C),
        ("O5 D2 C4", G),
        ("O4 B4 O5 C4 D4", E),
        ("O5 E2.", E),
        ("O5 A4 G4 F4", F),
        ("O5 E2 D4", C),
        ("O5 C4 O4 B4 G+4", E),
        ("O4 A2.", AM),
    ),
)
TIPSY_JIG = Tune(
    138,
    True,
    (("O4 F4 A8 O5 C4 O4 A8", F), ("O4 B-4 G8 E4 G8", C), ("O4 F4 A8 G4 E8", C), ("O4 F2.", F)),
    (("O4 C4 F8 A4 F8", F), ("O4 B-4 O5 D8 C4 O4 B-8", BB), ("O4 A4 G8 F4 E8", C), ("O4 F2.", F)),
    (
        ("O5 C4 O4 A8 F4 A8", F),
        ("O4 B-4 A8 G4 F8", BB),
        ("O4 E4 G8 B-4 G8", C),
        ("O4 A2.", F),
        ("O5 D4 C8 O4 B-4 A8", BB),
        ("O4 G4 A8 B-4 O5 C8", C),
        ("O4 A4 G8 E4 G8", C),
        ("O4 F2.", F),
    ),
)
WINDOW_WALTZ = Tune(
    108,
    False,
    (("O4 E4 G4 B4", EM), ("O5 E2 D4", C), ("O5 C4 O4 B4 A4", AM), ("O4 B2.", B)),
    (("O4 E4 G4 B4", EM), ("O5 E4 F+4 G4", C), ("O5 F+4 E4 D+4", B), ("O5 E2.", EM)),
    (
        ("O5 G4 F+4 E4", G),
        ("O5 D2 O4 B4", G),
        ("O5 C4 D4 E4", C),
        ("O5 D2.", D),
        ("O5 G4 F+4 E4", EM),
        ("O5 D2 C4", AM),
        ("O4 B4 A4 F+4", B),
        ("O4 E2.", EM),
    ),
)
RING_WALTZ = Tune(
    140,
    False,
    (("O5 C4 O4 G4 E4", C), ("O4 F4 A4 O5 C4", F), ("O4 B4 G4 D4", G), ("O4 E4 G4 O5 C4", C)),
    (("O5 E4 D4 C4", C), ("O4 A4 B4 O5 C4", F), ("O5 D4 O4 B4 G4", G), ("O5 C2.", C)),
    (
        ("O5 E4 F4 G4", C),
        ("O5 A2 F4", F),
        ("O5 G4 E4 C4", C),
        ("O5 D2.", G),
        ("O5 E4 F4 G4", C),
        ("O5 A4 B4 O6 C4", F),
        ("O5 B4 G4 D4", G),
        ("O5 C2.", C),
    ),
)
STAR_JIG = Tune(
    152,
    True,
    (("O4 D4 F8 A4 D8", DM), ("O4 C+4 E8 A4 E8", A), ("O4 D4 F8 A4 O5 D8", DM), ("O5 C+2.", A)),
    (("O5 D4 C8 O4 B-4 A8", BB), ("O4 G4 B-8 A4 G8", GM), ("O4 F4 E8 D4 C+8", A), ("O4 D2.", DM)),
    (
        ("O5 F4 E8 D4 C8", DM),
        ("O4 B-4 A8 G4 F8", GM),
        ("O4 E4 G8 B-4 O5 D8", C),
        ("O5 C+2.", A),
        ("O5 D4 F8 A4 F8", DM),
        ("O5 G4 E8 C+4 E8", A),
        ("O5 D4 C+8 O4 A4 C+8", A),
        ("O4 D2.", DM),
    ),
)
TUNES = (LULLABY, HEARTH_WALTZ, GEESE_JIG, PIN_WALTZ, TIPSY_JIG, WINDOW_WALTZ, RING_WALTZ, STAR_JIG)
SONGS = tuple(voices(tune) for tune in TUNES)
TITLE_SONG = 0

DAWN = (
    "T120 L8 @0 V112 Q85 @ENV1{127,16,80} O4 D4 F+8 A4 O5 D8 F+4 E8 D4 O4 A8 B4 O5 C+8 D4 E8 F+2.",
    "T120 L8 @1 V56 Q70 O2 D4 O3 A4 F+4 O2 G4 O3 D4 B4 O2 A4 O3 E4 C+4 O2 D2.",
    "T120 L8 @3 V24 Q25 O1 C8 R8 O6 C8 R8 O6 C8 R8 O1 C8 R8 O6 C8 R8 O6 C8 R8 O1 C8 R8 O6 C8 R8 O6 C8 R8 O1 C2.",
)
DUSK = "T100 L8 @0 V100 Q90 O4 E4 D4 C4 O3 B4 A4 G+4 A2."
# The cuckoo sings the lullaby's first bar, Bodkin's motif, on the stroke of six.
CUCKOO = "T150 L4 @0 V112 Q80 @ENV1{127,10,60} O5 R4 E G E D C D E2."
# The motif again, but it climbs on to the high C instead of settling.
HOMECOMING_FANFARE = (
    "T120 L4 @0 V112 Q85 @ENV1{127,16,80} O5 E G E D C D E G O6 C2.",
    "T120 L4 @1 V56 Q70 O2 C G E G C G E G C2.",
    "T120 L4 @3 V24 Q25 O1 C O6 C O6 C O1 C O6 C O6 C O1 C O6 C O1 C2.",
)

EFFECTS = (
    "T240 Q40 @2 V36 O5 L64 C",
    "T200 Q90 @1 V70 O4 @GLI1{1200,10} L32 C E G O5 C8",
    "T200 Q90 @1 V84 O4 L32 C E G O5 C E G O6 C8",
    "T220 Q80 @0 V90 O6 L32 E C O5 A F O6 C8",
    "T200 Q100 @2 V90 O4 @GLI1{-2400,30} L8 C2",
    "T240 Q80 @0 V70 O6 L32 C O5 C",
    "T240 Q50 @3 V30 O4 L32 C",
    "T200 Q90 @2 V60 O3 @GLI1{-600,10} L16 G C",
    "T240 Q80 @2 V40 O4 @GLI1{1800,20} L16 C",
    "T180 Q90 @1 V80 O5 L16 C E G O6 C8 O5 G O6 C4",
    "T200 Q70 @3 V40 O5 @ENV1{40,40,0} L8 C",
    "T200 Q80 @2 V50 O3 L16 C O2 G",
)
