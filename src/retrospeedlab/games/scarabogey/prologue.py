from retrospeedlab.games.scarabogey.keepsake import photo
from retrospeedlab.games.scarabogey.opening import ROOM_MOVES, laughter, room
from retrospeedlab.games.scarabogey.ride import compost, ride_hedges
from retrospeedlab.games.scarabogey.vow import DRAWER_MOVES, PROMISE_MOVES, drawer, promise
from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Shot

INTRO = Cutscene(
    (
        Shot(
            180,
            room,
            ROOM_MOVES,
            ("ROOM 14, THE GREENHOUSE.", "KESSA LIVES IN A FLOWERPOT."),
            "T150 Q100 @0 V48 O5 L16 F R A R >C4",
        ),
        Shot(
            170,
            photo,
            (),
            ("GRAN WON THE GOLDEN CUP ONCE.", "FIFTY SUMMERS AGO."),
            "T240 Q100 @1 V56 O6 L32 C E G B >C8",
        ),
        Shot(
            190,
            laughter,
            (),
            ("NOBODY BELIEVES HER NOW.", "A BEETLE WON GOLF? HA HA!"),
            "T200 Q100 @2 V64 O4 L16 C R C R8 C R C",
        ),
        Shot(
            180,
            drawer,
            DRAWER_MOVES,
            ("GRAN STOPPED TELLING THE STORY.", "HER VICTORY KAZOO GATHERS DUST."),
            "T120 Q100 @3 V80 O3 R2 R4 @ENV1{127,8,0} C8",
        ),
        Shot(
            180,
            promise,
            PROMISE_MOVES,
            ("KESSA PROMISED: THIS SUMMER,", "GRAN'S STORY COMES TRUE AGAIN."),
            "T140 Q100 @0 V80 O5 L4 F A",
        ),
        Shot(
            200,
            ride_hedges,
            (),
            ("SHE RIDES THE BALL.", "HEDGES ARE OPTIONAL."),
            "T240 Q100 @0 V88 O4 @GLI1{2000,10} C8",
        ),
        Shot(
            190,
            compost,
            (),
            ("THE CUP SITS ON TOP OF THE HEAP.", "THE SMELLY, SMELLY HEAP."),
            "T120 Q100 @3 V100 O1 @ENV1{127,60,20} C2",
        ),
    ),
    CAPTIONS_BELOW,
)
