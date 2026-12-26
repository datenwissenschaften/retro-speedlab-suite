from retrospeedlab.games.deepset.below import edge, town
from retrospeedlab.games.deepset.doorframe import birthday, fright
from retrospeedlab.games.deepset.nest import maw
from retrospeedlab.games.deepset.room import room
from retrospeedlab.games.deepset.songs import MOTIF
from retrospeedlab.games.deepset.wall import taps
from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Shot

INTRO = Cutscene(
    (
        Shot(
            190,
            room,
            (),
            ("ROOM 8. TAM PATCHES EVERY CRACK.", "HER OWN FLOOR HAS A NEW SLOPE."),
            "T160 Q100 @1 V40 O5 L16 C E G >C8",
        ),
        Shot(
            180,
            birthday,
            (),
            ("NEXT DOOR LIVES IVY, AGE SEVEN.", "HER DOORFRAME HAS SEVEN MARKS."),
            "T200 Q60 @1 V40 O5 L16 E G E C8",
        ),
        Shot(200, taps, (), ("EVERY NIGHT TAM TAPS A TUNE", "ON THE WALL. IVY TAPS IT BACK."), MOTIF),
        Shot(
            180,
            fright,
            (),
            ("TONIGHT A CRACK RAN UP THE WALL.", "RIGHT THROUGH ALL SEVEN MARKS."),
            "T120 Q100 @3 V120 O1 L8 C2",
        ),
        Shot(
            190,
            town,
            (),
            ("THE WHOLE TOWN SITS ON A HOLE.", "AND THE HOLE IS GETTING HUNGRY."),
            "T120 Q100 @3 V100 O1 L8 C C+ D D+",
        ),
        Shot(
            180,
            edge,
            (),
            ("TAM PROMISED IVY: NO MORE CRACKS.", "GO DOWN AND MAKE IT SOLID."),
            "T240 Q100 @1 V60 O4 L32 C E G >C",
        ),
        Shot(
            190,
            maw,
            (),
            ("THE GRISTMOTHER GNAWS THE GROUND", "OUT FROM UNDER THE TOWN."),
            "T168 Q100 @2 V64 O2 L8 E F E D",
        ),
    ),
    CAPTIONS_BELOW,
)
