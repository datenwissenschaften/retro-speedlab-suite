from retrospeedlab.games.goose_joust.pond import guarded, joust, millpond
from retrospeedlab.games.goose_joust.tub import room, row
from retrospeedlab.games.goose_joust.yard import honk_line, promise, tub
from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Shot

HONK_CUE = "T120 Q90 @2 V72 O4 L8 G B >D4"
INTRO = Cutscene(
    (
        Shot(
            180,
            room,
            (),
            ("ROOM 19, THE YARD POND.", "MABEL AND HER THREE GOSLINGS."),
            "T200 Q100 @3 V60 O5 @ENV1{127,20,0} @GLI1{-1200,20} R4 C8",
        ),
        Shot(
            180,
            row,
            (),
            ("DUMPLING. SPROUT. AND LITTLE WONK,", "WHO STILL SINKS A BIT."),
            "T180 Q100 @1 V56 O6 L16 C R D R E R @GLI1{-2400,30} C4",
        ),
        Shot(
            180,
            tub,
            (),
            ("THE YARD POND IS A TIN BATH.", "WONK NEEDS REAL WATER TO LEARN."),
            "T150 Q100 @2 V60 O6 L32 C R4 R8 C R4 R8 C",
        ),
        Shot(
            190,
            honk_line,
            (),
            ("WHEN MABEL HONKS THREE NOTES,", "THE GOSLINGS FALL IN LINE."),
            f"T120 Q100 R4 {HONK_CUE}",
        ),
        Shot(
            190,
            millpond,
            (),
            ("BUT THE SWAN QUEEN TOOK THE POND.", "HER SIGN SAYS: NO GEESE."),
            "T120 Q100 @1 V80 O3 L8 G E- C2",
        ),
        Shot(
            190,
            promise,
            (),
            ("MABEL PROMISED WONK: THE MILLPOND,", "BEFORE THE FIRST FROST."),
            "T100 Q100 @1 V40 O6 L8 E R C R4 R2 @2 V48 O4 G B >D",
        ),
        Shot(
            180,
            guarded,
            (),
            ("HER RIDERS HOLD THE POND FOR HER.", "SHE RULES IT ALL FROM SWAN KEEP."),
            "T150 Q100 @1 V64 O3 L8 G G R8 E- R8 C4",
        ),
        Shot(
            180,
            joust,
            (),
            ("TAP TO FLAP. LAND ON THEIR HEADS.", "CHASE HER HOME TO SWAN KEEP."),
            "T240 Q100 @3 V40 O6 @ENV1{90,5,0} L16 [C R]8 @2 V110 O5 @GLI1{-900,10} E",
        ),
    ),
    CAPTIONS_BELOW,
)
