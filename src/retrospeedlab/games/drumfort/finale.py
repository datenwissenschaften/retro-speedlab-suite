from retrospeedlab.games.drumfort.cellar import homecoming
from retrospeedlab.games.drumfort.epilogue import empty_nest, reunion, soft_tune
from retrospeedlab.games.drumfort.scrapyard import scrap
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, Cutscene, Shot

TUNE = Shot(
    190,
    soft_tune,
    (),
    ("HE PLAYS THEIR TUNE, VERY SOFTLY.", "SOMETHING RUSTLES IN THE LEAVES."),
    "T200 Q100 @3 V24 O6 R2 L32 [C R]6",
)
HOMECOMING = Shot(
    180,
    homecoming,
    (),
    ("FIVE GARDENS. FOUR HOGLETS.", "PIM OILS THE DRUM. BEDTIME."),
    "T120 Q100 @1 V40 O6 R2 R4 R8 L32 C",
)
OUTRO = Cutscene(
    (
        Shot(
            190,
            scrap,
            (),
            ("FERROX IS SCRAP.", "THE RUST CREEPS BACK OVER THE WALL."),
            "T200 Q100 @3 V127 O1 @ENV1{127,40,0} C4 O2 C4",
        ),
        Shot(
            200,
            empty_nest,
            (),
            ("THE NEST IS EMPTY. PIM SITS DOWN.", "DID THEY RUN? WAS HE TOO LATE?"),
            "T100 Q100 @0 V30 O4 R4 F2 R2 C2",
        ),
        TUNE,
        Shot(
            220,
            reunion,
            (),
            ("ONE, TWO, THREE, FOUR HOGLETS.", "MRS BRISTLE ROLLS HIM AN APPLE."),
            "T82 Q100 @1 V50 O6 R4 L8 C D E F",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
