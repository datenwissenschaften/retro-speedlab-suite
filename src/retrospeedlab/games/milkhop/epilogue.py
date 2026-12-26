from retrospeedlab.games.milkhop.family import waiting
from retrospeedlab.games.milkhop.gift import cap
from retrospeedlab.games.milkhop.homecoming import home
from retrospeedlab.games.milkhop.landing import climb
from retrospeedlab.games.milkhop.market import opened
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, Cutscene, Shot

# The empty bottles clink the whole motif as Mila climbs, one note per step.
CLIMB = Shot(
    240,
    climb,
    (),
    ("THEN THE CLINK OF EMPTY BOTTLES.", "THEIR TUNE, COMING UP THE STAIRS."),
    "T120 Q100 @3 V16 O6 L32 C",
)


HOMECOMING = Shot(
    200,
    home,
    (),
    ("LAST CRATE EMPTY. EVERY STREET DONE.", "LAST BOTTLE: HER OWN BREAKFAST."),
    "T120 Q100 @1 V40 O6 R2 R4 L32 C",
)


OUTRO = Cutscene(
    (
        Shot(
            190,
            opened,
            (),
            ("OVER THE DRAWBRIDGE: MARKET DAY!", "THE MARKET HAS ITS MILK."),
            "T180 Q90 @1 V80 O5 L16 C E G O6 C8 O5 G O6 C4",
        ),
        Shot(
            200,
            waiting,
            (),
            ("DAD WATCHES THE DOOR. 6:05.", "HE CANNOT EVEN PACE. LEG UP."),
            "T120 Q100 @3 V14 O6 L8 C R4 R8 C R4 R8 C R4 R8 C",
        ),
        CLIMB,
        Shot(
            210,
            cap,
            (),
            ("THE STALL IS SAFE. DAD GRINS.", "HE GIVES MILA HIS CAP. FOR KEEPS."),
            "T200 Q90 @1 V60 O5 L16 E G O6 C4",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
