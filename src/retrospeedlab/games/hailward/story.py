from retrospeedlab.games.hailward import codes
from retrospeedlab.games.hailward.epilogue import HORN_SHOT, breaking, counting
from retrospeedlab.games.hailward.harbour import departure, farewell
from retrospeedlab.games.hailward.homecoming import HOMECOMING, stairs
from retrospeedlab.games.hailward.lamp import polish, wick
from retrospeedlab.games.hailward.palette import AMBER, FOAM, GULL, INK, NIGHT
from retrospeedlab.games.hailward.sheet import FONT
from retrospeedlab.games.hailward.squall import crown, hail, late
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, CAPTIONS_BELOW, CaptionInk, Cutscene, Shot

CAPTION_INK = CaptionInk(FONT, FOAM, INK, NIGHT, AMBER, GULL)
INTRO = Cutscene(
    (
        Shot(
            180,
            polish,
            (),
            ("ROOM 15, THE ROOF LAMP.", "MAUD POLISHES THE GLASS. AGAIN."),
            "T240 Q100 @1 V40 O7 L32 D F D F R8 D F",
        ),
        Shot(
            180,
            departure,
            (),
            ("HER DAUGHTER MEG SAILED TODAY.", "HER FIRST TRIP AS SKIPPER."),
            "T160 Q100 @3 V30 O5 L16 C R C R8 C",
        ),
        Shot(
            190,
            farewell,
            (),
            ("MEG TOOTED THE HORN GOODBYE.", "THREE NOTES. THEIR OLD TUNE."),
            "T150 Q90 @2 V90 O3 L4 R4 D F A2",
        ),
        Shot(
            180,
            wick,
            (),
            ("MAUD PROMISED: WHATEVER COMES,", "THE LIGHT WILL BE ON."),
            "T240 Q100 @3 V40 O6 L64 C R C R R2 @1 O5 L8 D A >D4",
        ),
        Shot(
            180,
            late,
            (),
            ("THE HERRING BOATS ARE LATE.", "THE ICE CAME DOWN AT NOON."),
            "T120 Q100 @0 V50 O4 L4 A F D2",
        ),
        Shot(
            190,
            hail,
            (),
            ("NOW THE HAIL COMES DOWN LIKE ROCKS.", "SEVEN SQUALLS. AND MAUD HAS ONE BEAM."),
            "T120 Q100 @3 V110 O1 @ENV1{127,40,0} C2",
        ),
        Shot(
            200,
            crown,
            (),
            ("THE HAILCROWN HURLS THE HAIL.", "ONE BEAM. MELT IT. LIGHT THEM HOME."),
            "T120 Q100 @2 V90 O3 @GLI1{-600,90} D2",
        ),
    ),
    CAPTIONS_BELOW,
)
OUTRO = Cutscene(
    (
        Shot(
            170,
            breaking,
            (),
            ("THE CROWN BREAKS.", "THE STORM ROLLS OUT TO SEA."),
            "T150 Q100 @3 V127 O1 @ENV1{127,90,0} C1",
        ),
        Shot(
            200,
            counting,
            (),
            ("ELEVEN BOATS IN. MAUD COUNTS.", "ONE IS STILL OUT THERE."),
            "T200 Q100 @1 V20 O7 L64 D R D R2 R4 D R D",
        ),
        HORN_SHOT,
        Shot(
            200,
            stairs,
            (),
            ("MEG RUNS UP ALL 90 STEPS.", "SHE BRINGS MAUD THE FIRST HERRING."),
            "T240 Q100 @1 V48 O5 L32 D E F G A B >C D",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
CUTSCENES = {codes.STORY: INTRO, codes.OUTRO: OUTRO}
