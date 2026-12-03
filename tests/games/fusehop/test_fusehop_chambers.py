from retrospeedlab.games.fusehop.chambers import Chamber
from retrospeedlab.games.fusehop.codes import (
    CRATE,
    FLYOVER,
    LANDING,
    LIFT,
    LOCKED_LIFT,
    PIN,
    ROCK,
    SPIKES,
    START,
    STEPS,
)
from retrospeedlab.games.fusehop.grid import chamber_kinds, neighbor
from retrospeedlab.games.fusehop.mines import MINES, TUNNEL_BORER
from retrospeedlab.games.fusehop.tuning import CHAMBERS_PER_MINE, COLUMNS, HOP_TILES, ROWS, TILES

WALKS = LANDING | {SPIKES, CRATE, PIN}
DROPPABLE = LANDING | {CRATE, PIN}
BORER_SPAN = 2


def hops(kinds: bytes, tile: int) -> list[int]:
    found: list[int] = []
    for direction in range(len(STEPS)):
        here = tile
        for _ in range(HOP_TILES):
            there = neighbor(here, direction)
            if there is None or kinds[there] not in FLYOVER:
                break
            if kinds[there] in LANDING:
                found.append(there)
            here = there
    return found


def reachable(kinds: bytes) -> set[int]:
    start = kinds.index(START)
    seen, frontier = {start}, [start]
    for tile in frontier:
        steps = [neighbor(tile, direction) for direction in range(len(STEPS))]
        walked = [there for there in steps if there is not None and kinds[there] in WALKS]
        for there in walked + (hops(kinds, tile) if kinds[tile] in LANDING else []):
            if there not in seen:
                seen.add(there)
                frontier.append(there)
    return seen


def blastable(kinds: bytes, tile: int, reach: set[int]) -> bool:
    row, column = divmod(tile, COLUMNS)
    spots = [
        (row + dy) * COLUMNS + column + dx
        for dy in (-1, 0, 1)
        for dx in (-1, 0, 1)
        if 0 <= row + dy < ROWS and 0 <= column + dx < COLUMNS
    ]
    return any(spot in reach and kinds[spot] in DROPPABLE for spot in spots)


def fair(chamber: Chamber) -> bool:
    kinds = chamber_kinds(chamber).replace(bytes((LOCKED_LIFT,)), bytes((LIFT,)))
    reach = reachable(kinds)
    pins = [tile for tile in range(TILES) if kinds[tile] == PIN]
    lift = kinds.index(LIFT)
    return lift in reach and all(blastable(kinds, pin, reach) for pin in pins)


def test_six_mines_of_four_chambers_end_with_the_borer() -> None:
    assert len(MINES) == 6 and all(len(mine.chambers) == CHAMBERS_PER_MINE for mine in MINES)
    assert MINES[-1].chambers[-1] is TUNNEL_BORER and TUNNEL_BORER.borer_path
    assert all(not chamber.borer_path for mine in MINES for chamber in mine.chambers[:-1])


def test_every_campaign_chamber_is_walled_and_fair() -> None:
    for mine in MINES:
        for chamber in mine.chambers:
            if chamber.borer_path:
                continue
            kinds = chamber_kinds(chamber)
            assert fair(chamber), (mine.name, chamber.rows)
            assert PIN in kinds and LOCKED_LIFT in kinds, mine.name


def test_the_borer_drives_straight_legs_over_open_ground() -> None:
    kinds = chamber_kinds(TUNNEL_BORER)
    path = TUNNEL_BORER.borer_path
    for (x, y), (next_x, next_y) in zip(path, path[1:] + path[:1]):
        assert x == next_x or y == next_y
        for column in range(min(x, next_x), max(x, next_x) + BORER_SPAN):
            for row in range(min(y, next_y), max(y, next_y) + BORER_SPAN):
                assert kinds[row * COLUMNS + column] != ROCK, (column, row)
