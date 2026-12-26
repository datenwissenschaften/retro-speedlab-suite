from retrospeedlab.games.hushbeat import codes
from retrospeedlab.games.hushbeat.epilogue import crown, home
from retrospeedlab.games.hushbeat.palette import BONE, DUSK, GOLD, INK, SLATE
from retrospeedlab.games.hushbeat.prologue import INTRO
from retrospeedlab.games.hushbeat.reunion import alone, gift, wind
from retrospeedlab.games.hushbeat.sheet import FONT
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, CaptionInk, Cutscene, Shot

CAPTION_INK = CaptionInk(FONT, BONE, DUSK, INK, GOLD, SLATE)
WINDING = Shot(
    220,
    wind,
    (),
    ("JUNO WINDS THE TIN BIRD.", "IT SINGS. SOFT. A BIT WOBBLY."),
    "T150 Q30 @3 V40 O6 R2. L16 C R C R C R C R",
)
HOMECOMING = Shot(
    200,
    home,
    (),
    ("EVERY WINDOW PLAYS ITS OWN SONG.", "AT LAST: HUSH."),
    "T120 Q100 @1 V40 O6 R2 R4 L32 C",
)
OUTRO = Cutscene(
    (
        Shot(
            190,
            crown,
            (),
            ("JUNO HAS THE CROWN. HE MISSED A BEAT.", "THE SONGS FLY HOME, ONE BY ONE."),
            "T240 Q100 @1 V80 O5 L32 C E G >C E G >C4",
        ),
        Shot(
            200,
            alone,
            (),
            ("NEXT DOOR, MRS AMARO ROCKS LEO.", "SHE HAS NO SONG LEFT TO SING."),
            "T60 Q100 @0 V20 O3 L2 R E",
        ),
        WINDING,
        Shot(
            200,
            gift,
            (),
            ("LEO'S EYES CLOSE. HIS MUM SMILES.", "SHE PRESSES A WARM PIE ON JUNO."),
            "T200 Q80 @1 V40 O6 L16 R1 R2 C E G8",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
