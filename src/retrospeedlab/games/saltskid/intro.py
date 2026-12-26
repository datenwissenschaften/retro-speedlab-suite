from retrospeedlab.games.saltskid.prologue import hush, laughed, singing, workshop
from retrospeedlab.games.saltskid.rivalry import champion, slide, vow
from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Shot

HUSH = Shot(
    180,
    hush,
    (),
    ("ROSA SMILED. BUT SINCE THEN", "SHE SEWS WITHOUT SINGING."),
    "T90 Q100 @0 V36 O4 @ENV1{127,30,0} L2 C",
)
VOW = Shot(
    180,
    vow,
    (),
    ("PELL PROMISED: THOSE RAGS WIN THE CUP.", "SIX RACES TOMORROW. WIN OR GO HOME."),
    "T200 Q100 @3 V90 O5 @ENV1{127,4,0} L32 C R C",
)
INTRO = Cutscene(
    (
        Shot(
            180,
            workshop,
            (),
            ("ROOM 11. PELL STITCHES A SAIL", "FROM SIX OF HER MUM'S OLD SHIRTS."),
            "T150 Q100 @1 V48 O6 L16 D R F+ R A4",
        ),
        Shot(
            190,
            singing,
            (),
            ("HER MUM ROSA SEWS EVERYONE'S SAILS.", "AND SINGS A SHANTY AS SHE WORKS."),
            "T240 Q100 @3 V40 O5 @ENV1{127,3,0} L32 [C R]8",
        ),
        Shot(
            180,
            laughed,
            (),
            ("THE BRINEMARSHAL SAW THE SAIL.", "HE LAUGHED. HE CALLED IT RAGS."),
            "T180 Q100 @2 V64 O3 L16 [E R C R]3",
        ),
        HUSH,
        VOW,
        Shot(
            170,
            champion,
            (),
            ("THE BRINEMARSHAL WAITS IN THE LAST:", "THE GRAND FLAT. HE HAS NEVER LOST."),
            "T120 Q100 @3 V72 O4 @ENV1{40,60,0} C2",
        ),
        Shot(
            190,
            slide,
            (),
            ("HER SAIL ONLY FILLS IN A SLIDE.", "SO PELL SLIDES EVERY BEND."),
            "T240 Q100 @3 V64 O4 @GLI1{2400,60} C2",
        ),
    ),
    CAPTIONS_BELOW,
)
