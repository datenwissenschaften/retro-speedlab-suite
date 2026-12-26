from retrospeedlab.games.blinkwisp import codes
from retrospeedlab.games.blinkwisp.darkfall import CORRIDOR_MOVES, SPIRE_MOVES, corridor, gloam, snuffed
from retrospeedlab.games.blinkwisp.epilogue import BLAZE_MOVES, HOME_MOVES, blaze, bloom, home, torch, waiting
from retrospeedlab.games.blinkwisp.palette import BONE, DUSK, GOLD, INK, STONE
from retrospeedlab.games.blinkwisp.prologue import HUM_MOVES, LAB_MOVES, across, lab, lullaby, nightlight
from retrospeedlab.games.blinkwisp.sheet import FONT
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, CAPTIONS_BELOW, CaptionInk, Cutscene, Shot

CAPTION_INK = CaptionInk(FONT, BONE, DUSK, INK, GOLD, STONE)
LULLABY = Shot(
    230,
    lullaby,
    HUM_MOVES,
    ("NELL HUMS HIM THE LAMP SONG.", "SHE PROMISED: NO DARK. NOT EVER."),
    "T120 Q100 @1 V24 O6 L16 E R A",
)
SNUFFED = Shot(
    200,
    snuffed,
    (),
    ("TONIGHT THE WHOLE KEEP WENT DARK.", "AND FEN IS STILL AWAKE."),
    "T200 Q100 @3 V80 O4 @ENV1{127,20,0} L4 C",
)
CORRIDOR = Shot(
    200,
    corridor,
    CORRIDOR_MOVES,
    ("NO SWORD. NO LADDER. ONE WISP.", "THROW IT. THEN BLINK AFTER IT."),
    "T240 Q100 @3 V60 O2 L16 C R C R C R C R @2 V70 O4 L32 CEG>C",
)
GLOAM = Shot(
    200,
    gloam,
    SPIRE_MOVES,
    ("THE GLOAM MOTH DRINKS THE LIGHT.", "IT IS NOT GETTING HIS."),
    "T120 Q100 @3 V120 O1 @ENV1{127,90,30} C1",
)
INTRO = Cutscene(
    (
        Shot(
            180,
            lab,
            LAB_MOVES,
            ("ROOM 2. NELL TRIMS THE LAB'S LAMPS.", "HER WISP SLEEPS IN A JAM JAR."),
            "T150 Q100 @1 V40 O6 L16 E R A R >C4",
        ),
        Shot(
            180,
            across,
            (),
            ("HER BROTHER FEN IS SIX.", "HE IS SCARED OF THE DARK."),
            "T100 Q100 @0 V56 O5 @ENV1{127,30,0} L4 E R8 E",
        ),
        Shot(
            170,
            nightlight,
            (),
            ("THE LAMP ON THE OLD KEEP", "IS HIS NIGHT-LIGHT. EVERY NIGHT."),
            "T200 Q100 @1 V44 O6 L32 C E G >C E G4",
        ),
        LULLABY,
        SNUFFED,
        CORRIDOR,
        GLOAM,
    ),
    CAPTIONS_BELOW,
)
BLOOM = Shot(
    240,
    bloom,
    (),
    ("THE LAMP ON THE HILL GLOWS.", "FEN HUMS THE LAMP SONG. YAWNS."),
    "T160 Q100 @0 V40 O6 L16 C E G >C4",
)
HOMECOMING = Shot(
    200,
    home,
    HOME_MOVES,
    ("PROMISE KEPT. FEN IS ASLEEP.", "NELL PUTS THE WISP IN HER POCKET."),
    "T120 Q100 @1 V40 O6 R2 R4 R8 L32 C",
)
OUTRO = Cutscene(
    (
        Shot(
            170,
            blaze,
            BLAZE_MOVES,
            ("THE GLOAM MOTH GOES HOME HUNGRY.", "NELL CLIMBS TO THE BIG LAMP."),
            "T240 Q100 @1 V80 O5 L32 CEG>CEG>C4",
        ),
        Shot(
            190,
            waiting,
            (),
            ("ACROSS THE HARBOR, ONE WINDOW.", "FEN HAS COUNTED TO 100. TWICE."),
            "T150 Q100 @0 V36 O5 @ENV1{127,24,0} R8 L8 [E R R R]4",
        ),
        BLOOM,
        Shot(
            200,
            torch,
            (),
            ("HE FLASHES HIS TORCH THREE TIMES.", "THAT MEANS: NIGHT NIGHT, NELL."),
            "T128 Q40 @1 V56 O6 L4 R R C C C",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
