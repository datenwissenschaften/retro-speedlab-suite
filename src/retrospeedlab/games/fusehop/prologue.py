from retrospeedlab.games.fusehop.birdsong import full_bowl, shaking, song
from retrospeedlab.games.fusehop.mine import blast, tunnel
from retrospeedlab.games.fusehop.workshop import packing, workshop
from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Shot

INTRO = Cutscene(
    (
        Shot(
            180,
            workshop,
            (),
            ("ROOM 20, THE CELLAR WORKSHOP.", "THE WALLS ARE THICK FOR A REASON."),
            "T200 Q100 @3 V80 O3 @ENV1{127,10,0} L16 C R C R8 @2 V40 O6 L32 C E",
        ),
        Shot(
            180,
            song,
            (),
            ("OTTIE'S CANARY, SUNNY, SINGS", "EVERY MORNING. SAME LITTLE TUNE."),
            "T132 Q70 @0 V44 O6 L16 R8 E8GA>C8<AG E8DCD4",
        ),
        Shot(
            190,
            shaking,
            (),
            ("BUT THE LAB HAS SHAKEN ALL WEEK.", "SUNNY HAS NOT SUNG ONE NOTE."),
            "T120 Q100 @3 V110 O1 @ENV1{127,60,20} R4 C2",
        ),
        Shot(
            190,
            full_bowl,
            (),
            ("SHE HIDES HER HEAD UNDER HER WING.", "HER SEED BOWL IS STILL FULL."),
            "T90 Q100 @1 V28 O5 L4 E R2 C R2",
        ),
        Shot(
            180,
            tunnel,
            (),
            ("THE TUNNEL BORER DIGS UNDER THE LAB.", "THAT IS WHAT SHAKES THE CUPS."),
            "T120 Q100 @3 V100 O1 @ENV1{127,90,40} C1",
        ),
        Shot(
            190,
            packing,
            (),
            ("OTTIE PROMISED: BY SUNDAY,", "SUNNY SINGS. SHE PACKS HER JARS."),
            "T200 Q100 @2 V50 O5 L32 R8 G R4. G R4. G",
        ),
        Shot(
            180,
            blast,
            (),
            ("LIGHT IT. STAND CLOSE. FLY.", "THE BLAST IS HER RIDE."),
            "T240 Q100 @3 V40 O6 L64 [C R]12 R8 @3 V120 O2 @ENV1{127,20,0} C4",
        ),
    ),
    CAPTIONS_BELOW,
)
