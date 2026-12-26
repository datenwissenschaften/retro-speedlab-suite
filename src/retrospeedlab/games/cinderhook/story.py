from retrospeedlab.games.cinderhook import codes
from retrospeedlab.games.cinderhook.doorstep import lonely, promise
from retrospeedlab.games.cinderhook.downpour import damp, douse, stranded
from retrospeedlab.games.cinderhook.epilogue import HOMECOMING, crowd
from retrospeedlab.games.cinderhook.midnight import MIDNIGHT, alone
from retrospeedlab.games.cinderhook.palette import BONE, DUSK, FOG, GOLD, INK
from retrospeedlab.games.cinderhook.relight import town
from retrospeedlab.games.cinderhook.rooftops import swing
from retrospeedlab.games.cinderhook.sheet import FONT
from retrospeedlab.games.cinderhook.songs import WHISTLE
from retrospeedlab.games.cinderhook.workshop import late, room
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, CAPTIONS_BELOW, CaptionInk, Cutscene, Shot

CAPTION_INK = CaptionInk(FONT, BONE, DUSK, INK, GOLD, FOG)
INTRO = Cutscene(
    (
        Shot(
            170,
            room,
            (),
            ("ROOM 7 HAS NO CEILING.", "THAT IS FLICK. AND HER FIREWORKS."),
            "T160 Q100 @1 V40 O5 L16 C E G >C8",
        ),
        Shot(
            180,
            lonely,
            (),
            ("ARLO MOVED HERE ON MONDAY.", "HE DOES NOT KNOW ANYONE YET."),
            "T120 Q100 @0 V48 O4 L4 E C",
        ),
        Shot(180, promise, (), ("FLICK PROMISED HIM A ROCKET.", "A GREEN ONE THAT WHISTLES HER TUNE."), WHISTLE),
        Shot(
            170,
            late,
            (),
            ("FESTIVAL NIGHT. 11:55.", "FLICK IS LATE. AGAIN."),
            "T200 Q100 @1 V70 O6 L16 [C R C R]4",
        ),
        Shot(
            180,
            douse,
            (),
            ("THE DOUSER SOAKS EVERY LANTERN", "AND EVERY ROCKET IN TOWN."),
            "T120 Q100 @3 V40 O6 L4 C C C C",
        ),
        Shot(
            180,
            swing,
            (),
            ("HER ROPE IS ALSO HER FUSE.", "NEVER LINGER. NEVER LOOK DOWN."),
            "T240 Q100 @3 V40 O6 L32 C O5 C O4 C O3 C",
        ),
        Shot(
            180,
            town,
            (),
            ("LIGHT FIVE DARK ROOFTOPS BY MIDNIGHT.", "ARLO IS WATCHING THE SKY."),
            "T200 Q100 @2 V56 O4 L16 C E G >C",
        ),
        Shot(
            170,
            stranded,
            (),
            ("THE DOUSER SITS ON THE LAUNCH SPIRE.", "ARLO'S ROCKET IS UP THERE TOO."),
            "T160 Q100 @2 V110 O2 L16 C C+ D D+ E4",
        ),
    ),
    CAPTIONS_BELOW,
)
OUTRO = Cutscene(
    (
        Shot(
            180,
            damp,
            (),
            ("THE DOUSER IS DAMP. THE SPIRE IS FREE.", "EVERY LANTERN BURNS AGAIN."),
            "T240 Q100 @1 V70 O5 L32 C E G C E G >C",
        ),
        Shot(
            190,
            alone,
            (),
            ("11:59. ARLO, ALONE ON A WALL.", "HE THINKS SHE FORGOT HIM."),
            "T60 Q20 @3 V24 O6 L4 C R C R",
        ),
        MIDNIGHT,
        Shot(
            190,
            crowd,
            (),
            ("THE KIDS ASK: WHOSE ROCKET IS THAT?", "ARLO'S. HE SAVES FLICK A SEAT."),
            "T240 Q100 @1 V60 O5 L32 C E G E C E G >C8",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
