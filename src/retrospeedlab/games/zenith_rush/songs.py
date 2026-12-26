from dataclasses import dataclass

EIGHTHS_PER_BAR = 8
LEAD_ENVELOPE = "@ENV1{110,30,80}"
DRUM_ENVELOPE = "@ENV2{127,4,0}"
KICK, SNARE, HAT = "O1C", "O4C", "O7C"
DRIVING = (KICK, HAT, SNARE, HAT, KICK, KICK, SNARE, HAT)
FLOATING = (KICK, HAT, HAT, HAT, SNARE, HAT, HAT, HAT)
MARCHING = (KICK, SNARE, KICK, SNARE, KICK, SNARE, KICK, SNARE)
HAT_VOLUME, HIT_VOLUME = 40, 90


@dataclass(slots=True, frozen=True)
class Song:
    tempo: int
    lead_tone: int
    lead: str
    roots: tuple[str, ...]
    groove: tuple[str, ...]
    walking: bool


def bass_bar(root: str, walking: bool) -> str:
    low, high = f"O2{root}", f"O3{root}"
    if walking:
        return f"{low}4 {high}4 {low}4 {high}4"
    return f"{low}8 {low}8 {high}8 {low}8 {low}8 {low}8 {high}8 {low}8"


def drum_bar(groove: tuple[str, ...]) -> str:
    return " ".join(f"V{HAT_VOLUME if hit == HAT else HIT_VOLUME} {hit}8" for hit in groove)


def lead_mml(song: Song) -> str:
    return f"T{song.tempo} Q85 @{song.lead_tone} V96 {LEAD_ENVELOPE} @VIB1{{30,6,20}} {song.lead}"


def bass_mml(song: Song) -> str:
    return f"T{song.tempo} Q70 @0 V112 " + " ".join(bass_bar(root, song.walking) for root in song.roots)


def drum_mml(song: Song) -> str:
    return f"T{song.tempo} Q60 @3 {DRUM_ENVELOPE} [" + drum_bar(song.groove) + f"]{len(song.roots)}"


TITLE_SONG = Song(
    120,
    2,
    "O5C4 O5E4 O5G4 O6C4 O5B4. O5A8 O5G2 O5A4 O6C4 O6E4 O6D4 O6C2 O5B4 O5A4 "
    "O5F4 O5A4 O6C4 O6F4 O6E4. O6D8 O6C2 O5B4 O6D4 O6G4 O6F4 O6E2 O6D2",
    ("C", "C", "A", "A", "F", "F", "G", "G"),
    FLOATING,
    True,
)
DAWN_SONG = Song(
    150,
    2,
    "O5F+4 O5A8 O6D4 O5A8 O5F+8 O5E8 O5D4. O5E8 O5F+4 O5A4 O5B4 O5A8 O5F+8 O5D4 O5F+8 O5A8 O5B2 R4 O5A8 O5B8 "
    "O6D4 O5B8 O5G8 O5B4 O6D8 O6E8 O6D2 O5B4 O5G4 O5A8 O5B8 O6C+8 O6D8 O6E4 O6C+4 O6E2. R4",
    ("D", "D", "B", "B", "G", "G", "A", "A"),
    DRIVING,
    False,
)
LATTICE_SONG = Song(
    160,
    1,
    "O4A8 O4A8 O5C8 O4A8 O5E8 O4A8 O5D8 O5C8 O4B8 O5C8 O4B8 O4G8 O4A4 R4 "
    "O4F8 O4F8 O4A8 O4F8 O5C8 O4F8 O4G8 O4A8 O5C4 O4A4 O4F4 O4G4 "
    "O4E8 O4G8 O5C8 O4G8 O5E8 O4G8 O5D8 O5C8 O5E4 O5D8 O5C8 O4B4 O4G4 "
    "O4D8 O4G8 O4B8 O5D8 O5G4 O5F8 O5D8 O4G+8 O4B8 O5E4 O4B4 O4G+4",
    ("A", "A", "F", "F", "C", "C", "G", "E"),
    DRIVING,
    False,
)
REEF_SONG = Song(
    132,
    0,
    "O5E4. O5F+8 O5G4 O5B4 O5A4 O5G8 O5F+8 O5E2 O5C+4. O5E8 O5F+4 O5A4 O5G4 O5F+8 O5E8 O5C+2 "
    "O5E4 O5G8 O5E8 O5C4 O4B4 O4A4. O4B8 O5C2 O5D4 O5F+8 O5A8 O6D4 O5A4 O5B2. R4",
    ("E", "E", "A", "A", "C", "C", "D", "D"),
    FLOATING,
    True,
)
STORM_SONG = Song(
    168,
    1,
    "O5C8 O4G8 O5C8 O5E-8 O5D4 O5C4 O4B-8 O5C8 O4G4 R4 O4G8 O4B-8 "
    "O5C8 O4A-8 O5C8 O5E-8 O5F4 O5E-4 O5C2 R8 O4A-8 O4B-8 O5C8 "
    "O5F8 O5C8 O5F8 O5A-8 O5G4 O5F4 O5E-4 O5D4 O5C4 O4A-4 "
    "O4G8 O4B8 O5D8 O5F8 O5E-4 O5D4 O5G2. R4",
    ("C", "C", "A-", "A-", "F", "F", "G", "G"),
    MARCHING,
    False,
)
ORBIT_SONG = Song(
    140,
    2,
    "O5A4 O5B8 O6C8 O5A4 O5F4 O5G4. O5A8 O5E2 O5B4 O6C8 O6D8 O5B4 O5G4 O5A4. O5B8 O5F+2 "
    "O5F4 O5A8 O6D8 O6C4 O5A4 O5G4 O5F8 O5E8 O5D2 O5E4 O5G8 O6C8 O5B4 O5G4 O5A2. R4",
    ("F", "F", "G", "G", "D", "D", "C", "C"),
    FLOATING,
    True,
)
BOSS_SONG = Song(
    176,
    1,
    "O4G8 O4G8 O5D8 O4G8 O5C8 O4G8 O4B-8 O5C8 O5D4 O4B-8 O4G8 O4A4 O4F4 "
    "O4G8 O4G8 O5E-8 O4G8 O5D8 O4G8 O5C8 O5D8 O5E-4 O5D8 O5C8 O4B-4 O4G4 "
    "O4A8 O5C8 O5F8 O5C8 O5A8 O5F8 O5E-8 O5C8 O5D4 O5C4 O4A4 O4F4 "
    "O4F+8 O4A8 O5D8 O5F+8 O5A4 O5F+4 O5G8 O5F+8 O5E-8 O5D8 O5C8 O4B-8 O4A8 O4F+8",
    ("G", "G", "E-", "E-", "F", "F", "D", "D"),
    DRIVING,
    False,
)
ZENITH_SONG = Song(
    168,
    2,
    "O5B4 O6D8 O5B8 O6F+4 O6E8 O6D8 O6C+4 O5B8 O5A8 O5B2 O5G4 O5B8 O6D8 O6G4 O6F+8 O6E8 O6D4 O5B4 O5G4 O5A4 "
    "O5F+4 O5A8 O6D8 O6A4 O6G8 O6F+8 O6E4 O6D8 O6C+8 O5A2 O5A8 O5B8 O6C+8 O6E8 O6A4 O6E4 O6F+2 O5A+4 O6C+4",
    ("B", "B", "G", "G", "D", "D", "A", "F+"),
    MARCHING,
    False,
)
SONGS = (TITLE_SONG, DAWN_SONG, LATTICE_SONG, REEF_SONG, STORM_SONG, ORBIT_SONG, BOSS_SONG, ZENITH_SONG)

CLEAR_JINGLE = (
    "T150 Q90 @1 V100 O5C16 O5E16 O5G16 O6C16 O5G16 O6C16 O6E16 O6G4. R8",
    "T150 Q80 @0 V112 O3C4 O3G4 O4C4. R8",
    "T150 Q60 @3 V90 O1C8 O4C8 O1C8 O4C8 O7C4. R8",
)
WIN_JINGLE = (
    "T132 Q90 @2 V100 O5G8 O5G8 O5G8 O6C4. O5B8 O6C8 O6D8 O6E2 O6D8 O6E8 O6G8 O7C2.",
    "T132 Q80 @0 V112 O3C4 O3C4 O2G4 O3C4 O3E4 O3G4 O3C4 O2G4 O3C2.",
    "T132 Q60 @3 V80 O1C8 O7C8 O4C8 O7C8 O1C8 O7C8 O4C8 O7C8 O1C8 O7C8 O4C8 O7C8 O1C8 O4C8 O1C8 O4C8 O1C2.",
)
OVER_JINGLE = (
    "T100 Q90 @2 V90 O5G4 O5E4 O5C4 O4G4 O4A-2.",
    "T100 Q80 @0 V100 O3C2 O2G2 O2F2.",
    "T100 Q60 @3 V60 O1C2 R2 O1C2.",
)
JINGLES = (CLEAR_JINGLE, WIN_JINGLE, OVER_JINGLE)
# Ada's tin whistle over the radio: the title motif, an octave up.
WHISTLE_TUNE = "T150 Q90 @0 V112 @VIB1{20,6,30} R4 O6C4 O6E4 O6G4 O7C4 O6B4. O6A8 O6G2"
FANFARE = (
    "T132 Q90 @2 V100 O5C8 O5E8 O5G8 O6C4 O5B8 O6C2.",
    "T132 Q80 @0 V112 O3C4 O2G4 O3E4 O3C2.",
    "T132 Q60 @3 V80 O1C8 O7C8 O4C8 O7C8 O1C8 O7C8 O1C2.",
)
