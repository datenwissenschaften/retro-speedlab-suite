from retrospeedlab.games.quilt_night import codes
from retrospeedlab.games.quilt_night.clockwork import CUCKOO_SHOT, stitching
from retrospeedlab.games.quilt_night.epilogue import HOMECOMING, sewn
from retrospeedlab.games.quilt_night.keepsakes import bare_quilt, cushion, gold_thread, photo
from retrospeedlab.games.quilt_night.palette import CREAM, GOLD, INK, NIGHT, SILVER
from retrospeedlab.games.quilt_night.sewing import arrival, dreaming, moths, room, shelf
from retrospeedlab.games.quilt_night.sheet import FONT
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, CAPTIONS_BELOW, CaptionInk, Cutscene, Shot

CAPTION_INK = CaptionInk(FONT, CREAM, INK, NIGHT, GOLD, SILVER)
INTRO = Cutscene(
    (
        Shot(
            180,
            room,
            (),
            ("ROOM 16, THE SEWING ROOM.", "GRAN WINNIE DOZED OFF MID-QUILT."),
            "T120 Q100 @0 V40 O4 L4 E R G R",
        ),
        Shot(
            180,
            photo,
            (),
            ("THE QUILT IS FOR BABY CLEM.", "SHE COMES HOME AT DAWN."),
            "T240 Q100 @1 V40 O6 L32 C E G >C8",
        ),
        Shot(
            180,
            shelf,
            (),
            ("GRAN HAS SEWN ONE FOR EVERY BABY.", "HER HANDS ARE TIRED NOW."),
            "T200 Q100 @3 V30 O5 L16 C R C R C R C",
        ),
        Shot(
            180,
            bare_quilt,
            (),
            ("SEVEN BLOCKS ARE STILL UNSEWN.", "THE STAR IN THE MIDDLE IS LAST."),
            "T120 Q100 @0 V50 O5 L8 C R E R G2",
        ),
        Shot(
            180,
            cushion,
            (),
            ("HER NEEDLE, BODKIN, SEWS ON.", "GRAN NEVER LEFT A QUILT UNDONE."),
            "T200 Q100 @1 V60 O5 @GLI1{1200,10} L32 C E G >C8",
        ),
        Shot(
            180,
            moths,
            (),
            ("THE MOTH QUEEN WANTS IT FIRST.", "HER MOTHS LOVE A NICE SOFT QUILT."),
            "T240 Q100 @2 V40 O4 L64 [C D]8",
        ),
        Shot(
            190,
            stitching,
            (),
            ("5:55. AT SIX, THE CUCKOO WAKES GRAN.", "CLOSE A SEAM. KEEP STITCHING."),
            "T120 Q40 @3 V40 O6 L4 C C C C",
        ),
    ),
    CAPTIONS_BELOW,
)
OUTRO = Cutscene(
    (
        Shot(
            170,
            sewn,
            (),
            ("SEVEN BLOCKS SEWN. THE STAR TOO!", "THE MOTH QUEEN FLIES OFF AT DAWN."),
            "T240 Q100 @1 V60 O5 L32 C E G >C E G >C4",
        ),
        Shot(
            180,
            dreaming,
            (),
            ("GRAN DREAMS SHE RAN OUT OF TIME.", "SHE FROWNS IN HER SLEEP."),
            "T60 Q100 @0 V20 O3 L2 C R",
        ),
        CUCKOO_SHOT,
        Shot(
            180,
            gold_thread,
            (),
            ("SHE SEES THE STAR. SHE LAUGHS.", "SHE GIVES BODKIN A GOLD THREAD."),
            "T240 Q100 @1 V48 O6 L32 C R E R G",
        ),
        Shot(
            180,
            arrival,
            (),
            ("A KNOCK. BABY CLEM IS HOME,", "WRAPPED UP IN GRAN'S STAR."),
            "T200 Q100 @3 V80 O3 L16 C R8 C",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
