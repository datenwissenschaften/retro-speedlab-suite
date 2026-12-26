from retrospeedlab.games.floeporter.coldstore import cold_store
from retrospeedlab.games.floeporter.cottage import savings
from retrospeedlab.games.floeporter.crossing import last_boat, shoulders
from retrospeedlab.games.floeporter.skerry import across, breakup
from retrospeedlab.games.floeporter.slides import pushing
from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Shot

INTRO = Cutscene(
    (
        Shot(
            170,
            cold_store,
            (),
            ("ROOM 18, THE COLD STORE.", "ILKA HAS NEVER LOST A CRATE."),
            "T150 Q100 @3 V90 O2 @ENV1{127,8,0} R2 R4 R8 L16 C R8 @1 V48 O6 L32 E G",
        ),
        Shot(
            180,
            across,
            (),
            ("ACROSS THE BAY, ON LITTLE SKERRY,", "LIVES SAMI. HE IS NINE."),
            "T120 Q100 @0 V40 O6 L8 E R B R >E4",
        ),
        Shot(
            180,
            savings,
            (),
            ("HE SAVED A WHOLE YEAR OF COINS", "FOR ONE THING: A FIDDLE."),
            "T240 Q60 @2 V44 O6 R4 L32 [C E G E]6",
        ),
        Shot(
            170,
            last_boat,
            (),
            ("IT CAME ON THE LAST BOAT.", "IN CRATE 12. FRAGILE."),
            "T120 Q100 @3 V110 O2 @ENV1{127,10,0} R4 R8 R16 L8 C",
        ),
        Shot(
            190,
            breakup,
            (),
            ("BUT THE ICE BRIDGE IS GONE.", "AND THE THAW COMES AT DAWN."),
            "T150 Q100 @3 V100 O4 @ENV1{127,6,0} R4 L32 C C <C R16 >C <C <C",
        ),
        Shot(
            180,
            shoulders,
            (),
            ("ILKA PROMISED: EVERY CRATE.", "NOT ONE GOES IN THE SEA."),
            "T140 Q100 @0 V80 O5 L4 E B",
        ),
        Shot(
            180,
            pushing,
            (),
            ("CRATES SLIDE. ICE CRACKS.", "THINK FIRST, THEN PUSH."),
            "T200 Q100 @3 V44 O6 @ENV1{127,24,0} R4 L8 C4",
        ),
    ),
    CAPTIONS_BELOW,
)
