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
KESSA_KAZOO, GRAN_KAZOO = (KESSA_WAITS[0] - 28, GROUND - 14), (GRAN_TELLS[0] + 28, GROUND - 14)
GIFT = Move(("Kazoo",), 4, KESSA_KAZOO, GRAN_KAZOO, HANDS_OVER, HANDED, 16, True, HERO)
KESSA_MOVES = (
    *carried(
        (Move(("Kessa",), 6, KESSA_WAITS, KESSA_WAITS, 0, HANDS_OVER, 0, True, CLOSE),),
        (("Kazoo", (KESSA_KAZOO[0] - KESSA_WAITS[0], KESSA_KAZOO[1] - GROUND), HERO),),
    ),
    Move(("Kessa",), 6, KESSA_WAITS, KESSA_WAITS, HANDS_OVER, CHEERS, 0, True, CLOSE),
    Move(("KessaHop",), 6, KESSA_WAITS, KESSA_WAITS, CHEERS, CHEERS + 20, 20, True, CLOSE),
    Move(("Kessa",), 6, KESSA_WAITS, KESSA_WAITS, CHEERS + 20, CHEERS + 40, 0, True, CLOSE),
    Move(("KessaHop",), 6, KESSA_WAITS, KESSA_WAITS, CHEERS + 40, CHEERS + 60, 20, True, CLOSE),
    Move(("Kessa",), 6, KESSA_WAITS, KESSA_WAITS, CHEERS + 60, 226, 0, True, CLOSE),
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
    act(GIFT, clock)
    if clock >= HANDED:
        blit("Kazoo", *GRAN_KAZOO, False, HERO)
    for move in KESSA_MOVES:
        act(move, clock)
    hearts(KESSA_WAITS[0], KESSA_WAITS[1] - 52, clock - CHEERS, 3)
    notes(GRAN_KAZOO[0] + 10, GRAN_KAZOO[1] - 20, clock - PLAYS, 14, (CREAM, GOLD))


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
    ("GRAN'S PHOTO. KESSA'S CUP.", "GOLDEN CUP, MUDDY FEET."),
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
            ("KESSA HANDS IT BACK. GRAN PLAYS.", "IN TUNE, THIS TIME. EVERYONE CLAPS."),
            "T120 Q100 @3 V24 O6 R2 R4 R8 C4",
        ),
        HOMECOMING,
    ),
    CAPTIONS_ABOVE,
)
