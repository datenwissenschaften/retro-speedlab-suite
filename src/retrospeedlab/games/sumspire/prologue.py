from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Shot
from retrospeedlab.games.sumspire.morning import bare, emptied, sharing, stacking, supper
from retrospeedlab.games.sumspire.quest import climbing, king_on_top, puffing

INTRO = Cutscene(
    (
        Shot(
            180,
            sharing,
            (),
            ("ROOM 5, THE PANTRY.", "GLUB SHARES IT WITH A MOUSE, CRUMB."),
            "T200 Q100 @1 V48 O6 L32 C R E R G8",
        ),
        Shot(
            180,
            stacking,
            (),
            ("ALL AUTUMN, CRUMB SAVED UP.", "A SEED HERE. A RAISIN THERE."),
            "T240 Q100 @0 V60 O6 L32 [C R16 E R16]3",
        ),
        # The thimble bell rings the opening of Glub's title tune.
        Shot(
            190,
            supper,
            (),
            ("EVERY SUPPER SHE RINGS A BELL.", "A THIMBLE. GLUB ALWAYS COMES."),
            "T150 Q70 @0 V100 @ENV1{127,20,40} O5 F8 A16 O6 C16 O5 A8 F8",
        ),
        Shot(
            170,
            emptied,
            (),
            ("THIS MORNING: EMPTY SHELVES.", "EVERY LUNCH IN TOWN, GONE TOO."),
            "T120 Q100 @3 V40 O3 @ENV1{127,60,0} C2",
        ),
        Shot(
            180,
            bare,
            (),
            ("FIRST FROST IS IN THREE DAYS.", "CRUMB DOES NOT RING THE BELL."),
            "T100 Q100 @0 V40 O5 L4 A F",
        ),
        Shot(
            190,
            puffing,
            (),
            ("GLUB PROMISED: EVERY SEED BACK.", "AND SHE WILL NOT EAT ONE."),
            "T180 Q100 @1 V80 O3 L32 R4 R8 C E G O4 C E G O5 C E G O6 C4",
        ),
        Shot(
            190,
            climbing,
            (),
            ("A TRAIL OF CRUMBS. UP. WAY UP.", "SMALL THINGS FIRST. THEN BIGGER."),
            "T200 Q100 @0 V72 O4 L16 C R E R G R O5 C4",
        ),
        Shot(
            200,
            king_on_top,
            (),
            ("THE HOARD KING TOOK IT ALL.", "HE IS VERY BIG. GLUB IS NOT. YET."),
            "T120 Q100 @2 V110 O1 @ENV1{127,90,30} C2",
        ),
    ),
    CAPTIONS_BELOW,
)
