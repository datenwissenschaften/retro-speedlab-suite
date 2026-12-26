import pyxel

from retrospeedlab.games.scarabogey.cast import CLOSE, HERO, SMALL, act, blit, carried
from retrospeedlab.games.scarabogey.cheer import hearts, notes
from retrospeedlab.games.scarabogey.finale import CUP_MOVES, ROLL_HOME, hilltop, home
from retrospeedlab.games.scarabogey.keepsake import held_photo
from retrospeedlab.games.scarabogey.outdoors import SUNSET, garden, sun
from retrospeedlab.games.scarabogey.palette import CREAM, GOLD
from retrospeedlab.games.scarabogey.tune import kazoo, waiting
from retrospeedlab.games.shared.cutscene import CAPTIONS_ABOVE, Cutscene, Move, Shot

GROUND = 176
LISTENERS = (("Ladybird", 30, GROUND - 10, True), ("Ladybird", 94, GROUND - 4, True), ("Snail", 58, GROUND + 4, False))
GRAN_TELLS, KESSA_WAITS = (146, GROUND), (210, GROUND)
HANDS_OVER, HANDED, PLAYS, CHEERS = 110, 130, 150, 160
GIFT = Move(("Kazoo",), 4, (168, 140), (192, 146), HANDS_OVER, HANDED, 16, False, HERO)
KESSA_PLAYS = carried(
    (
        Move(("KessaHop",), 6, KESSA_WAITS, KESSA_WAITS, HANDED, PLAYS, 20, True, CLOSE),
        Move(("Kessa",), 6, KESSA_WAITS, KESSA_WAITS, PLAYS, 226, 0, True, CLOSE),
    ),
    (("Kazoo", (-28, -14), HERO),),
)


def gather(clock: int) -> None:
    garden(SUNSET, clock)
    sun(214, 98)
    cheering = clock >= CHEERS
    for index, (name, x, y, flip) in enumerate(LISTENERS):
        lean = round(pyxel.sin(clock * 3 + index * 70) * 1.5)
        hop = abs(round(pyxel.sin(clock * 14 + index * 50) * 6)) if cheering else 0
        pose = f"{name} ha" if name == "Ladybird" and cheering and clock // 8 % 2 else name
        blit(pose, x + lean, y - hop, flip, CLOSE)
    telling = clock < HANDS_OVER
    bob = clock // 16 % 2 if telling else 0
    blit("Gran glad", GRAN_TELLS[0], GRAN_TELLS[1] - bob, telling, CLOSE)
    if telling:
        held_photo(GRAN_TELLS[0] - 40, GROUND - 52 - bob)
    blit("Trophy", KESSA_WAITS[0] + 32, GROUND, False, SMALL)
    if clock < HANDED:
        blit("Kessa", *KESSA_WAITS, True, CLOSE)
    act(GIFT, clock)
    for move in KESSA_PLAYS:
        act(move, clock)
    hearts(GRAN_TELLS[0], GRAN_TELLS[1] - 52, clock - HANDED, 3)
    notes(KESSA_WAITS[0] - 40, KESSA_WAITS[1] - 34, clock - PLAYS, 14, (CREAM, GOLD))


KAZOO = Shot(
    220,
    kazoo,
    (),
    ("THEN A KAZOO. OUT OF TUNE.", "HER VICTORY TUNE, FIFTY YEARS ON."),
    "T200 Q100 @3 V60 O4 @ENV1{127,6,0} L16 C R C",
)
HOMECOMING = Shot(
    180,
    home,
    (ROLL_HOME,),
    ("TWO CUPS ON THE SHELF NOW.", "GOLDEN CUP, MUDDY FEET."),
    "T120 Q100 @1 V40 O6 R2 R4 R8 L32 F",
)
OUTRO = Cutscene(
    (
        Shot(
            170,
            hilltop,
            CUP_MOVES,
            ("GOLDEN CUP!", "TOP OF THE HEAP. LITERALLY."),
            "T240 Q100 @2 V80 O5 R8 L32 F A >C F",
        ),
        Shot(
            180,
            waiting,
            (),
            ("GRAN SITS WITH HER OLD PHOTO.", "THE GREENHOUSE IS VERY QUIET."),
            "T90 Q100 @0 V28 O6 @ENV1{127,20,0} R4 L4 C R2 R4 C",
        ),
        KAZOO,
        Shot(
            225,
            gather,
            (),
            ("GRAN TELLS HER STORY. ALL LISTEN.", "THEN: KEEP THE KAZOO, LOVE."),
            "T120 Q100 @3 V24 O6 R2 R4 R8 C4",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
