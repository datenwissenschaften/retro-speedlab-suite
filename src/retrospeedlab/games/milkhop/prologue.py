from retrospeedlab.games.milkhop.bottles import tune
from retrospeedlab.games.milkhop.bridge import drawbridge
from retrospeedlab.games.milkhop.dairy import dairy
from retrospeedlab.games.milkhop.family import hurt
from retrospeedlab.games.milkhop.lifting import lift
from retrospeedlab.games.milkhop.market import closed
from retrospeedlab.games.milkhop.streets import canal, pogo
from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Shot

# The bottles clink Mila's title motif: G E G, then C E G.
CLINK = "T100 Q60 @0 V90 @ENV1{127,8,30} O6 L8 R4 G4 E G C4 E G"


INTRO = Cutscene(
    (
        Shot(
            170,
            dairy,
            (),
            ("ROOM 21, THE DAIRY. MILK DAY.", "FIVE TO SIX. FIVE MINUTES TO MARKET."),
            "T120 Q100 @0 V56 O5 @ENV1{127,20,0} L8 G E C R G2",
        ),
        Shot(
            175,
            hurt,
            (),
            ("DAD BROKE HIS LEG ON TUESDAY.", "30 YEARS, HE NEVER MISSED A ROUND."),
            "T90 Q90 @0 V48 O5 L4 E C O4 A2",
        ),
        Shot(
            170,
            lift,
            (),
            ("TODAY MILA DOES IT ALONE.", "FIRST TIME. EVERY SINGLE STREET."),
            "T200 Q100 @2 V40 O3 @GLI1{1200,40} L4 C",
        ),
        Shot(
            175,
            closed,
            (),
            ("NO MILK AT THE MARKET BY SIX,", "AND THE DAIRY LOSES ITS STALL."),
            "T120 Q100 @3 V24 O6 L8 [C R O5 C R O6]4",
        ),
        Shot(190, tune, (), ("DAD SAYS: LISTEN TO THE BOTTLES.", "THEY CLINK A TUNE WHEN YOU HOP."), CLINK),
        Shot(
            190,
            pogo,
            (),
            ("MILA PROMISED: EVERY BOTTLE.", "BY POGO. IT IS FASTER. MOSTLY."),
            "T240 Q80 @1 V52 O4 @GLI1{1600,10} L16 C G R C G",
        ),
        Shot(
            190,
            canal,
            (),
            ("MIND THE TRAMS. MIND THE SWANS MORE.", "THE MARKET OPENS AT SIX."),
            "T200 Q90 @1 V60 O6 L16 C O5 A O6 C O5 A",
        ),
        Shot(
            200,
            drawbridge,
            (),
            ("THE MARKET IS OVER THE CANAL.", "THE ONLY WAY IN: THE DRAWBRIDGE."),
            "T120 Q100 @2 V60 O2 @GLI1{-600,60} L4 C2",
        ),
    ),
    CAPTIONS_BELOW,
)
