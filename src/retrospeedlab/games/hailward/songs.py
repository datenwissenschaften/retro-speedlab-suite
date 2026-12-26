from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class Section:
    lead: str
    roots: tuple[str, ...]


@dataclass(slots=True, frozen=True)
class Shanty:
    tempo: int
    tone: str
    groove: str
    verse: Section
    chorus: Section
    form: str


JIG = "O1 C8 O6 C8 O6 C8 O3 C8 O6 C8 O6 C8"
HAUL = "O1 C4. O3 C4."
SWELL = "O1 C8 O6 C16 O6 C16 O6 C8 O3 C8 O6 C8 O1 C8"
SQUALL = "O1 C8 O6 C8 O1 C8 O3 C8 O6 C8 O3 C16 O3 C16"
MURK = "O1 C2."

LAMP_ROOM = Shanty(
    96,
    "@1 V52 Q85",
    HAUL,
    Section(
        "O4 D4 F8 A4 G8 F4. E4. D4 F8 A4 O5 C8 O4 B4. A4. A4 O5 D8 O4 A4 G8 F4 E8 D4 E8 F4 G8 A4 F8 D2.",
        ("D", "C", "D", "G", "D", "A", "C", "D"),
    ),
    Section(
        "O4 A4. O5 D4. C4 O4 A8 G4 F8 G4. O5 C4. O4 B4 A8 G4. A4. O5 D4 E8 F4 E8 D4 C8 O4 A4 G8 F4 E8 D2.",
        ("D", "C", "C", "G", "D", "F", "C", "D"),
    ),
    "VVCV",
)
GULLHAVEN_REEL = Shanty(
    132,
    "@1 V58 Q75",
    JIG,
    Section(
        "O4 G8 B8 O5 D8 C8 O4 B8 A8 G4 E8 D4. G8 B8 O5 D8 E8 D8 C8 O4 B4. A4. "
        "G8 B8 O5 D8 C8 O4 B8 A8 G4 B8 O5 D4 C8 O4 B8 A8 G8 A4 F+8 G2.",
        ("G", "C", "G", "D", "G", "C", "D", "G"),
    ),
    Section(
        "O5 D4. E4 D8 C4 O4 B8 A4. B4 O5 C8 D4 O4 B8 A4. D4. O5 D4. E8 F+8 G8 D4 O4 B8 O5 C4 O4 A8 B8 A8 G8 A4 F+8 G2.",
        ("D", "C", "G", "D", "G", "C", "D", "G"),
    ),
    "VVCCV",
)
NEEDLE_SWELL = Shanty(
    120,
    "@2 V56 Q80",
    SWELL,
    Section(
        "O4 E4 G8 B4 A8 G4 F+8 E4. D4 F+8 A4 G8 F+4. D4. E4 G8 B4 O5 D8 C4 O4 B8 A4 G8 F+4 G8 A4 F+8 E2.",
        ("E", "E", "D", "D", "E", "A", "D", "E"),
    ),
    Section(
        "O4 B4. O5 E4. D4 C8 O4 B4. A4. O5 C4. O4 B4 A8 G4 F+8 E4 G8 B4 O5 E8 D4 C8 O4 B4 A8 G4 F+8 D4 F+8 E2.",
        ("E", "G", "A", "B", "E", "A", "D", "E"),
    ),
    "VCVC",
)
SALTCOMBE_JIG = Shanty(
    126,
    "@1 V56 Q70",
    JIG,
    Section(
        "O4 A8 B8 O5 C8 E4 D8 C8 O4 B8 A8 G4. A8 B8 O5 C8 D4 E8 F+4 E8 D4. "
        "E8 D8 C8 O4 B4 A8 G4 A8 B4 G8 A8 O5 C8 E8 D4 O4 B8 A2.",
        ("A", "G", "A", "D", "A", "G", "A", "A"),
    ),
    Section(
        "O5 E4. A4 G8 F+4 E8 D4. E4. G4 F+8 E4 D8 C4. D4 E8 F+4 G8 A4 G8 E4 C8 D4 O4 B8 G4 B8 A2.",
        ("A", "D", "C", "A", "D", "C", "G", "A"),
    ),
    "VVCV",
)
MURK_HYMN = Shanty(
    84,
    "@2 V48 Q95",
    MURK,
    Section(
        "O4 B2. A4. F+4. G2 F+4 E2. F+4. A4. B4. O5 D4. C+2 O4 A4 B2.",
        ("B", "A", "G", "E", "F+", "B", "A", "B"),
    ),
    Section(
        "O5 D4. E4. F+2. E4. D4. C+2 O4 B4 A4. B4. O5 D2 C+4 O4 A4. F+4. B2.",
        ("D", "F+", "E", "A", "F+", "B", "F+", "B"),
    ),
    "VCV",
)
FLOE_CAROL = Shanty(
    112,
    "@1 V54 Q80",
    SWELL,
    Section(
        "O5 C4 E8 G4 E8 D4 C8 O4 B4. A4 B8 O5 C4 D8 E4. D4. C4 E8 G4 A8 G4 F+8 E4 D8 C4 D8 E4 O4 B8 O5 C2.",
        ("C", "G", "A", "E", "C", "D", "C", "C"),
    ),
    Section(
        "O5 G4. A4. G4 E8 C4. F+4. E4. D4 C8 O4 B4. A4 O5 C8 E4 A8 G4 F+8 E4 D8 E4 D8 C4 O4 B8 O5 C2.",
        ("C", "C", "D", "G", "A", "D", "G", "C"),
    ),
    "VVCV",
)
THUNDER_RUN = Shanty(
    144,
    "@2 V60 Q70",
    SQUALL,
    Section(
        "O4 D8 D8 F8 A4 D8 C8 C8 E8 G4 C8 B-8 A8 G8 F4 E8 D4. A4. "
        "D8 F8 A8 O5 D4 C8 O4 B-8 A8 G8 A4 F8 E8 F8 G8 C+4 E8 D2.",
        ("D", "C", "G", "D", "D", "G", "A", "D"),
    ),
    Section(
        "O5 D4. C4 O4 B-8 A4. F4. G4 A8 B-4 G8 A2. O5 D4. E4 F8 E4 D8 C+4. D4 O4 A8 F4 E8 D2.",
        ("B-", "F", "G", "A", "B-", "A", "D", "D"),
    ),
    "VCVC",
)
CROWN_MARCH = Shanty(
    150,
    "@2 V62 Q75",
    SQUALL,
    Section(
        "O4 C8 E-8 G8 O5 C4 O4 B8 A-4 G8 F4 E-8 D8 F8 A-8 B4 G8 C4. G4. "
        "C8 E-8 G8 O5 E-4 D8 C4 O4 B8 A-4 G8 F8 E-8 D8 O3 B4 O4 D8 C2.",
        ("C", "F", "G", "C", "C", "A-", "G", "C"),
    ),
    Section(
        "O5 C4. O4 B4. A-4. G4. F4 G8 A-4 F8 G2. O5 C4 D8 E-4 C8 D4 O4 B8 G4 B8 O5 C4 O4 A-8 F4 D8 C2.",
        ("A-", "F", "F", "G", "C", "G", "F", "C"),
    ),
    "VCVCC",
)
SONGS = (LAMP_ROOM, GULLHAVEN_REEL, NEEDLE_SWELL, SALTCOMBE_JIG, MURK_HYMN, FLOE_CAROL, THUNDER_RUN, CROWN_MARCH)

EFFECTS = (
    "T240 Q100 @3 V36 O6 L32 C @1 V44 O6 G O7 C",
    "T240 Q100 @3 V96 O5 L64 C O4 G @1 V60 O6 C O7 C O6 G",
    "T200 Q100 @3 V64 O3 @ENV1{100,12,0} L16 C",
    "T200 Q100 @3 V120 O2 @ENV1{127,16,0} L16 C @2 V80 O2 C O1 G",
    "T240 Q100 @2 V90 O3 L32 C O2 C",
    "T120 Q100 @2 V90 O3 @GLI1{-1800,30} L8 C2",
    "T180 Q100 @0 V112 O5 L16 G O6 E4",
    "T240 Q100 @3 V120 O4 @ENV1{127,30,0} L8 C @1 V80 O4 @GLI1{2400,16} C4",
    "T240 Q100 @1 V70 O5 L32 C E G O6 C8",
    "T240 Q100 @3 V100 O4 L32 C @3 V70 O5 C O4 C",
    "T60 Q100 @3 V127 O1 @ENV1{127,60,0} L4 C2",
    "T200 Q100 @3 V110 O3 L32 C O2 C @1 V70 O5 E O4 E",
    "T200 Q100 @1 V80 O6 @GLI1{-2400,20} L8 C4",
    "T240 Q100 @2 V60 O5 L64 C O4 B O5 C",
    "T240 Q100 @2 V50 O2 L32 C C",
)
NIGHT_HORN = "T90 Q100 @2 V80 O2 L4 D2 R8 D8 A4."
CLEAR_BELLS = "T160 Q90 @1 V90 O4 L16 D F A O5 D8 O4 A8 O5 D4"
DARK_FALL = "T90 Q90 @2 V90 O3 L8 A G F E D2"
DAWN_SONG = "T110 Q90 @1 V86 O4 L8 D4 F8 A4 O5 D8 C+4 O4 A8 O5 E4. D2."
OVER_TOLL = "T80 Q90 @2 V90 O4 L8 E D C O3 A2"
# Meg's horn: the first three notes of the lamp room theme, Maud's motif.
HORN = "T150 Q90 @2 V100 O3 L4 R4 D F A2"
# The motif again, but it climbs on to the high D instead of stopping at A.
HOMECOMING_FANFARE = (
    "T120 Q90 @1 V80 O4 L8 D4 F A4 O5 D2. R4",
    "T120 Q95 @0 V100 O2 L4 D A G A D2. R4",
    "T120 Q60 @3 V50 L4 O1C O6C O3C O6C O1C2. R4",
)
