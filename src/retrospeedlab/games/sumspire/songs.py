from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class Track:
    tempo: int
    lead: str
    bass: str
    drums: str


KICK, HAT, SNARE = "O1 C", "O6 C", "O3 C"
BOUNCE = f"[{KICK}8 {HAT}8 {SNARE}8 {HAT}8]16"
SWAY = f"[{KICK}4 {HAT}8 {HAT}8 {SNARE}4 {HAT}4]8"
DRIVE = f"[{KICK}8 {KICK}8 {SNARE}8 {HAT}8 {KICK}8 {HAT}8 {SNARE}8 {HAT}8]8"
MARCH = f"[{KICK}8 {HAT}8 {SNARE}8 {KICK}8 {KICK}8 {HAT}8 {SNARE}8 {HAT}8]8"
CALM = f"[{KICK}4 {SNARE}4]16"


def roots(*notes: str) -> str:
    return " ".join(f"[O2 {note}8 O3 {note}8]4" for note in notes)


def low_roots(*notes: str) -> str:
    return " ".join(f"[O1 {note}8 O2 {note}8]4" for note in notes)


TITLE = Track(
    120,
    "O4 F4 A8 O5 C8 O4 A4 F4 G4 B-8 O5 D8 C2 O4 A4 O5 C8 O4 A8 G4 F4 E8 F8 G8 A8 G2 "
    "F4 A8 O5 C8 F4 E8 D8 C4 O4 B-8 A8 G4 B-4 A8 G8 F8 E8 D4 E4 F2. R4",
    roots("F", "G", "F", "C", "F", "B-", "C", "F"),
    CALM,
)
MOSS = Track(
    144,
    "O4 G8 R8 G8 B8 O5 D4 O4 B4 O5 C8 R8 C8 E8 D4 O4 B4 A8 B8 O5 C8 D8 E8 D8 C8 O4 B8 A4 F+4 D4 R4 "
    "G8 R8 G8 B8 O5 D4 G4 F+8 E8 D8 C8 O4 B4 O5 D4 C8 O4 B8 A8 G8 F+4 A4 G4 D4 G2",
    roots("G", "C", "A", "D", "G", "D", "D", "G"),
    BOUNCE,
)
LANTERN = Track(
    132,
    "O4 D4. F8 A4 O5 D4 C8 O4 B-8 A8 G8 A2 B-4. A8 G4 F4 E8 F8 G8 E8 D2 "
    "D4. F8 A4 O5 D4 F8 E8 D8 C8 D2 O4 B-8 O5 C8 D8 O4 B-8 A4 C+4 D2. R4",
    roots("D", "A", "G", "A", "D", "F", "B-", "D"),
    SWAY,
)
FROST = Track(
    150,
    "O4 E8 G8 B8 O5 E8 D4 O4 B4 C8 E8 G8 O5 C8 O4 B4 G4 A8 O5 C8 E8 A8 G8 F+8 E8 D8 E2 O4 B4 R4 "
    "E8 G8 B8 O5 E8 F+4 G4 A8 G8 F+8 E8 D4 O4 B4 C8 D8 E8 F+8 G4 A4 B2 E2",
    roots("E", "C", "A", "B", "E", "D", "C", "B"),
    BOUNCE,
)
GEARS = Track(
    156,
    "O4 C8 C8 G8 C8 B-8 C8 G8 C8 F8 F8 A8 F8 O5 C8 O4 F8 A8 F8 G8 G8 B8 G8 O5 D8 O4 G8 B8 G8 "
    "O5 C4 O4 B-4 G4 E4 C8 E8 G8 O5 C8 O4 B-8 G8 E8 G8 F8 A8 O5 C8 F8 E8 C8 O4 A8 O5 C8 "
    "D8 O4 B8 G8 B8 O5 D8 F8 E8 D8 C4 O4 G4 O5 C2",
    roots("C", "F", "G", "C", "C", "F", "G", "C"),
    MARCH,
)
EMBER = Track(
    168,
    "O4 A8 A8 O5 C8 O4 A8 O5 E8 O4 A8 O5 D8 C8 O4 B8 B8 O5 D8 O4 B8 O5 F8 O4 B8 O5 E8 D8 "
    "C8 C8 E8 C8 G8 C8 F8 E8 D4 O4 B4 G+4 E4 A8 A8 O5 C8 O4 A8 O5 E8 O4 A8 O5 D8 C8 "
    "F8 E8 D8 C8 O4 B8 A8 G8 F8 E8 F8 G8 A8 B8 O5 C8 D8 E8 A4 E4 O4 A2",
    roots("A", "G", "C", "E", "A", "F", "E", "A"),
    DRIVE,
)
CROWN = Track(
    150,
    "O4 B-4 O5 D4 F4. D8 E-4 G4 F2 D8 E-8 F8 G8 F4 D4 C2. R4 "
    "O4 B-4 O5 D4 F4. B-8 A4 G4 F4 E-4 D8 C8 D8 E-8 F4 A4 B-2. R4",
    roots("B-", "E-", "B-", "F", "B-", "F", "F", "B-"),
    MARCH,
)
THRONE = Track(
    176,
    "O4 C8 C8 E-8 G8 C8 C8 F+8 G8 C8 C8 E-8 G8 A-4 G4 O5 C8 O4 B8 A-8 G8 F8 E-8 D8 E-8 C4 O3 G4 O4 C4 R4 "
    "E-8 E-8 G8 B-8 E-8 E-8 A8 B-8 E-8 E-8 G8 B-8 O5 C4 O4 B-4 A-8 G8 F8 E-8 D8 C8 O3 B8 O4 D8 C2 R2",
    low_roots("C", "C", "A-", "G", "E-", "E-", "A-", "C"),
    DRIVE,
)
TRACKS = (TITLE, MOSS, LANTERN, FROST, GEARS, EMBER, CROWN, THRONE)
TITLE_TRACK = 0
THRONE_TRACK = len(TRACKS) - 1
