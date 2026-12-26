from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, Cutscene, Shot
from retrospeedlab.games.sumspire.homecoming import alone, creak, filling, gulped, home

SUPPER_AGAIN = Shot(
    230,
    filling,
    (),
    ("EVERY SEED. CRUMB RINGS THE BELL.", "THE BIGGEST RAISIN GOES TO GLUB."),
    "T240 Q100 @1 V56 O5 L32 C E G O6 C8",
)
HOMECOMING = Shot(
    180,
    home,
    (),
    ("SHELVES FULL. NOT ONE SEED EATEN.", "SUMMIT REACHED."),
    "T120 Q100 @1 V40 O6 R2 R4 R8 L32 C",
)
OUTRO = Cutscene(
    (
        Shot(
            190,
            gulped,
            (),
            ("THE KING WENT DOWN IN ONE GULP.", "OUT ROLLS THE WHOLE HOARD."),
            "T200 Q100 @2 V112 O2 @GLI1{-900,12} L16 C8 O1 G8 R8 @1 V80 O5 L32 C E G O6 C4",
        ),
        Shot(
            200,
            alone,
            (),
            ("BACK IN THE PANTRY, CRUMB WAITS.", "ONE CANDLE. ONE EMPTY BOWL."),
            "T150 Q100 @0 V36 O5 @ENV1{127,24,0} R8 L8 [F R R4]4",
        ),
        Shot(
            200,
            creak,
            (),
            ("THE DOOR CREAKS. A BIG SACK.", "A BIGGER GLUB, OUT OF BREATH."),
            "T200 Q100 @3 V90 O2 @GLI1{600,40} R8 C2",
        ),
        SUPPER_AGAIN,
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
