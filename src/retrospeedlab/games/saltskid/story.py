from retrospeedlab.games.saltskid import codes
from retrospeedlab.games.saltskid.epilogue import alone, finish, parade
from retrospeedlab.games.saltskid.homecoming import HOME_WALK, home, the_cup
from retrospeedlab.games.saltskid.intro import INTRO
from retrospeedlab.games.saltskid.palette import DUSK, GOLD, INK, SALT, SLATE
from retrospeedlab.games.saltskid.sheet import FONT
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, CaptionInk, Cutscene, Shot

CAPTION_INK = CaptionInk(FONT, SALT, DUSK, INK, GOLD, SLATE)
SHANTY = Shot(
    210,
    parade,
    (),
    ("THEN PELL COMES UP THE STREET", "SINGING ROSA'S SHANTY. LOUD."),
    "T200 Q100 @3 V80 O5 @ENV1{127,6,0} L16 [C R C R8]2",
)
HOMECOMING = Shot(
    180,
    home,
    (HOME_WALK,),
    ("OLD SHIRTS. NEW TROPHY.", "CHAMPION OF THE FLATS."),
    "T120 Q100 @1 V40 O6 R2 R4 R8 L32 D",
)
OUTRO = Cutscene(
    (
        Shot(
            180,
            finish,
            (),
            ("OUTSAILED! THE CHAMP LOOKS BACK.", "THE RAGS CROSS THE LINE FIRST."),
            "T240 Q100 @1 V80 O5 L32 DF+A>DF+A>D4",
        ),
        Shot(
            190,
            alone,
            (),
            ("ROSA HAD TO WORK. NO DAY OFF.", "SHE SEWS ALONE AND WONDERS."),
            "T150 Q100 @0 V36 O5 @ENV1{127,24,0} R8 L8 [A R]6",
        ),
        SHANTY,
        Shot(
            230,
            the_cup,
            (),
            ("PELL HANDS HER MUM THE CUP.", "ROSA SINGS, AND SEWS PELL'S NAME ON."),
            "T120 Q100 @1 V40 O6 R2 L16 D F+ A",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
