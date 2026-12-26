from retrospeedlab.games.embercairn.outro_scenes import ash_tide, homecoming_stove, lonely
from retrospeedlab.games.embercairn.supper import homeward, supper
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, Cutscene, Shot

CALL = Shot(
    230,
    homecoming_stove,
    (),
    ("A LOW CLAY NOTE AT THE DOOR.", "A STREAM OF EMBERS FOLLOWS WICK."),
    "T90 Q100 @0 V60 O3 L2 A",
)
DAWN = Shot(
    180,
    homeward,
    (),
    ("DAWN OVER THE FELLS.", "WARM FEET. FULL BELLY."),
    "T120 Q100 @1 V40 O6 R2 R4 R8 L32 C",
)
OUTRO = Cutscene(
    (
        Shot(
            180,
            ash_tide,
            (),
            ("THE ASH TIDE BURNS DOWN.", "THE EMBERS ARE BANKED."),
            "T240 Q100 @1 V80 O5 L32 CEG>CEG>C4",
        ),
        Shot(
            200,
            lonely,
            (),
            ("SOL SHUFFLES IN. HANDS BLUE.", "THE KITCHEN IS COLD AND DARK."),
            "T150 Q100 @3 V20 O3 L8 C R4 C R2 C",
        ),
        CALL,
        Shot(
            220,
            supper,
            (),
            ("THE STOVE ROARS. SOL WARMS UP.", "HE SERVES WICK THE FIRST BOWL."),
            "T200 Q100 @3 V70 O4 L16 C C+ D D+ E4",
        ),
        DAWN,
    ),
    CAPTIONS_ABOVE,
)
