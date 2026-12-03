from retrospeedlab.games.hushbeat.plans import Camera, Cast, Guard, HeistPlan, Lamp, Laser, RoomPlan

STAGE_DOOR = RoomPlan(
    "STAGE DOOR",
    (
        "################",
        "#S.....#.....$.#",
        "#......#.......#",
        "#..1...3...2...#",
        "#......#.......#",
        "#......#.......#",
        "##.#########.###",
        "#..............#",
        "#.4..........5.#",
        "#......*.......#",
        "#$.............E",
        "################",
    ),
    (
        Cast(
            (
                Guard("1", "R", "RRRLLL", 3),
                Guard("2", "D", "DDLLLUURRR", 3),
            ),
            (
                Lamp("4", "R" * 11 + "L" * 11, 1),
                Lamp("5", "L" * 11 + "R" * 11, 1),
            ),
            (Laser("3", "D", 1, "X.X.."),),
            (),
        ),
    ),
    False,
)

ORGAN_LOFT = RoomPlan(
    "ORGAN LOFT",
    (
        "################",
        "#.o.o.o.o.o.o..#",
        "#.o.o.o.o.o.o.$#",
        "#..............#",
        "#1.............#",
        "#..............#",
        "#2.............#",
        "#..............#",
        "#.....a...*....#",
        "#..............#",
        "#S.......$.....#",
        "##########E#####",
    ),
    (
        Cast(
            (),
            (),
            (
                Laser("1", "R", 14, "XX......"),
                Laser("2", "R", 14, "....XX.."),
            ),
            (Camera("a", "RRRUUULLLUUU", 4),),
        ),
    ),
    False,
)

BELFRY = RoomPlan(
    "THE BELFRY",
    (
        "################",
        "#S..1.....2....#",
        "#.o........o...#",
        "#...ooo..ooo...#",
        "#3............$#",
        "#...o..a...o...#",
        "#4.............#",
        "#...ooo..ooo...#",
        "#.o....*...o...#",
        "#.......5......#",
        "#$.............#",
        "##############E#",
    ),
    (
        Cast(
            (
                Guard("1", "R", "RRRRRLLLLL", 3),
                Guard("2", "R", "RRRRLLLL", 3),
            ),
            (Lamp("5", "L" * 6 + "R" * 12 + "L" * 6, 1),),
            (
                Laser("3", "R", 14, "X..."),
                Laser("4", "R", 14, "..X."),
            ),
            (Camera("a", "LDRU", 6),),
        ),
    ),
    False,
)

PODIUM_ROWS = (
    "################",
    "#......ao......#",
    "#$.....*.....$.#",
    "#..............#",
    "#4.............#",
    "#...1......2...#",
    "#..............#",
    "#5.............#",
    "#..............#",
    "#.......$.3....#",
    "#S.............E",
    "################",
)
GLARE = Camera("a", "DDDR", 9)
WANDER = Camera("a", "DDR", 9)
FURY = Camera("a", "DLDR", 9)
LEFT_SPOT = Lamp("1", "RRDDLLUU", 1)
RIGHT_SPOT = Lamp("2", "LLDDRRUU", 1)
FLOOR_SPOT = Lamp("3", "LLLLLLRRRRRR", 1)
UPPER_BAR = Laser("4", "R", 14, "X...")
LOWER_BAR = Laser("5", "R", 14, "..X.")
BOUNCER = Guard("3", "L", "LLLLLLLLRRRRRRRR", 3)

GRAND_PODIUM = RoomPlan(
    "THE GRAND PODIUM",
    PODIUM_ROWS,
    (
        Cast((), (LEFT_SPOT, RIGHT_SPOT), (), (GLARE,)),
        Cast((), (LEFT_SPOT, RIGHT_SPOT, FLOOR_SPOT), (), (GLARE,)),
        Cast((), (LEFT_SPOT, RIGHT_SPOT, FLOOR_SPOT), (UPPER_BAR,), (GLARE,)),
        Cast((), (LEFT_SPOT, RIGHT_SPOT, FLOOR_SPOT), (UPPER_BAR, LOWER_BAR), (WANDER,)),
        Cast((BOUNCER,), (LEFT_SPOT, RIGHT_SPOT), (UPPER_BAR, LOWER_BAR), (FURY,)),
    ),
    True,
)

MAESTROS_SPIRE = HeistPlan(
    "MAESTRO'S SPIRE",
    "THE MAESTRO CONDUCTS EVERY LIGHT.",
    "Crown",
    4,
    (STAGE_DOOR, ORGAN_LOFT, BELFRY, GRAND_PODIUM),
)
