from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class Song:
    lead: tuple[str, ...]
    roots: tuple[str, ...]
    bass: str
    drums: str
    tone: str


TITLE_THEME = Song(
    (
        "a2:3 r:1 c3:2 e3:2 d3:2 c3:2 b2:4",
        "a2:2 r:2 g#2:2 a2:2 c3:4 r:4",
        "f2:3 r:1 a2:2 c3:2 f3:4 e3:2 d3:2",
        "e3:4 d3:2 c3:2 b2:4 g#2:4",
        "a2:3 r:1 c3:2 e3:2 d3:2 c3:2 b2:4",
        "a2:2 r:2 c3:2 e3:2 a3:4 g3:2 e3:2",
        "d3:3 r:1 f3:2 a3:2 g3:2 f3:2 e3:2 d3:2",
        "e3:4 g#3:4 b3:4 r:4",
    ),
    ("a1", "a1", "f1", "e1", "a1", "a1", "d1", "e1"),
    "R.R.F.F.O.O.F.F.",
    "k.h.s.h.k.h.s.hh",
    "p",
)
PAWNSHOP_SWING = Song(
    (
        "d3:2 r:2 f3:2 r:2 a3:2 g3:2 f3:2 e3:2",
        "d3:4 r:2 c#3:2 d3:4 r:4",
        "g2:2 r:2 a#2:2 d3:2 g3:4 f3:2 e3:2",
        "e3:2 c#3:2 a2:4 r:4 a2:2 c#3:2",
        "d3:2 r:2 f3:2 r:2 a3:2 g3:2 f3:2 e3:2",
        "a#2:2 d3:2 f3:2 a#3:2 a3:4 g3:2 f3:2",
        "g3:2 f3:2 e3:2 d3:2 c#3:2 e3:2 g3:4",
        "f3:4 e3:4 d3:4 r:4",
    ),
    ("d1", "d1", "g1", "a1", "d1", "a#1", "g1", "a1"),
    "R.R.O.R.F.R.O.R.",
    "k.h.s.hkk.h.s.h.",
    "s",
)
GALLERY_GLIDE = Song(
    (
        "e3:6 g3:2 b3:4 a3:2 g3:2",
        "e3:4 r:2 g3:2 f#3:4 e3:4",
        "a2:2 c3:2 e3:2 a3:2 g3:4 e3:4",
        "f#3:6 d#3:2 b2:8",
        "e3:2 r:2 e3:2 g3:2 b3:4 c4:2 b3:2",
        "a3:4 g3:2 e3:2 c3:8",
        "a2:2 c3:2 e3:2 g3:2 f#3:2 e3:2 d#3:4",
        "e3:8 r:8",
    ),
    ("e1", "c1", "a1", "b1", "e1", "c1", "a1", "b1"),
    "R...R.F.O...F.R.",
    "k...s..kk.h.s.h.",
    "p",
)
BANK_CLOCKWORK = Song(
    (
        "c3:1 r:1 c3:1 r:1 d#3:1 r:1 g3:2 c4:2 a#3:2 g3:4",
        "g#3:2 g3:2 f3:2 d#3:2 d3:4 r:4",
        "g#2:1 r:1 c3:1 r:1 d#3:2 g#3:2 g3:4 f3:4",
        "g3:2 d3:2 b2:4 r:4 b2:2 d3:2",
        "c3:1 r:1 c3:1 r:1 d#3:1 r:1 g3:2 c4:2 a#3:2 g3:4",
        "d#4:2 d4:2 c4:2 a#3:2 g3:4 d#3:4",
        "f3:2 g#3:2 c4:2 a#3:2 g#3:2 g3:2 f3:4",
        "g3:4 b3:4 d4:4 r:4",
    ),
    ("c1", "c1", "g#1", "g1", "c1", "c1", "f1", "g1"),
    "R.R.R.R.O.O.F.F.",
    "k.hhs.hhk.hhs.hh",
    "s",
)
OPERA_DRAMA = Song(
    (
        "g3:4 a#3:2 d4:2 c4:4 a#3:4",
        "d#3:4 g3:2 a#3:2 a3:8",
        "c3:2 d#3:2 g3:2 c4:2 a#3:4 g3:4",
        "f#3:4 a3:4 d4:8",
        "g3:2 r:2 g3:2 a#3:2 d4:4 d#4:2 d4:2",
        "c4:4 a#3:2 g3:2 d#3:8",
        "c3:2 d#3:2 g3:2 a3:2 a#3:2 a3:2 g3:2 f#3:2",
        "g3:8 r:8",
    ),
    ("g1", "d#1", "c1", "d1", "g1", "d#1", "c1", "d1"),
    "R.F.O.F.R.F.O.F.",
    "k..hs..hk.k.s..h",
    "p",
)
GLASSHOUSE_AIR = Song(
    (
        "a3:2 c4:2 a3:2 f3:2 g3:4 a3:4",
        "c4:6 a#3:2 a3:8",
        "d3:2 f3:2 a3:2 d4:2 c4:4 a3:4",
        "g3:4 e3:4 c3:8",
        "a#2:2 d3:2 f3:2 a#3:2 a3:4 f3:4",
        "d4:4 c4:2 a#3:2 a3:8",
        "g3:2 a#3:2 d4:2 c4:2 a#3:2 a3:2 g3:4",
        "f3:4 a3:4 c4:4 r:4",
    ),
    ("f1", "f1", "d1", "c1", "a#1", "a#1", "g1", "c1"),
    "R..RO..RF..FO..F",
    "k.h.s.h.k.h.s.h.",
    "t",
)
SPIRE_ASCENT = Song(
    (
        "b2:2 d3:2 f#3:2 b3:2 a3:2 f#3:2 d3:4",
        "g3:4 f#3:2 e3:2 d3:4 c#3:4",
        "e3:2 g3:2 b3:2 e4:2 d4:4 b3:4",
        "a#3:4 f#3:4 c#4:8",
        "b3:2 r:2 b3:2 d4:2 f#4:4 e4:2 d4:2",
        "d4:4 b3:2 g3:2 e3:8",
        "e3:2 g3:2 b3:2 c#4:2 d4:2 c#4:2 b3:2 a#3:2",
        "b3:8 f#3:8",
    ),
    ("b1", "g1", "e1", "f#1", "b1", "g1", "e1", "f#1"),
    "R.RRO.R.R.RRO.F.",
    "k.hsk.hsk.hsk.ss",
    "s",
)
MAESTRO_FURY = Song(
    (
        "e3:1 e3:1 g3:1 e3:1 b3:2 e3:2 a3:2 g3:2 f#3:2 d#3:2",
        "e3:2 g3:2 b3:2 e4:2 d4:4 b3:4",
        "c3:1 c3:1 e3:1 c3:1 g3:2 c3:2 f#3:2 e3:2 d3:2 c3:2",
        "d3:2 f#3:2 a3:2 d4:2 c4:2 a3:2 f#3:4",
        "e3:1 e3:1 g3:1 e3:1 b3:2 e3:2 a3:2 g3:2 f#3:2 d#3:2",
        "e4:2 d4:2 b3:2 g3:2 e3:4 g3:4",
        "a3:2 c4:2 e4:2 c4:2 a3:2 g3:2 e3:4",
        "b3:4 d#4:4 f#4:4 r:4",
    ),
    ("e1", "e1", "c1", "d1", "e1", "e1", "a1", "b1"),
    "RRO.RRO.RRO.FFO.",
    "kkhsk.hskkhsk.ss",
    "s",
)
SONGS = (
    TITLE_THEME,
    PAWNSHOP_SWING,
    GALLERY_GLIDE,
    BANK_CLOCKWORK,
    OPERA_DRAMA,
    GLASSHOUSE_AIR,
    SPIRE_ASCENT,
    MAESTRO_FURY,
)

EFFECTS = (
    "T240 Q100 @1 V36 O5 L64 E",
    "T240 Q100 @3 V70 O3 L32 C D E F",
    "T240 Q100 @1 V80 O5 L32 E G >C8",
    "T200 Q100 @1 V90 O4 L32 C E G >C E G >C8",
    "T220 Q100 @0 V80 O3 L32 C G >C8 <G16",
    "T240 Q100 @2 V100 O5 L16 C <A >C <A >C <A >C <A",
    "T240 Q100 @2 V90 O3 L32 C <G <C",
    "T240 Q100 @1 V60 O5 L64 C D E F G A B >C",
    "T240 Q100 @3 V80 O2 L32 C",
    "T240 Q100 @0 V80 O4 L64 C E G >C E G >C E",
    "T200 Q100 @1 V70 O4 L32 G >C E G",
    "T160 Q100 @2 V110 O2 L16 C C+ D D+ E4",
)
CLEAR_JINGLE = (
    "T150 Q90 @1 V80 O4 L16 C E G >C4 <G >C E G2",
    "T150 Q95 @0 V90 O2 L8 C G >C4 <G4 C2",
    "T150 Q60 @3 V40 O5 L16 C R C R C R C C C2",
)
WIN_FANFARE = (
    "T130 Q90 @1 V84 O4 L8 E G >C4 <B >C D E2 D C <B >C2.",
    "T130 Q95 @0 V96 O2 L4 C G A E F G C2.",
    "T130 Q50 @2 V30 O5 L16 [CEGE]4 [FA>C<A]2 [GB>D<B]2 [CEGE]4",
)
# Juno's title motif, sung by the mended tin bird, softly and a bit wobbly: a quarter is 24 frames.
MOTIF = "T150 Q80 @1 V70 @VIB1{0,6,40} O6 L8 R1 R8 A. R16 >C E D C <B4 A R G+ A >C2"
HOMECOMING_FANFARE = (
    "T130 Q90 @1 V84 O5 L8 A. R16 >C+ E D C+ <B4 A R G+ A >C+4 E4 A2",
    "T130 Q95 @0 V96 O2 L4 A E A E D A E E A2",
    "T130 Q50 @2 V30 O5 L16 [C+EAE]10",
)
INTRO_STING = (
    "T180 Q100 @3 V60 O5 L16 C R C R C R C8 R8 @1 V70 O4 G8",
    "T180 Q90 @0 V80 O1 L4 R R R G",
    "T180 Q100 @2 V40 O3 L16 R2 R4 G8",
)
