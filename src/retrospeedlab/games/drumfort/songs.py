from dataclasses import dataclass

LEAD_ENVELOPE = "@ENV1{110,24,84}"
DRUM_ENVELOPE = "@ENV2{127,4,0}"
KICK, SNARE, HAT = "O1C", "O4C", "O7C"
MARCH = (KICK, HAT, SNARE, HAT, KICK, HAT, SNARE, KICK)
SWING = (KICK, HAT, HAT, SNARE, HAT, KICK, SNARE, HAT)
FOUNDRY = (KICK, KICK, SNARE, HAT, KICK, KICK, SNARE, SNARE)
DRIFT = (KICK, HAT, HAT, HAT, SNARE, HAT, HAT, HAT)
STORM = (KICK, SNARE, KICK, SNARE, KICK, SNARE, KICK, SNARE)
HAT_VOLUME, HIT_VOLUME = 36, 84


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
    return f"{low}8 {low}8 {high}8 {low}8 {low}8 {high}8 {low}8 {high}8"


def drum_bar(groove: tuple[str, ...]) -> str:
    return " ".join(f"V{HAT_VOLUME if hit == HAT else HIT_VOLUME} {hit}8" for hit in groove)


def lead_mml(song: Song) -> str:
    return f"T{song.tempo} Q82 @{song.lead_tone} V92 {LEAD_ENVELOPE} @VIB1{{24,5,18}} {song.lead}"


def bass_mml(song: Song) -> str:
    return f"T{song.tempo} Q72 @0 V110 " + " ".join(bass_bar(root, song.walking) for root in song.roots)


def drum_mml(song: Song) -> str:
    return f"T{song.tempo} Q60 @3 {DRUM_ENVELOPE} [" + drum_bar(song.groove) + f"]{len(song.roots)}"


TITLE_SONG = Song(
    108,
    0,
    "O5F4 O5A4 O6C4 O5A4 O5B-4 O6D4 O6C2 O5A4 O5G4 O5F4 O5E4 O5G2. R4 "
    "O5F4 O5A4 O6C4 O6F4 O6E4 O6D4 O6C4 O5B-4 O5A4 O5G4 O5E4 O5G4 O5F2. R4",
    ("F", "B-", "F", "C", "F", "C", "C", "F"),
    DRIFT,
    True,
)
MEADOW_SONG = Song(
    140,
    2,
    "O5C8 O5E8 O5G8 O5E8 O5C4 O4G4 O5D8 O5F8 O5A8 O5F8 O5D4 O4B4 "
    "O5E8 O5G8 O6C8 O5G8 O5A4 O5F4 O5G8 O5F8 O5E8 O5D8 O5C4 R4 "
    "O5E8 O5E8 O5F8 O5G8 O5A4 O5G4 O5F8 O5E8 O5D8 O5C8 O4A4 O4B4 "
    "O5C8 O5D8 O5E8 O5F8 O5G8 O5A8 O5B8 O6C8 O6D4 O5B4 O6C2",
    ("C", "G", "F", "C", "F", "G", "C", "G"),
    MARCH,
    False,
)
ORCHARD_SONG = Song(
    126,
    2,
    "O5D4 O5G8 O5A8 O5B4 O5G4 O5A4 O5F+8 O5G8 O5A2 O5B4 O6D8 O5B8 O5A4 O5G4 O5E4 O5F+8 O5G8 O5D2 "
    "O5G8 O5A8 O5B8 O6C8 O6D4 O5B4 O6C4 O5A8 O5B8 O6C4 O5A4 O5B8 O5A8 O5G8 O5F+8 O5E4 O5A4 O5G2. R4",
    ("G", "D", "G", "D", "G", "C", "D", "G"),
    SWING,
    True,
)
FOUNDRY_SONG = Song(
    156,
    1,
    "O4D8 O4D8 O4F8 O4D8 O4A8 O4D8 O4G8 O4F8 O4E8 O4E8 O4G8 O4E8 O5C8 O4E8 O4A8 O4G8 "
    "O4F8 O4F8 O4A8 O4F8 O5D8 O4F8 O5C8 O4A8 O4A8 O4G8 O4F8 O4E8 O4C+4 O4E4 "
    "O5D4 O5C8 O4A8 O5D4 O5F4 O5E4 O5C8 O4G8 O5C4 O5E4 "
    "O5F4 O5D8 O4B-8 O5D4 O5F4 O5E8 O5D8 O5C+8 O4B-8 O4A4 O4C+4",
    ("D", "C", "B-", "A", "D", "C", "B-", "A"),
    FOUNDRY,
    False,
)
MOON_SONG = Song(
    112,
    0,
    "O5A4. O5B8 O6C4 O5B4 O5A4 O5E4 O5G4. O5F8 O5E4. O5F8 O5E4 O5D4 O5C2 O4B2 "
    "O5A4. O5B8 O6C4 O6E4 O6D4 O6C4 O5B4. O5G8 O5A4 O5F4 O5E4 O5D4 O5E2. R4",
    ("A", "C", "A", "E", "F", "G", "D", "E"),
    DRIFT,
    True,
)
STORM_SONG = Song(
    172,
    1,
    "O5E8 O5E8 O5B8 O5E8 O6D8 O5E8 O6C8 O5B8 O5A8 O5A8 O6C8 O5A8 O6E8 O5A8 O6D8 O6C8 "
    "O5B8 O5B8 O6D8 O5B8 O6F+8 O5B8 O6E8 O6D8 O6E4 O6D8 O6C8 O5B4 O5G4 "
    "O5G8 O5A8 O5B8 O6C8 O6D4 O5B4 O6C8 O5B8 O5A8 O5G8 O5F+4 O5A4 "
    "O5G8 O5F+8 O5E8 O5D+8 O5E4 O5G4 O5F+4 O5D+4 O5E2",
    ("E", "A", "B", "E", "G", "D", "C", "B"),
    STORM,
    False,
)
HEART_SONG = Song(
    150,
    1,
    "O4C8 O4C8 O4E-8 O4C8 O4G8 O4C8 O4F+8 O4G8 O4A-8 O4A-8 O5C8 O4A-8 O5E-8 O4A-8 O5D8 O5C8 "
    "O4B-8 O4B-8 O5D8 O4B-8 O5F8 O4B-8 O5E-8 O5D8 O5C4 O4B-8 O4A-8 O4G4 O4B4 "
    "O5C4. O5D8 O5E-4 O5G4 O5A-4 O5G8 O5F8 O5E-4 O5C4 "
    "O5D4 O5E-8 O5F8 O5G4 O5B-4 O5A-8 O5G8 O5F8 O5E-8 O5D4 O4B4",
    ("C", "A-", "B-", "G", "C", "A-", "B-", "G"),
    STORM,
    False,
)
SONGS = (TITLE_SONG, MEADOW_SONG, ORCHARD_SONG, FOUNDRY_SONG, MOON_SONG, STORM_SONG, HEART_SONG)

CLEAR_JINGLE = (
    "T150 Q90 @2 V100 O5C16 O5E16 O5G16 O6C16 O5A16 O6C16 O6F16 O6A16 O6G4. R8",
    "T150 Q80 @0 V112 O3C4 O3F4 O3G4. R8",
    "T150 Q60 @3 V90 O1C8 O4C8 O1C8 O4C8 O7C4. R8",
)
WIN_JINGLE = (
    "T126 Q90 @2 V100 O5C8 O5C8 O5C8 O5F4. O5E8 O5F8 O5G8 O5A2 O5G8 O5A8 O6C8 O6F2.",
    "T126 Q80 @0 V112 O3F4 O3F4 O3C4 O3F4 O3A4 O4C4 O3F4 O3C4 O3F2.",
    "T126 Q60 @3 V80 O1C8 O7C8 O4C8 O7C8 O1C8 O7C8 O4C8 O7C8 O1C8 O7C8 O4C8 O7C8 O1C8 O4C8 O1C8 O4C8 O1C2.",
)
OVER_JINGLE = (
    "T96 Q90 @0 V90 O5E4 O5C4 O4A4 O4E4 O4F2.",
    "T96 Q80 @0 V100 O3A2 O3E2 O2F2.",
    "T96 Q60 @3 V60 O1C2 R2 O1C2.",
)
JINGLES = (CLEAR_JINGLE, WIN_JINGLE, OVER_JINGLE)
# Pim's harmonica: the title motif, slow and soft, ending home on F.
HARMONICA = "T96 Q85 @2 V48 @VIB1{12,4,20} O5F4 O5A4 O6C4 O5A4 O5B-4 O6D4 O6C2 O5A4 O5G4 O5F4 O5E4 O5F2."
FANFARE = (
    "T132 Q90 @2 V100 O5F8 O5A8 O6C4 O5A8 O5B-8 O6D4 O6C8 O6D8 O6F2.",
    "T132 Q80 @0 V112 O3F4 O3C4 O3B-4 O3F4 O3C4 O3G4 O3F2",
    "T132 Q60 @3 V80 [O1C8 O7C8 O4C8 O7C8]3 O1C4 O4C4",
)
