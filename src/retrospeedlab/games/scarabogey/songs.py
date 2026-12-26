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


PARTY = Song(
    132,
    "O4 F8 A8 O5 C8 O4 A8 B-4 G4 A8 G8 F8 G8 A4 C4 F8 A8 O5 C8 F8 E4 D4 C8 O4 B-8 A8 G8 F2 "
    "A8 B-8 O5 C4 O4 A4 F4 G8 A8 B-4 G4 E4 F8 G8 A8 B-8 O5 C4 D4 C8 O4 A8 G8 E8 F2",
    roots("F", "C", "F", "C", "F", "C", "B-", "F"),
    BOUNCE,
)
MOSS = Song(
    120,
    "O4 C4 E8 G8 A4 G4 F8 E8 D8 E8 C2 D4 F8 A8 G4 F4 E8 D8 C8 D8 E2 "
    "C4 E8 G8 O5 C4 O4 A4 G8 F8 E8 F8 G4 E4 D8 E8 F8 D8 G4 G4 E8 D8 C8 D8 C2",
    roots("C", "C", "D", "C", "C", "G", "G", "C"),
    CALM,
)
ROSES = Song(
    126,
    "O4 A4 O5 C8 E8 D4 C4 O4 B8 A8 G+8 A8 B2 O5 C4 E8 A8 G4 F4 E8 D8 C8 O4 B8 A2 "
    "F4 A8 O5 C8 O4 B4 A4 G+8 A8 B8 O5 C8 D4 O4 B4 A8 O5 C8 E8 A8 G+4 E4 D8 C8 O4 B8 G+8 A2",
    roots("A", "E", "A", "E", "F", "E", "A", "E"),
    SWAY,
)
LILIES = Song(
    108,
    "O4 F+4. A8 D4 E4 F+8 G8 A8 B8 A2 G4. F+8 E4 D4 E8 F+8 E8 D8 C+2 "
    "D4. F+8 A4 O5 D4 C+8 O4 B8 A8 G8 F+2 E4. F+8 G4 B4 A8 G8 F+8 E8 D2",
    roots("D", "D", "G", "A", "D", "D", "G", "D"),
    SWAY,
)
HERBS = Song(
    144,
    "O4 G8 B8 O5 D8 O4 B8 O5 C8 O4 A8 F+8 D8 G4 B4 A4 D4 E8 G8 B8 G8 A8 F+8 D8 F+8 G2 R4 D4 "
    "B8 O5 D8 G8 D8 E8 C8 O4 A8 O5 C8 D4 O4 B4 O5 C4 O4 A4 G8 A8 B8 O5 C8 D8 C8 O4 B8 A8 G2. R4",
    roots("G", "D", "E", "G", "G", "C", "D", "G"),
    BOUNCE,
)
GRAVEL = Song(
    150,
    "O4 E8 E8 G8 B8 A8 G8 F+8 E8 D8 F+8 A8 F+8 E4 O3 B4 O4 C8 E8 G8 C8 D8 F+8 A8 D8 E4 G4 F+2 "
    "E8 E8 G8 B8 O5 C8 O4 B8 A8 G8 A8 F+8 D8 F+8 G4 E4 C8 D8 E8 F+8 G8 A8 B8 G8 A4 F+4 E2",
    roots("E", "D", "C", "D", "E", "D", "C", "B"),
    DRIVE,
)
GROTTO = Song(
    100,
    "O4 D4 F4 A2 G4 F8 E8 D2 C+4 E4 A2 B-4 A8 G8 A2 D4 F4 O5 D2 C4 O4 B-8 A8 G2 F4 E4 D4 C+4 D2. R4",
    low_roots("D", "B-", "A", "G", "D", "G", "A", "D"),
    CALM,
)
HEAP = Song(
    160,
    "O4 B-8 B-8 O5 D8 F8 O4 B-4 O5 F4 E-8 D8 C8 D8 E-4 C4 D8 D8 F8 B-8 A4 F4 G8 F8 E-8 D8 C2 "
    "O4 B-8 O5 D8 F8 B-8 O6 C4 O5 B-4 A8 G8 F8 E-8 D4 F4 E-8 G8 B-8 G8 F8 E-8 D8 C8 D4 C4 O4 B-2",
    low_roots("B-", "E-", "B-", "F", "B-", "F", "E-", "B-"),
    MARCH,
)
SONGS = (PARTY, MOSS, ROSES, LILIES, HERBS, GRAVEL, GROTTO, HEAP)
TITLE_SONG = 0
# Gran's victory tune is the title motif; the wobble and the sour B are the fifty years on.
KAZOO_TUNE = (
    "T140 Q85 @2 V104 @VIB1{0,5,45} R8 L8 O4 F8 A8 O5 C8 O4 A8 B4 G4 A8 G8 F8 G8 A4 C4 "
    "F8 A8 O5 C8 F8 E4 D4 C8 O4 B8 A8 G8 F2"
)
FANFARE = Song(
    132,
    "O5 F8 A8 O6 C8 O5 A8 B-4 G4 A8 B-8 O6 C4 O5 F2",
    "O2 F4 O3 C4 O2 B-4 G4 O3 C4 O2 C4 F2",
    f"{KICK}4 {HAT}4 {SNARE}4 {HAT}4 {KICK}4 {SNARE}8 {SNARE}8 {KICK}2",
)
