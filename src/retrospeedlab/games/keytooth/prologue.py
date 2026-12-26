from retrospeedlab.games.keytooth.backstep import SHUT, SMUDGE_SPOT, draw_back_step, snowfall
from retrospeedlab.games.keytooth.cast import CLOSE, blit
from retrospeedlab.games.keytooth.closeups import bite, family
from retrospeedlab.games.keytooth.flourish import breath
from retrospeedlab.games.keytooth.palette import BONE
from retrospeedlab.games.keytooth.room import hopping, night, swiped
from retrospeedlab.games.keytooth.sevenlock import seven_locks
from retrospeedlab.games.keytooth.standoff import standoff
from retrospeedlab.games.shared.cutscene import CAPTIONS_BELOW, Cutscene, Shot

SHIVER_EVERY, FLICK_EVERY = 6, 40


def doorstep(clock: int) -> None:
    draw_back_step(clock, True, True, SHUT, min(6, clock // 30))
    shiver = 1 if clock // SHIVER_EVERY % 2 else 0
    name = "Smudge flick" if clock % FLICK_EVERY < 8 else "Smudge"
    blit(name, SMUDGE_SPOT[0] + shiver, SMUDGE_SPOT[1], True, CLOSE)
    breath(SMUDGE_SPOT[0] - 22, SMUDGE_SPOT[1] - 34, clock, BONE)
    snowfall(clock)


INTRO = Cutscene(
    (
        Shot(
            180,
            night,
            (),
            ("BY ROOM 12 HANGS THE SPARE KEY.", "ONE NIGHT, SHE WOKE UP."),
            "T150 Q100 @0 V48 O6 L16 E R A R >C4",
        ),
        Shot(
            190,
            family,
            (),
            ("HER FAMILY IS THE KEY RING.", "SEVEN KEYS THAT JINGLE A TUNE."),
            "T200 Q60 @1 V52 O6 L16 A>C<BA8E8 F8EDE4",
        ),
        Shot(
            200,
            swiped,
            (),
            ("THE LOCKWARDEN TOOK THE KEY RING", "TO HIS KEEP, AND LOCKED EVERY DOOR."),
            "T90 Q100 @2 V80 O2 L4 E D+ E <B",
        ),
        Shot(
            190,
            doorstep,
            (),
            ("SMUDGE THE CAT IS OUT IN THE SNOW.", "HER THREE KITTENS ARE INSIDE."),
            "T60 Q100 @3 V28 O5 @ENV1{40,80,20} C1",
        ),
        Shot(
            170,
            hopping,
            (),
            ("TUMBLER PROMISED: EVERY DOOR", "OPEN BY MORNING. SMUDGE FIRST."),
            "T240 Q100 @1 V56 O5 L32 C E G >C",
        ),
        Shot(
            180,
            seven_locks,
            (),
            ("SMUDGE'S DOOR NEEDS ALL SEVEN KEYS.", "AND THE LOCKWARDEN HAS THE RING."),
            "T200 Q100 @2 V80 O3 L16 C R C R @1 O6 C <B A G",
        ),
        Shot(
            170,
            bite,
            (),
            ("LUCKY THE SPARE KEY HAS TEETH.", "EACH LOCKED DOOR COSTS ONE."),
            "T200 Q100 @3 V110 O4 L32 C @1 V90 O5 C @3 O4 C @1 O6 C",
        ),
        Shot(
            190,
            standoff,
            (),
            ("THE RING HANGS ON HIS LAST DOOR.", "TUMBLER HAS FIVE TEETH. FOR NOW."),
            "T100 Q100 @3 V120 O1 @ENV1{127,90,30} C1",
        ),
    ),
    CAPTIONS_BELOW,
)
