from retrospeedlab.games.embercairn.intro_scenes import rounds, stove_out, ten_below, thaw
from retrospeedlab.games.embercairn.moor_scenes import creeping, old_fires, promise, smothered
from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Shot

# Wick's motif: the opening phrase of the Cairnlight title theme, played on her ocarina.
OCARINA_CALL = "T120 Q90 @0 V100 O5 L8 E4 A B >C4 <B A G2"
INTRO = Cutscene(
    (
        Shot(
            180,
            stove_out,
            (),
            ("ROOM 13, THE KITCHEN.", "THE STOVE WENT OUT IN THE NIGHT."),
            "T160 Q100 @3 V40 O5 L32 C R C R8 C R4 C",
        ),
        Shot(
            190,
            rounds,
            (),
            ("OLD SOL WALKS THE QUAY ALL NIGHT.", "HE KEEPS THE HARBOR LAMPS LIT."),
            "T150 Q100 @0 V60 O6 L8 E R C",
        ),
        Shot(
            190,
            thaw,
            (),
            ("AT DAWN HE COMES IN FROZEN.", "HOT STOVE. BOWL OF PORRIDGE. BLISS."),
            "T150 Q100 @0 V64 O4 L16 C E G >C4",
        ),
        Shot(
            180,
            ten_below,
            (),
            ("TONIGHT IT IS TEN BELOW.", "AND THE STOVE IS STONE COLD."),
            "T90 Q100 @3 V28 O6 L2 C C",
        ),
        Shot(
            190,
            promise,
            (),
            ("WICK PROMISED SOL A WARM STOVE.", "HER OCARINA CALLS THE EMBERS."),
            "T200 Q100 @3 V80 O2 L16 C R C R4 C R C",
        ),
        Shot(190, old_fires, (), ("WICK KNOWS THE OLD MOOR FIRES.", "THEIR EMBERS LIGHT ANY STOVE."), OCARINA_CALL),
        Shot(
            200,
            creeping,
            (),
            ("THE DARK ON THE MOORS HATES FIRE.", "LURE IT IN. LET THE FLAMES CIRCLE."),
            "T200 Q100 @3 V90 O3 L16 C <A <F R4",
        ),
        Shot(
            170,
            smothered,
            (),
            ("LAST, THE ASH TIDE: THE DARK ITSELF.", "IT SNUFFS EVERY FIRE IT TOUCHES."),
            "T120 Q100 @3 V110 O1 L2 C",
        ),
    ),
    CAPTIONS_BELOW,
)
