from retrospeedlab.games.duskstep.street import Segment, mirrored, segment

LIBRARY: tuple[Segment, ...] = (
    segment("stroll", "________________", "________________", 0),
    segment("puddles", "_____..______.._", "_______>>>>>>>__", 0),
    segment("crates", "____1_____1_____", "______.._____.._", 0),
    segment("awning", "___nnnnnnnnn____", "_____..____..___", 0),
    segment("stoop", "____12__21______", "__>>>>>>...>>>__", 0),
    segment("gatepost", "_______4________", "____..______..__", 0),
    segment("lamp row", "___1___1___1___1", "__..__..__..__..", 0),
    segment("tram stop", "__>>>>>>>>>>4___", "________1_______", 0),
    segment("fruit carts", "___1__1__1__1___", "__>>>>>>>>>..___", 0),
    segment("stalls", "___==__==__==___", "___^^___^^___^__", 1),
    segment("rooftops", "___222..222..22_", "____nnnnnnnn____", 1),
    segment("glass", "___^__^^__^__^__", "___..___..___.._", 1),
    segment("cellar doors", "__...__...__.___", "____11____11____", 1),
    segment("chimneys", "____1__2__1__2__", "___nnnn___nnnn__", 1),
    segment("archway", "___nnnnn__nnnnn_", "___1__2__1__2___", 1),
    segment("tall gate", "______44________", "___...____...___", 1),
    segment("stairs", "___123..321_____", "____^^____^^____", 1),
    segment("tramline", "__>>>>..>>>>..>>", "___nnnnnnnnnn___", 1),
    segment("night tram", "____^^____^^____", "__>>>>>>4___>>>>", 1),
    segment("washing lines", "__=-=-=..=-=-___", "___..>>>>>>..___", 1),
    segment("bakery", "___nnnn>>>>nnnn_", "__..__..__..__._", 1),
    segment("ledges", "__..--..--..--__", "___nnnnnnnnnnn__", 2),
    segment("balconies", "___1_=-=..=-=___", "___..^^..^^..___", 2),
    segment("canal", "___...=-=...____", "____nn__nn__nn__", 2),
    segment("bell tower", "____2_3333_2____", "______..____..__", 2),
    segment("clotheslines", "__..-#-..-#-..__", "__1__1__1__1__1_", 2),
    segment("spike alley", "__^^_^^_^^_^^___", "___nnnnn..nnnnn_", 2),
    segment("rooftop sprint", "__22.22.22.22.2_", "__nnnnnnnnnnnnn_", 2),
    segment("crossing", "____4444____4444", "__..____..._____", 2),
    segment("rail switch", "__>>>>>4____>>>>", "__..__..>>>>4___", 2),
    segment("drawbridge", "__..-...-...-___", "__>>>>4>>>>4>>__", 2),
    segment("high road", "__122..233..21__", "____..__^^__..__", 3),
    segment("gutters", "__.--..--..--.__", "___^__^__^__^___", 3),
    segment("harbor", "___..-..-..-____", "___nnnnn__nnnnn_", 3),
    segment("chimney stack", "___2.2.3.2.2____", "____^^^__^^^____", 3),
    segment("wall maze", "___444_______444", "________444_____", 3),
    segment("last tram", "__>>>>^^>>>>^^>>", "__nnnn44nnnn44__", 3),
)
NAMED = {each.name: each for each in LIBRARY}
MIRROR_MARK = "'"


def named(name: str) -> Segment:
    if name.endswith(MIRROR_MARK):
        return mirrored(NAMED[name.removesuffix(MIRROR_MARK)])
    return NAMED[name]


def chain(names: str) -> tuple[Segment, ...]:
    return tuple(named(name.strip()) for name in names.split(","))
