from retrospeedlab.games.fusehop import cartridge
from retrospeedlab.games.fusehop.borer import borer_tiles
from retrospeedlab.games.fusehop.codes import FINALE, LANDING, STEPS
from retrospeedlab.games.fusehop.grid import kind, neighbor
from retrospeedlab.games.fusehop.hero import hero_tile, walkable
from retrospeedlab.games.fusehop.layout import BORER_HP, BORER_VENT, FUSE, MODE
from retrospeedlab.games.fusehop.tuning import COLUMNS, TILES, VENT_FRAMES
from retrospeedlab.games.shared.ram import Memory
from tests.games.fusehop.pilot import buttons, failed, walk

LOOKAHEAD = 900
POP_DELAY = 6
FALLBACK_WAIT = 20
CYCLES = 60


def finale(ram: Memory) -> bool:
    return ram[MODE] == FINALE


def vent_ahead(ram: bytearray) -> tuple[int, set[int]]:
    sim = bytearray(ram)
    for frame in range(LOOKAHEAD):
        if sim[BORER_VENT]:
            return frame, borer_tiles(sim)
        cartridge.step(sim, buttons(""))
    raise RuntimeError("The Borer never vents")


def route(ram: bytearray, goal: int) -> list[int] | None:
    start = hero_tile(ram)
    parents: dict[int, int | None] = {start: None}
    frontier = [start]
    for tile in frontier:
        if tile == goal:
            path: list[int] = []
            step: int | None = tile
            while step is not None:
                path.append(step)
                step = parents[step]
            return path[::-1]
        for direction in range(len(STEPS)):
            there = neighbor(tile, direction)
            if there is not None and there not in parents and walkable(ram, there):
                parents[there] = tile
                frontier.append(there)
    return None


def close_to(tile: int, footprint: set[int]) -> bool:
    row, column = divmod(tile, COLUMNS)
    return tile not in footprint and any(
        abs(row - spot // COLUMNS) <= 1 and abs(column - spot % COLUMNS) <= 1 for spot in footprint
    )


def idle(sim: bytearray, presses: list[str], frames: int) -> bool:
    for _ in range(frames):
        cartridge.step(sim, buttons(""))
        presses.append("")
        if failed(sim):
            return False
    return True


def attempt(ram: bytearray, path: list[int], lead: int) -> tuple[bytearray, list[str]] | None:
    sim, hp = bytearray(ram), ram[BORER_HP]
    presses: list[str] = []
    for here, there in zip(path, path[1:]):
        direction = next(d for d in range(len(STEPS)) if neighbor(here, d) == there)
        steps = walk(sim, direction, finale)
        if steps is None:
            return None
        presses += steps
    if not idle(sim, presses, max(0, lead - sim[FUSE] + POP_DELAY - len(presses))):
        return None
    cartridge.step(sim, buttons("A"))
    presses.append("A")
    for _ in range(sim[FUSE] + VENT_FRAMES):
        if sim[BORER_HP] < hp or finale(sim):
            return sim, presses
        if not idle(sim, presses, 1):
            return None
    return None


def strike(ram: bytearray) -> list[str] | None:
    lead, footprint = vent_ahead(ram)
    spots = [tile for tile in range(TILES) if close_to(tile, footprint)]
    paths = [route(ram, tile) for tile in spots if kind(ram, tile) in LANDING]
    for path in sorted((path for path in paths if path is not None), key=len):
        found = attempt(ram, path, lead)
        if found is not None:
            ram[:] = found[0]
            return found[1]
    return None


def defeat_borer(ram: bytearray) -> list[str] | None:
    presses: list[str] = []
    for _ in range(CYCLES):
        if finale(ram):
            return presses
        found = strike(ram)
        if found is None:
            if not idle(ram, presses, FALLBACK_WAIT):
                return None
            continue
        presses += found
    return None
