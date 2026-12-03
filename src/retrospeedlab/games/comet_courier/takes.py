KICK, SNARE, HAT = "@ENV3 O1 C", "@ENV2 O3 C", "@ENV1 O6 C"
DRUM_KIT = "@3 V72 Q100 @ENV1{100,3,0} @ENV2{127,12,0} @ENV3{127,6,0}"
ROCK = f"{KICK}8 {HAT}8 {SNARE}8 {HAT}8 {KICK}8 {KICK}8 {SNARE}8 {HAT}8"
BACKBEAT = f"{KICK}4 {SNARE}4 {KICK}8 {KICK}8 {SNARE}4"
ROLL = f"{KICK}8 {HAT}8 {SNARE}8 {HAT}8 {SNARE}16 {SNARE}16 {SNARE}16 {SNARE}16 {SNARE}8 {SNARE}8"


def bounce(note: str) -> str:
    return f"[O2 {note}8 O3 {note}8]4"


def drive(note: str) -> str:
    return f"O2 {note}8 {note}8 O3 {note}8 O2 {note}8 R8 {note}8 O3 {note}8 O2 {note}8"


def split(first: str, second: str) -> str:
    return f"[O2 {first}8 O3 {first}8]2 [O2 {second}8 O3 {second}8]2"


EXPRESS_LANE = (
    "T156 @1 V88 Q85 @ENV1{127,6,96} @VIB1{36,8,25} L8 "
    "O4 D F+ A >D <A >D F+ A G F+ E D E F+ E C+ <B >D F+ B A F+ D <B A4 >C+4 E4 A4 "
    "[O5 D R D F+ A4 F+ E D R D F+ B4 A F+ G R G B >D4 <B G A4. G F+ E C+ E "
    "D R D F+ A4 F+ E D R D F+ B4 >D C+ <B A G B A G F+ E D2 R4 <A >C+ "
    "O5 B4 >D4 <B A G A A4 >C+4 E4 C+ <A F+4 A4 >C+ <B A F+ B2. R4 "
    "B4 >D4 G4 F+ E E4 C+4 <A4 >C+ E D C+ <B A G F+ E G A2 R A B >C+]2",
    "T156 @0 V120 Q80 L8 "
    f"{bounce('D')} {split('E', 'A')} {bounce('B')} O2 A A A A B B O3 C+ C+ "
    f"[{drive('D')} {drive('B')} {drive('G')} {drive('A')} {drive('D')} {drive('B')} {split('G', 'A')} "
    "O2 D D O3 D O2 D A F+ E C+ "
    f"{bounce('G')} {bounce('A')} {bounce('F+')} {bounce('B')} {bounce('G')} {bounce('A')} {bounce('E')} "
    "O2 A A O3 A O2 A B O3 C+ D E]2",
    f"T156 {DRUM_KIT} L8 [{KICK}4 {HAT}4 {KICK}4 {HAT}4]3 {ROLL} [[{ROCK}]7 {ROLL} [{BACKBEAT}]7 {ROLL}]2",
)
