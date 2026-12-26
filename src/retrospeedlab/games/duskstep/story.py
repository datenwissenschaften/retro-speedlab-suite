from retrospeedlab.games.duskstep import codes
from retrospeedlab.games.duskstep.chase import SOCK_MOVES, THEFT_MOVES, socks, theft, trail
from retrospeedlab.games.duskstep.crossing import split
from retrospeedlab.games.duskstep.epilogue import CATCH_MOVES, HOME_MOVES, catch, home
from retrospeedlab.games.duskstep.palette import CREAM, INK, NIGHT, STONE, SUN
from retrospeedlab.games.duskstep.prologue import OPENING
from retrospeedlab.games.duskstep.sheet import FONT
from retrospeedlab.games.duskstep.sorting import SINGING, SORTING
from retrospeedlab.games.duskstep.welcome import RETURN_MOVES, WAIT, WELCOME_MOVES, returned, waiting, welcome
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, CAPTIONS_BELOW, CaptionInk, Cutscene, Shot

CAPTION_INK = CaptionInk(FONT, CREAM, NIGHT, INK, SUN, STONE)
THEFT = Shot(
    170,
    theft,
    THEFT_MOVES,
    ("THEN IT GRABS THE POST BAG,", "AND HER NEW SHOES, AND GOES."),
    "T240 Q100 @2 V80 O5 @GLI1{2400,20} L16 C8 R16 C8",
)
INTRO = Cutscene(
    (
        *OPENING,
        SORTING,
        SINGING,
        THEFT,
        Shot(
            170,
            socks,
            SOCK_MOVES,
            ("NO TIME FOR SHOES.", "VESPER RUNS IN HER SOCKS."),
            "T240 Q100 @3 V40 O4 L32 [C R16]6",
        ),
        Shot(
            170,
            trail,
            SOCK_MOVES,
            ("THE MAGPIE DROPS LETTERS AS IT GOES.", "POST EACH ONE. THEN GET THE PARCEL."),
            "T200 Q100 @1 V40 O6 @GLI1{-1200,16} L16 G R G R G",
        ),
        Shot(
            190,
            split,
            (),
            ("THE STREET RUNS AT NOON AND MIDNIGHT.", "A WALL IN ONE IS AIR IN THE OTHER."),
            "T220 Q80 @2 V56 O5 @GLI1{-1600,8} L32 G>C",
        ),
    ),
    CAPTIONS_BELOW,
)
SONG_BACK = Shot(
    240,
    returned,
    RETURN_MOVES,
    ("THE MAGPIE SINGS HER SONG BACK.", "IT DROPS HER SHOES. AND A BUTTON."),
    "T240 Q100 @3 V30 O5 L64 [C R]6",
)
HOMECOMING = Shot(
    200,
    home,
    HOME_MOVES,
    ("NEW SHOES. FIRST NIGHT: DONE.", "THE BUTTON? THE MAGPIE'S POSTAGE."),
    "T120 Q100 @1 V30 O6 L32 E",
)
OUTRO = Cutscene(
    (
        Shot(
            180,
            catch,
            CATCH_MOVES,
            ("GOT YOU, MAGPIE!", "THE LAST PARCEL IS SAFE."),
            "T240 Q100 @1 V80 O5 L32 CEG>CEG>C4",
        ),
        Shot(
            WAIT,
            waiting,
            (),
            ("5:00. VESPER SITS ON THE STEPS.", "SORE FEET. 23 SHUT DOORS."),
            "T120 Q100 @3 V20 O5 @ENV1{127,6,0} L8 [C R4.]3",
        ),
        SONG_BACK,
        Shot(
            220,
            welcome,
            WELCOME_MOVES,
            ("AT DAWN, 23 DOORS OPEN.", "A CARD ON HER STEP: WELCOME HOME."),
            "T160 Q90 @1 V44 O5 L16 E G+ B >E4",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
