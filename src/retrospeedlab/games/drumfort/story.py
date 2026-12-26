from retrospeedlab.games.drumfort import codes
from retrospeedlab.games.drumfort.cellar import bedtime, cellar
from retrospeedlab.games.drumfort.finale import OUTRO
from retrospeedlab.games.drumfort.palette import BRASS, CREAM, INK, PLUM, STEEL
from retrospeedlab.games.drumfort.prologue import hoglets, serenade
from retrospeedlab.games.drumfort.rust import rust_wall
from retrospeedlab.games.drumfort.sheet import FONT
from retrospeedlab.games.drumfort.siege import drum, ferrox
from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, CaptionInk, Cutscene, Shot

CAPTION_INK = CaptionInk(FONT, CREAM, PLUM, INK, BRASS, STEEL)
INTRO = Cutscene(
    (
        Shot(
            190,
            cellar,
            (),
            ("ROOM 4, THE BOILER CELLAR.", "PIM OILS THE LAST PIPE. BEDTIME."),
            "T150 Q100 @1 V40 O6 L16 C R G R O7 C4",
        ),
        Shot(
            190,
            serenade,
            (),
            ("EVERY NIGHT PIM PLAYS HARMONICA", "FOR MRS BRISTLE, THE HEDGEHOG."),
            "T120 Q100 @2 V40 O5 L8 F A O6 C4",
        ),
        Shot(
            180,
            hoglets,
            (),
            ("SHE HAS FOUR HOGLETS.", "TOO SMALL TO RUN. TOO SMALL TO CLIMB."),
            "T90 Q100 @3 V24 O2 @ENV1{40,60,0} C2",
        ),
        Shot(
            200,
            rust_wall,
            (),
            ("TONIGHT THE RUST CAME OVER THE WALL.", "IT EATS EVERY GARDEN IT CAN REACH."),
            "T120 Q100 @3 V110 O1 @GLI1{-600,90} C1",
        ),
        Shot(
            190,
            bedtime,
            (),
            ("PIM WAS SO READY FOR BED.", "HE PUTS THE NIGHTCAP DOWN."),
            "T120 Q100 @2 V50 O5 @GLI1{-1200,60} G2",
        ),
        Shot(
            200,
            drum,
            (),
            ("THE GUNS CANNOT MOVE. THE KEEP CAN.", "CRANK THE DRUM. HOLD THE LANE."),
            "T240 Q100 @3 V80 O3 L16 [C R O4 C R O3]4",
        ),
        Shot(
            200,
            ferrox,
            (),
            ("FERROX DRIVES THE RUST TO THE NEST.", "STOP HIM, AND THE RUST ROLLS BACK."),
            "T120 Q100 @3 V120 O1 @ENV1{127,90,30} C1",
        ),
    ),
    CAPTIONS_BELOW,
)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
