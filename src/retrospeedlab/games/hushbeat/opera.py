from retrospeedlab.games.hushbeat.plans import Camera, Cast, Guard, HeistPlan, Lamp, RoomPlan

PROP_STORE = RoomPlan(
    "PROP STORE",
    (
        "################",
        "#S...o.....o...#",
        "#....o..$..o...#",
        "#..............#",
        "#.oo...a....oo.#",
        "#.oo........oo.#",
        "#......oo......#",
        "#..$...oo...b..#",
        "#..............#",
        "#.oo........oo.#",
        "#.oo...*....oo.E",
        "################",
    ),
    (
        Cast(
            (),
            (),
            (),
            (
                Camera("a", "RRDDLLUU", 5),
                Camera("b", "UURRDDLL", 4),
            ),
        ),
    ),
    False,
)

COSTUME_RACKS = RoomPlan(
    "COSTUME RACKS",
    (
        "################",
        "#S.............#",
        "#.%%%%..%%%%.$.#",
        "#..............#",
        "#.%%%%..%%%%...#",
        "#.....1........#",
        "#.%%%%..%%%%...#",
        "#..............#",
        "#.%%%%..%%%%.*.#",
        "#..............#",
        "#c............2#",
        "##########E#####",
    ),
    (
        Cast(
            (
                Guard("1", "R", "R" * 7 + "L" * 12 + "R" * 5, 4),
                Guard("2", "U", "U" * 9 + "D" * 9, 3),
            ),
            (),
            (),
            (Camera("c", "RRRUUU", 6),),
        ),
    ),
    False,
)

ORCHESTRA_PIT = RoomPlan(
    "ORCHESTRA PIT",
    (
        "################",
        "#......*.......#",
        "#..a........b..#",
        "#..............#",
        "#.o.o.o..o.o.o.#",
        "#..............#",
        "#...1......2...#",
        "#..............#",
        "#.o.o.o..o.o.o.#",
        "#$............$#",
        "#S.............E",
        "################",
    ),
    (
        Cast(
            (),
            (
                Lamp("1", "R" * 7 + "L" * 7, 1),
                Lamp("2", "L" * 7 + "R" * 7, 1),
            ),
            (),
            (
                Camera("a", "DDRRDDLL", 5),
                Camera("b", "DDLLDDRR", 5),
            ),
        ),
    ),
    False,
)

TRAPDOOR_STAGE = RoomPlan(
    "THE TRAPDOOR STAGE",
    (
        "################",
        "#S.......%%...$#",
        "#..a.....%%....#",
        "#.........1....#",
        "#.%%..o..o..%%.#",
        "#.%%........%%.#",
        "#.....b..c.....#",
        "#.%%........%%.#",
        "#.%%..o..o..%%.#",
        "#.......2......#",
        "#$.....*....d..E",
        "################",
    ),
    (
        Cast(
            (Guard("2", "R", "RRRRRLLLLLLLLLRRRR", 3),),
            (Lamp("1", "L" * 7 + "R" * 7, 1),),
            (),
            (
                Camera("a", "RRDD", 5),
                Camera("b", "LLDDRRUU", 4),
                Camera("c", "RRUULLDD", 4),
                Camera("d", "UULL", 5),
            ),
        ),
    ),
    False,
)

OPERA_CELLARS = HeistPlan(
    "OPERA CELLARS",
    "CAMERAS TURN IN TIME. STAY OUT OF SIGHT.",
    "Tiara",
    3,
    (PROP_STORE, COSTUME_RACKS, ORCHESTRA_PIT, TRAPDOOR_STAGE),
)
