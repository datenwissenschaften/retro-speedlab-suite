from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class Song:
    tempo: int
    lead: str
    bass: str
    drums: str


FIFTHS = {"C": "G", "D": "A", "E": "B", "F": "C", "G": "D", "A": "E", "B": "F+", "B-": "F", "E-": "B-", "A-": "E-"}


def bars(pattern: str, *roots: str) -> str:
    return " ".join(pattern.format(root=root, fifth=FIFTHS[root]) for root in roots)


JIG_A = "G B >D< G4 B A F+ D F+4 A G B >D G< B >D< C A F+ G4."
JIG_B = ">D4 C< B4 A G A B >C4< A B >D< G A G E D F+ A G4."
FAIR_DAY = Song(
    132,
    f"O4 L8 {JIG_A} {JIG_A} {JIG_B} {JIG_B}",
    "L8 "
    + bars("O2 {root}4. O2 {fifth}4.", "G", "D", "G", "C", "G", "D", "G", "C", "D", "G", "E", "D", "D", "G", "E", "G"),
    "L8 [O1C O6C O6C O3C O6C O6C]16",
)
WALTZ_A = "F2 A >C2< A B-2 G E2. G2 B- >D2 C< A2 F F2."
WALTZ_END = "F2 A >C2< A B-2 G E2. G2 B- >D2 C< E2 G F2."
WALTZ_B = "A2 B- >C2 D C2< B- A2. G2 A B-2 >C< A2 G F2."
POND_WALTZ = Song(
    108,
    f"O4 L4 {WALTZ_A} {WALTZ_END} {WALTZ_B} {WALTZ_A}",
    "L4 "
    + bars(
        "O2 {root} O3 {root} {root}",
        *("F", "F", "G", "C", "C", "B-", "F", "F"),
        *("F", "F", "G", "C", "C", "B-", "C", "F"),
        *("F", "B-", "F", "F", "C", "C", "C", "F"),
        *("F", "F", "G", "C", "C", "B-", "F", "F"),
    ),
    "L4 [O1C O6C O6C]32",
)
ROUNDS = ">D C< B- A G F E D"
QUEENS = ">D< B- G E >C< A F D"
TITTUMS = ">D< G >C< F B- E A D"
CHANGE_RINGING = Song(
    96,
    f"O4 L8 [[{ROUNDS}]2 [{QUEENS}]2 [{TITTUMS}]2 [{ROUNDS}]2]2",
    "L1 [O2 D D B- B- G A D D]2",
    "[O1C4 R4 O3C4 R8 O6C8]16",
)
REEL_A1 = "D F+ A F+ D F+ A >D< C+ E A E C+ E A >C+<"
REEL_A2 = "B G E G B G E G A F+ D F+ A F+ D F+"
REEL_A4 = "B G E G A F+ E C+ D4 R4"
REEL_B1 = ">D C+ D E F+ E D C+ D< B A B >D< B A F+"
REEL_B2 = "G B >D< B G B >D< B A >C+ E C+< A >C+ E C+<"
REEL_B4 = "G B A G F+ A E C+ D4 R4"
MILL_REEL = Song(
    150,
    f"O4 L16 [{REEL_A1} {REEL_A2} {REEL_A1} {REEL_A4}]2 [{REEL_B1} {REEL_B2} {REEL_B1} {REEL_B4}]2",
    bars("[O2 {root}8 {root}8 O3 {root}8 O2 {root}8]2", *("D", "G", "D", "A") * 4),
    "L8 [O1C O6C O3C O6C]32",
)
SHUFFLE = (
    "A8. >C16 E8. C16< A4 R4",
    "G8. A16 >C8. D16 E4 C4<",
    "A8. >C16 E8. C16< A4 R4",
    "E8. G16 A8. B16 >C4 <A4",
    "D8. F16 A8. F16 D4 R4",
    "C8. D16 F8. G16 A4 F4",
    "A8. >C16 E8. C16< A4 R4",
    "E8. D16 C8. <B16 A2>",
    "B8. G+16 E8. G+16 B4 >D4<",
    "A8. F16 D8. F16 A4 >C4<",
    "E8. C16 <A8. >C16 E4 <A4>",
    "E8. E16 G+8. B16 >D8. C16 <B8. G+16",
)
WALKS = {
    "A": "O2 A8. A16 O3 E8. E16 F+8. F+16 E8. E16",
    "D": "O2 D8. D16 A8. A16 B8. B16 A8. A16",
    "E": "O2 E8. E16 B8. B16 O3 C+8. C+16 O2 B8. B16",
}
ROOFTOP_SHUFFLE = Song(
    120,
    "O4 " + " ".join(SHUFFLE),
    " ".join(WALKS[chord] for chord in "AAAADDAAEDAE"),
    "[O1C8. O6C16 O3C8. O6C16 O1C8. O6C16 O3C8. O6C16]12",
)
VERSE = "D4 D8 D8 E8 F8 G4 G8 A4 G8 F4 E8 D4 C8 D4. R4. A4 A8 A8 B-8 A8 G4 E8 C4 E8 F4 E8 D8 E8 C8 D4. R4."
CHORUS = ">D4< A8 B-4 A8 G4 F8 E4 D8 F4 G8 A4 >C8< D4. <A4.> >D4< A8 B-4 A8 G4 B-8 A4 G8 F4 E8 D8 C+8 E8 D4. R4."
STORM_SHANTY = Song(
    116,
    f"O4 L8 {VERSE} {CHORUS}",
    "L8 "
    + bars(
        "O2 {root}4. {fifth}4.",
        *("D", "G", "F", "D", "F", "C", "A", "D"),
        *("D", "C", "F", "D", "D", "G", "A", "D"),
    ),
    "L8 [O1C R O6C O3C R O6C]16",
)
GALOP_A = "O4 C E- G E- >C< G E- C D F A- F B4 G4 C E- G >C< B- A- G F E- D C <B> C4 R4"
GALOP_B = "O4 E- E- F G A-4 G4 F F G A- B-4 A-4 G >C< B- A- G F E- D C D E- F G4 R4"
GALOP_C = "O5 C <B >C D E-4 C4 D C <B A- G4 >G4 F E- D C <B A- G F E- G >C <B >C4 R4"
SWAN_GALOP = Song(
    168,
    f"L8 {GALOP_A} {GALOP_B} {GALOP_A} {GALOP_C}",
    bars(
        "O2 {root}8 O3 {fifth}8 O2 {root}8 O3 {fifth}8",
        *("C", "C", "F", "G", "C", "F", "G", "C"),
        *("E-", "A-", "F", "B-", "C", "G", "A-", "G"),
        *("C", "C", "F", "G", "C", "F", "G", "C"),
        *("C", "C", "G", "G", "F", "G", "C", "C"),
    ),
    "L8 [O1C O6C O3C O6C]32",
)
# Mabel's three-note honk is the jig's opening, and the outro fanfare grows the jig from it.
HONK_MOTIF = "T120 Q85 @2 V100 O4 L8 R8 G B >D4 R4 <G B >D2"
REPRISE = (
    "T112 Q90 @1 V80 O4 L8 G B >D< G4. B A F+ D4. G B >D G2",
    "T112 Q95 @0 V100 O2 L4 G. D. G. D. G D G2",
    "T112 Q50 @3 V36 L8 [O1C O6C O6C O3C O6C O6C]4",
)
SONGS = (FAIR_DAY, POND_WALTZ, CHANGE_RINGING, MILL_REEL, ROOFTOP_SHUFFLE, STORM_SHANTY, SWAN_GALOP)
TITLE_SONG = 0
