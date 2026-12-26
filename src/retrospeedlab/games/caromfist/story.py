from retrospeedlab.games.caromfist import codes
from retrospeedlab.games.caromfist.chippy import FEAST, bang, closing, flashback, friday, sweeping
from retrospeedlab.games.caromfist.docks import gate, pier, punch, toll
from retrospeedlab.games.caromfist.epilogue import HOMECOMING, room
from retrospeedlab.games.caromfist.palette import BRASS, FOG, INK, NIGHT, WHITE
from retrospeedlab.games.caromfist.sheet import FONT
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, CAPTIONS_BELOW, CaptionInk, Cutscene, Shot

CAPTION_INK = CaptionInk(FONT, WHITE, INK, NIGHT, BRASS, FOG)
INTRO = Cutscene(
    (
        Shot(
            180,
            room,
            (),
            ("ROOM 17, THE HARBOR VIEW.", "TAMSIN TAPES HER KNUCKLES."),
            "T200 Q100 @3 V30 O6 L32 C R C R8 C R C",
        ),
        Shot(
            180,
            friday,
            (),
            ("MA FRY RUNS THE CHIP SHOP.", "FRIDAYS, SHE PLAYS THE ACCORDION."),
            "T100 Q80 @2 V60 @VIB1{10,6,20} R4 O4 L8 E4 G B >C4 <B G",
        ),
        Shot(
            180,
            flashback,
            (),
            ("WHEN TAMSIN WAS SMALL AND BROKE,", "MA FRY FED HER. FOR FREE."),
            "T150 Q100 @1 V40 O5 L16 C E G E C4",
        ),
        Shot(
            180,
            gate,
            (),
            ("THE HARBORMASTER CHAINED THE GATE.", "THE FISH SHIP CANNOT LAND."),
            "T120 Q100 @3 V80 O2 L8 C R C R C2",
        ),
        Shot(
            180,
            closing,
            (),
            ("NO FISH. NO CHIPS. NO FRIDAYS.", "MA FRY PUT HER ACCORDION AWAY."),
            "T80 Q100 @2 V50 O3 L4 G E C2",
        ),
        Shot(
            180,
            toll,
            (),
            ("HIS CREWS AND BOSSES HOLD THE DOCKS.", "NO TOLL, NO WAY THROUGH."),
            "T240 Q100 @1 V40 O6 L64 C R E R C R E",
        ),
        Shot(
            180,
            punch,
            (),
            ("TAMSIN PROMISED MA: BY FRIDAY.", "PUNCH ONE. HIT THREE."),
            "T120 Q100 @3 V100 R4 R8 O2 L16 C R C R C",
        ),
    ),
    CAPTIONS_BELOW,
)
OUTRO = Cutscene(
    (
        Shot(
            180,
            pier,
            (),
            ("OFF THE PIER HE GOES.", "THE CHAINS DROP OFF THE GATE."),
            "T150 Q100 @3 V127 O1 @ENV1{127,90,0} C1",
        ),
        Shot(
            200,
            sweeping,
            (),
            ("FRIDAY. MA FRY SWEEPS A DARK SHOP.", "SHE TURNS THE SIGN TO CLOSED."),
            "T60 Q100 @3 V12 O5 L2 C R C R",
        ),
        Shot(
            180,
            bang,
            (),
            ("BANG. TAMSIN, WITH A CRATE OF FISH.", "THE FIRST ONES OFF THE BOAT."),
            "T120 Q100 @3 V120 R8 O1 L8 C",
        ),
        FEAST,
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
