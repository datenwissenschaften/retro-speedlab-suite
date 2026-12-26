from retrospeedlab.games.deepset import codes
from retrospeedlab.games.deepset.doorframe import mended
from retrospeedlab.games.deepset.epilogue import home
from retrospeedlab.games.deepset.nest import setting
from retrospeedlab.games.deepset.palette import BONE, GOLD, INK, NIGHT, STONE
from retrospeedlab.games.deepset.prologue import INTRO
from retrospeedlab.games.deepset.sheet import FONT
from retrospeedlab.games.deepset.songs import FAINT_MOTIF
from retrospeedlab.games.deepset.wall import quiet, tapping
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, CaptionInk, Cutscene, Shot

CAPTION_INK = CaptionInk(FONT, BONE, NIGHT, INK, GOLD, STONE)
HOMECOMING = Shot(
    200,
    home,
    (),
    ("THE TOWN STANDS.", "THE TEA STAYS IN THE CUP."),
    "T120 Q100 @1 V40 O6 R2 L32 C",
)
OUTRO = Cutscene(
    (
        Shot(
            190,
            setting,
            (),
            ("SET SOLID. CROWN AND ALL.", "THE GROUND STOPS SINKING."),
            "T220 Q100 @0 V100 O3 L32 G >C <G >E8",
        ),
        Shot(
            200,
            quiet,
            (),
            ("IVY LIES AWAKE. THE WALL IS QUIET.", "TAM IS DOWN THE HOLE. NO TAPPING."),
            "T120 Q100 @0 V24 O5 L4 R E",
        ),
        Shot(200, tapping, (), ("THEN, VERY FAINT: TAP, TAP-TAP.", "TAM'S TUNE, ON THE WALL AGAIN."), FAINT_MOTIF),
        Shot(
            210,
            mended,
            (),
            ("TAM FILLS THE CRACK. MARKS SAFE.", "IVY DRAWS ONE MORE: TAM, TALLEST."),
            "T200 Q100 @1 V80 O5 L32 E G >C E8",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
