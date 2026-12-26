from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, CAPTIONS_BELOW, CaptionInk, Cutscene, Shot
from retrospeedlab.games.windrung import codes
from retrospeedlab.games.windrung.aloft import rise, winds
from retrospeedlab.games.windrung.epilogue import HOMECOMING, into_eye
from retrospeedlab.games.windrung.palette import GOLD, INK, NIGHT, STEEL, WHITE
from retrospeedlab.games.windrung.prologue import handover, room
from retrospeedlab.games.windrung.reply import HARP_SHOT, alone, reply
from retrospeedlab.games.windrung.school import hall_then_station, stage
from retrospeedlab.games.windrung.sheet import FONT
from retrospeedlab.games.windrung.stormfront import DUSK_SHOT, storm

CAPTION_INK = CaptionInk(FONT, WHITE, NIGHT, INK, GOLD, STEEL)
INTRO = Cutscene(
    (
        Shot(
            170,
            room,
            (),
            ("ROOM 23, THE ROOF BALLOON.", "BRISA FLIES THE AIR POST."),
            "T160 Q100 @1 V40 O5 L16 C E G >C8",
        ),
        Shot(
            180,
            stage,
            (),
            ("NINA IS SEVEN. LAST NIGHT", "SHE WAS THE MOON IN THE PLAY."),
            "T200 Q100 @3 V40 O5 @ENV1{127,6,0} L16 [C R C R8]4",
        ),
        Shot(
            180,
            hall_then_station,
            (),
            ("ONE SEAT STAYED EMPTY. DAD'S.", "HE WORKS AT THE STORM STATION."),
            "T120 Q100 @0 V56 O4 L4 E C",
        ),
        Shot(
            180,
            handover,
            (),
            ("SO SHE WROTE HIM ALL OF IT.", "EVERY LINE. EVEN THE BOW."),
            "T240 Q100 @1 V48 O5 L32 C E G B >C8",
        ),
        Shot(
            190,
            rise,
            (),
            ("BRISA'S BALLOON ONLY GOES UP OR DOWN.", "THE HARP SINGS ON THE RIGHT WIND."),
            "T160 Q60 @0 V96 @ENV1{127,24,24} O5 L16 C E G A G E C8",
        ),
        Shot(
            190,
            storm,
            (),
            ("DAD IS IN THE EYE OF THE STORM.", "ITS WALL OF WIND IS THE ONLY WAY IN."),
            "T120 Q100 @3 V120 O1 @ENV1{127,40,0} L8 C2",
        ),
        DUSK_SHOT,
        Shot(
            170,
            winds,
            (),
            ("ON THE WAY: THE WHOLE TOWN'S POST.", "EVERY MAILBOX, THEN THE EYE."),
            "T200 Q100 @3 V48 O5 @GLI1{-600,30} L8 C4",
        ),
    ),
    CAPTIONS_BELOW,
)
OUTRO = Cutscene(
    (
        Shot(
            170,
            into_eye,
            (),
            ("INTO THE EYE. AND IN HERE,", "THE STORM IS CALM!"),
            "T240 Q100 @1 V80 O5 L32 CEG>CEG>C4",
        ),
        Shot(
            190,
            alone,
            (),
            ("IN THE STATION, DAD SITS ALONE", "WITH A PHOTO OF NINA."),
            "T150 Q100 @0 V40 O5 @ENV1{127,24,0} R8 L8 [G R4]4",
        ),
        HARP_SHOT,
        Shot(
            220,
            reply,
            (),
            ("THE LAST LETTER LANDS DRY.", "DAD READS IT TWICE. HE WRITES BACK."),
            "T240 Q100 @1 V48 O6 L32 C R C R E8",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
