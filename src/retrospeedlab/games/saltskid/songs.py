from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class Song:
    tempo: int
    lead: str
    bass: str
    drums: str


KICK, HAT, SNARE = "O1 C", "O6 C", "O3 C"
CALM = f"[{KICK}4 {SNARE}4]16"
BOUNCE = f"[{KICK}8 {HAT}8 {SNARE}8 {HAT}8]16"
SWAY = f"[{KICK}4 {HAT}8 {HAT}8 {SNARE}4 {HAT}4]8"
DRIVE = f"[{KICK}8 {KICK}8 {SNARE}8 {HAT}8 {KICK}8 {HAT}8 {SNARE}8 {HAT}8]8"
MARCH = f"[{KICK}8 {HAT}8 {SNARE}8 {KICK}8 {KICK}8 {HAT}8 {SNARE}8 {HAT}8]8"


def roots(*notes: str) -> str:
    return " ".join(f"[O2 {note}8 O3 {note}8]4" for note in notes)


def low_roots(*notes: str) -> str:
    return " ".join(f"[O1 {note}8 O2 {note}8]4" for note in notes)


SUNSET = Song(
    112,
    "O4 F+4 A8 O5 D8 C+4 O4 A4 B4 A8 G8 F+2 E4 F+8 G8 A4 B4 A2 R4 D4 "
    "F+4 A8 O5 D8 E4 F+4 E4 D8 C+8 O4 A2 B4 O5 D8 C+8 O4 B4 A4 A2. R4",
    roots("D", "A", "B", "G", "D", "A", "G", "A"),
    CALM,
)
BASIN = Song(
    150,
    "O4 E8 G8 O5 C8 O4 G8 E8 G8 O5 C4 O4 D8 G8 B8 G8 D8 G8 B4 C8 E8 A8 E8 C8 E8 A4 "
    "F8 A8 O5 C8 O4 A8 G4 E4 E8 G8 O5 C8 E8 D8 C8 O4 G4 B8 O5 D8 G8 D8 O4 B4 G4 "
    "A8 O5 C8 F8 C8 O4 A8 F8 A4 G4 B4 O5 C2",
    roots("C", "G", "A", "F", "C", "G", "F", "G"),
    BOUNCE,
)
PANS = Song(
    156,
    "O4 A8 A8 O5 C8 E8 D8 C8 O4 B8 A8 F8 A8 O5 C8 F8 E4 C4 O4 G8 O5 C8 E8 G8 F8 E8 D8 C8 "
    "O4 B4 G4 B8 O5 D8 G4 O4 A8 A8 O5 C8 E8 A8 G8 E8 C8 F8 E8 D8 C8 O4 A4 F4 "
    "G8 A8 B8 O5 D8 C8 O4 B8 A8 G8 G+4 B4 E2",
    roots("A", "F", "C", "G", "A", "F", "G", "E"),
    DRIVE,
)
GATE = Song(
    144,
    "O4 G8 R8 B8 O5 D8 G4 D4 E8 D8 O4 B8 G8 E4 G4 O5 C8 R8 E8 G8 E4 C4 D8 E8 F+8 E8 D4 O4 A4 "
    "G8 R8 B8 O5 D8 G4 B4 A8 G8 E8 D8 E4 O4 B4 O5 C8 D8 E8 C8 O4 A4 O5 C4 D4 F+4 G2",
    roots("G", "E", "C", "D", "G", "E", "C", "D"),
    BOUNCE,
)
MIRAGE = Song(
    138,
    "O4 E4. G8 B4 A4 G4. E8 C2 D4. G8 B4 O5 D4 D4 O4 A4 F+2 E4. G8 B4 O5 E4 D4 C4 O4 G2 F+4. A8 B4 O5 D+4 E2 O4 B2",
    roots("E", "C", "G", "D", "E", "C", "B", "B"),
    SWAY,
)
TEETH = Song(
    160,
    "O4 F8 F8 A8 O5 C8 F4 C4 O4 E8 G8 O5 C8 O4 G8 E4 C4 D8 F8 A8 O5 D8 C8 O4 A8 F8 D8 "
    "B-8 O5 D8 F8 D8 O4 B-4 A4 F8 A8 O5 C8 F8 A4 F4 E8 D8 C8 O4 B-8 A8 G8 F8 E8 "
    "D8 F8 B-8 O5 D8 C8 O4 B-8 A8 G8 A4 B-4 O5 C2",
    roots("F", "C", "D", "B-", "F", "C", "B-", "C"),
    MARCH,
)
GRAND = Song(
    168,
    "O4 D8 D8 F8 A8 D8 D8 G8 A8 B-8 A8 G8 F8 G4 D4 C8 E8 G8 O5 C8 O4 B-8 A8 G8 E8 "
    "A4 C+4 E4 A4 D8 D8 F8 A8 O5 D4 C4 O4 B-8 O5 D8 F8 D8 C4 O4 A4 "
    "G8 B-8 O5 D8 C8 O4 B-8 A8 G8 E8 F4 E4 D2",
    low_roots("D", "B-", "C", "A", "D", "B-", "G", "A"),
    DRIVE,
)
SONGS = (SUNSET, BASIN, PANS, GATE, MIRAGE, TEETH, GRAND)
TITLE_SONG = 0
