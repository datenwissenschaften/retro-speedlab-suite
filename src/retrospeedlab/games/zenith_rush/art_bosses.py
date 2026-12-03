import math

from retrospeedlab.games.zenith_rush.pixels import Rows, mirrored, swapped

HALF_WIDTH = 24
HEIGHT = 32


def boss_art(half: Rows) -> Rows:
    rows = tuple(row.ljust(HALF_WIDTH, ".")[:HALF_WIDTH] for row in half)
    return mirrored(rows + ("." * HALF_WIDTH,) * (HEIGHT - len(rows)))


THISTLE_BARON = boss_art(
    (
        "........................",
        "....................k..k",
        "...................kmkkm",
        "...................kmmmm",
        "kk................kvmmmm",
        "kvkk.............kvvvvvv",
        "kvvvkk..........kvvsssss",
        "kvmvvvkk.......kvvsgggss",
        "kvmmvvvvkk....kvvsgkkkgs",
        "kvmmmvvvvvkk.kvvsgkrrrkg",
        "kvmyymvvvvvvkvvvsgkrwwkg",
        "kvmyymvvvvvvvvvvsgkrrrkg",
        "kvmmmmvvvvvvvvvvsggkkkgs",
        ".kvmmvvvdvvvvvvvssgggggs",
        ".kvvvvvddvvvvvvvvsssssss",
        "..kvvvddddvvvvvvvkgggggg",
        "..kvvddddddvvvvvvkgddddd",
        "...kvdddddddvvvvvkgdyyyy",
        "...kvddddddddvvvvkgdyooo",
        "....kvdddddddddvvkgddddd",
        "....kvvdddddddddvkggggkk",
        ".....kvvvdddddddkkgg.kok",
        "......kkvvddddddk.kg..ko",
        "........kkvvdddk..kk..k.",
        "..........kkvvk......kmm",
        "............kk.......kmm",
        ".....................kmr",
        "......................kr",
        "......................kr",
    )
)

LATTICE_LOOM = boss_art(
    (
        "kkkkkkkkkkkkkkkkkkkkkkkk",
        "kwssssssssssssssssssssss",
        "ksgggggggggggggggggggggg",
        "ksgkkkkkkkkkkkkkkkkkkkkk",
        "ksgk...c.....c.....c....",
        "ksgk...c.....c.....c....",
        "ksgk..kck...kck...kck...",
        "kogk..kck...kck...kck...",
        "kogk...c.....c.....c....",
        "ksgk...c.....c.....c...k",
        "ksgk...c.....c.....c..ks",
        "ksgk...c.....c.....c.kss",
        "ksgk...c.....c.....ckkkk",
        "ksgk...c.....c....kgssss",
        "kogk...c.....c...kgsoooo",
        "kogk...c.....c..kgsoyyyy",
        "ksgk...c.....c..kgsoywww",
        "ksgk...c.....c..kgsoyyyy",
        "ksgk...c.....c...kgsoooo",
        "ksgk...c.....c....kgssss",
        "ksgk...c.....c.....kkkkk",
        "ksgk...c.....c.....c....",
        "ksgkkkkkkkkkkkkkkkkkkkkk",
        "ksgggggggggggggggggggggg",
        "kssssssssssssssssssssssw",
        "kkkkkkkkkkkkkkkkkkkkkkkk",
        "..kgk........kgk........",
        "..kck........kck........",
        "...c..........c.........",
    )
)

CARAPEX = boss_art(
    (
        "........................",
        "...........kkkkkkkkkkkkk",
        "........kkksssssssssssss",
        "......kksswwwsssssgsssss",
        ".....ksswwssssgggssssgss",
        "....kswssssggggsssgggggs",
        "...kswsssgggmmggsggmmmmg",
        "...ksssggggmmmmgsgmmmmmm",
        "..ksssgggggmmmmgsgmmmmmm",
        "..kssggsssggmmgggggmmmmg",
        "..ksgggswwsggggsssggmmgg",
        ".kssggswssssgsswwssggggs",
        ".ksgggssssgggsswsssgggss",
        ".ksggggsgggggsssssggggss",
        "kkksgggggkkkkkkkkkkkkkkk",
        "ksskgggk..kddddddddddddd",
        "kswsk.kk..kdrrdddddrrrrd",
        "ksssk......kdddddddddddd",
        ".kssk.......kkkkkkkkkkkk",
        "..kssk..................",
        "..ksssk.................",
        "...ksssk..k.............",
        "...kswsskks.............",
        "....ksss.ks.............",
        ".....kss..k.............",
        "......kk................",
    )
)

THUNDERHEAD = boss_art(
    (
        ".................k......",
        "................kyk.....",
        "................kyk.....",
        ".........kkk....kyk..kkk",
        ".......kkvvvkk..kgk.kvvv",
        "......kvvwvvvvk.kgkkvvwv",
        ".....kvwwvvvvvvkkgkvvvvv",
        "....kvvvvvvvvvvvvkvvvvvv",
        "..kkvvvvvvvdvvvvvvvvvvdv",
        ".kvvwvvvvvddvvvvvvvvvddd",
        "kvvvvvvvvdddvvvvvvvvdddd",
        "kvvvvvvvdddkkkkkkkkkkkkk",
        "kvvvvvdddddkgsssssssssss",
        "kvvvdddddkgsyyyyyyyyyyyy",
        "kdvvddddkgsyywwyyyyyyyyy",
        "kddddddkgssyyyyyyyyyyyyy",
        ".kdddddkgsssssssssssssss",
        "..kddddkkkkkkkkkkkkkkkkk",
        "...kdddddddddddddddddddd",
        "....kkdddddkkddddddkkddd",
        "......kkkkk..kkkkkk..kkk",
        "..........y.....y.....y.",
        ".........y.....y.....y..",
        "..........y.....y.....y.",
    )
)

MINEWRIGHT = boss_art(
    (
        "......kkk...............",
        "......kdk..........kkkkk",
        "......kdk.........kgsssw",
        "......kgk........kgsoooo",
        "....kkkgkkkkkkkkkgsoyyyy",
        "...kgssssssssssssgsoyyyy",
        "..kgsooooooooooosgsooooo",
        "..kgsoyoyoyoyoyosgssssss",
        "..kgsooooooooooosggggggg",
        ".kggssssssssssssskkkkkkk",
        ".kgggggggggggggggkgggggg",
        "kggkkkkkkkkkkkkkkkgsssss",
        "kgk.kmmk.kmmk.kmmkgsdddd",
        "kgk.krrk.krrk.krrkgsdrrd",
        "kgk.kmmk.kmmk.kmmkgsdddd",
        "kgk..kk...kk...kk.kgssss",
        "kggggggggggggggggggggggg",
        ".kkkkkkkkkkkkkkkkkkkkkkk",
        "...ko.....ko.......kddkk",
        "...ko.....ko........kk..",
        "....o......o............",
    )
)

CENTRE = (HALF_WIDTH - 0.5, HEIGHT / 2 - 0.5)
RAYS = 8
RAY_REACH = 16.5


def zenith_pixel(x: int, y: int, twist: float) -> str:
    dx, dy = x - CENTRE[0], y - CENTRE[1]
    radius = math.hypot(dx, dy)
    bands = ((3.0, "k"), (5.0, "r"), (7.0, "m"), (9.5, "w"), (11.0, "y"), (12.0, "o"), (13.0, "k"))
    for limit, colour in bands:
        if radius < limit:
            return colour
    angle = (math.atan2(dy, dx) / (2 * math.pi) * RAYS + twist) % 1.0
    if radius < 14.5:
        return "m" if angle < 0.6 else "v"
    if radius < RAY_REACH and angle < 0.22:
        return "y"
    return "."


def zenith_art(twist: float) -> Rows:
    return tuple("".join(zenith_pixel(x, y, twist) for x in range(HALF_WIDTH * 2)) for y in range(HEIGHT))


ZENITH = zenith_art(0.0)

BOSS_ART = (
    (THISTLE_BARON, swapped(THISTLE_BARON, {"r": "o", "w": "y", "y": "w", "o": "y"})),
    (LATTICE_LOOM, swapped(LATTICE_LOOM, {"c": "w", "y": "w", "o": "y"})),
    (CARAPEX, swapped(CARAPEX, {"m": "r", "r": "y"})),
    (THUNDERHEAD, swapped(THUNDERHEAD, {"y": "w", "v": "m"})),
    (MINEWRIGHT, swapped(MINEWRIGHT, {"r": "y", "y": "w"})),
    (ZENITH, zenith_art(0.5)),
)
