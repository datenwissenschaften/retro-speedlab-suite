from retrospeedlab.games.hushbeat.city import conducted, hideouts
from retrospeedlab.games.hushbeat.nursery import lullaby, sleepless
from retrospeedlab.games.hushbeat.quickening import quickening
from retrospeedlab.games.hushbeat.workshop import promise, room, silent
from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Shot

INTRO = Cutscene(
    (
        Shot(
            180,
            room,
            (),
            ("ROOM 9. JUNO MENDS LITTLE SONGS.", "TODAY: A TIN BIRD WITH A KEY."),
            "T150 Q80 @1 V50 O6 L8 R4 R8 A. R16 >C E D C <B4",
        ),
        Shot(
            180,
            lullaby,
            (),
            ("IT IS FOR BABY LEO NEXT DOOR.", "HE ONLY SLEEPS TO ONE TUNE."),
            "T120 Q80 @1 V36 O6 L8 R16 A. R16 >C E D C <B4",
        ),
        Shot(
            180,
            conducted,
            (),
            ("BUT THE MAESTRO TOOK THE SONGS.", "NOW THE CITY PLAYS ONLY HIS."),
            "T150 Q70 @2 V56 O3 L8 C C G G A A G4 F F E E D D C4",
        ),
        Shot(
            180,
            silent,
            (),
            ("THE TIN BIRD OPENS ITS BEAK.", "NOTHING. NOT ONE NOTE LEFT."),
            "T240 Q30 @3 V50 O6 L16 C R C R C R C R C R C R",
        ),
        Shot(
            180,
            sleepless,
            (),
            ("THREE NIGHTS. LEO WILL NOT SLEEP.", "NEITHER WILL HIS MUM."),
            "T200 Q100 @1 V36 O5 L16 A G F E R8 A G F E R8 A G F E",
        ),
        Shot(
            200,
            promise,
            (),
            ("JUNO PROMISED: HIS SONG BACK.", "SHE STEPS ON THE BEAT. QUIETLY."),
            "T200 Q30 @3 V40 O6 L4 R1 C C C C C C C",
        ),
        Shot(
            190,
            hideouts,
            (),
            ("HE HID THE SONGS IN SHOPS AND VAULTS.", "LEO'S IS IN HIS CROWN, UP TOP."),
            "T164 Q40 @1 V40 O6 L4 C D E G A R >C2",
        ),
        Shot(
            180,
            quickening,
            (),
            ("EVERY SONG SHE TAKES BACK SPEEDS", "HIS BEAT. HIS GUARDS KEEP UP."),
            "T180 Q40 @1 V44 O5 L4 C. C. C C L8 C C C C C C C C",
        ),
    ),
    CAPTIONS_BELOW,
)
