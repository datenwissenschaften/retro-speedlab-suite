from retrospeedlab.games.duskstep.codes import MIDNIGHT, NOON
from retrospeedlab.games.duskstep.segments import chain
from retrospeedlab.games.duskstep.street import Route, Segment, segment

FINALE_NAME = "ROOFTOP CHASE"
TOWER_COLUMNS = 6
CLOCKTOWER = segment("clocktower", "__________444444", "__________444444", 3)


def route(name: str, segments: tuple[Segment, ...]) -> Route:
    return Route(name, segments, ())


def chase(segments: tuple[Segment, ...], magpie: str) -> Route:
    layers = tuple(MIDNIGHT if mark == "M" else NOON for mark in magpie)
    if len(layers) != len(segments) + 1:
        raise ValueError(f"The magpie needs a layer for every segment of the chase, not {len(layers)}")
    return Route(FINALE_NAME, (*segments, CLOCKTOWER), layers)


MARKET_LANE = route(
    "MARKET LANE",
    chain(
        "stroll, puddles, crates, stroll', awning, crates', puddles', stoop, lamp row, gatepost, "
        "fruit carts, tram stop, awning', stoop', lamp row', crates, gatepost', tram stop', "
        "fruit carts', puddles, awning, stoop, lamp row, crates', gatepost, tram stop, fruit carts, "
        "puddles, stoop', awning'"
    ),
)
CHIMNEY_ROW = route(
    "CHIMNEY ROW",
    chain(
        "stroll, stalls, crates, rooftops, glass, tram stop, cellar doors, chimneys, puddles', stalls', "
        "archway, tall gate, fruit carts, stairs, tramline, night tram, rooftops', glass', "
        "washing lines, cellar doors', chimneys', archway', tall gate', bakery, stairs', tramline', "
        "stalls, bakery', night tram', gatepost'"
    ),
)
CLOCKMAKERS_STAIR = route(
    "CLOCKMAKERS STAIR",
    chain(
        "stroll, archway, tall gate, stairs, tramline, ledges, chimneys', night tram, balconies, "
        "rooftops, bakery', stairs', canal, glass, tall gate', washing lines', archway', ledges', "
        "tramline', cellar doors, night tram', balconies', chimneys, bell tower, stalls', canal', "
        "washing lines, rooftops', clotheslines, rail switch"
    ),
)
CANAL_WARD = route(
    "CANAL WARD",
    chain(
        "stroll, balconies, canal, bell tower, clotheslines, spike alley, drawbridge, rooftop sprint, "
        "crossing, rail switch, ledges, washing lines, balconies', canal', bell tower', clotheslines', "
        "drawbridge', spike alley', rooftop sprint', crossing', rail switch', ledges', bakery, chimneys, "
        "stairs, archway, washing lines', drawbridge, canal, rail switch"
    ),
)
HARBOR_WALL = route(
    "HARBOR WALL",
    chain(
        "stroll, spike alley, rooftop sprint, crossing, high road, gutters, harbor, chimney stack, "
        "wall maze, last tram, rail switch', drawbridge, high road', gutters', harbor', chimney stack', "
        "wall maze', last tram', clotheslines, bell tower', spike alley', drawbridge', crossing', "
        "rail switch, high road, gutters, harbor, chimney stack', wall maze, last tram"
    ),
)
ROOFTOP_CHASE = chase(
    chain(
        "stroll, gutters, harbor, chimney stack, wall maze, last tram, high road, rail switch, "
        "drawbridge, gutters', harbor', chimney stack', wall maze', last tram', high road', "
        "rail switch', drawbridge', crossing, spike alley, rooftop sprint, clotheslines', high road, "
        "harbor', last tram, wall maze"
    ),
    "NNMMNMNNMNMMNMNNMNMMNMMNNN",
)

CAMPAIGN: tuple[Route, ...] = (MARKET_LANE, CHIMNEY_ROW, CLOCKMAKERS_STAIR, CANAL_WARD, HARBOR_WALL, ROOFTOP_CHASE)
ROUTE_NAMES = tuple(each.name for each in CAMPAIGN)
FINALE_ROUTE = len(CAMPAIGN) - 1
