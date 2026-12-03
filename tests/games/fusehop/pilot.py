import heapq
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import islice, permutations

from retrospeedlab.games.fusehop import cartridge
from retrospeedlab.games.fusehop.codes import (
    CRATE,
    FLYOVER,
    LANDING,
    LIFT,
    LIT_JAR,
    LOST,
    OVER,
    PIN,
    PIT,
    SPIKES,
    STEPS,
)
from retrospeedlab.games.fusehop.foes import SLOTS as FOE_SLOTS
from retrospeedlab.games.fusehop.grid import neighbor
from retrospeedlab.games.fusehop.hero import centered, hero_tile, walkable
from retrospeedlab.games.fusehop.jars import jar_at, live_slots
from retrospeedlab.games.fusehop.layout import (
    AIRBORNE,
    CAPACITY,
    CHAMBER_CLOCK,
    FACING,
    FOE_KIND,
    GRID,
    JAR_FUSE,
    JAR_STATE,
    JAR_TILE,
    MODE,
)
from retrospeedlab.games.fusehop.tuning import HOP_TILES, SPIKE_PERIOD, TILES
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import word

Done = Callable[[bytearray], bool]
Key = tuple[object, ...]
DIRECTION_NAMES = ("UP", "DOWN", "LEFT", "RIGHT")
WALK_LIMIT = 24
WAIT_LIMIT = 120
IDLE_FRAMES = 8
FUSE_BUCKET = 8
SPIKE_BUCKET = 15
TILE_FRAMES = 8
CRATE_EXTRA = 3
GREED = 1
MAX_FRAMES = 1 << 20
BREAKABLE = frozenset({CRATE, PIN})
FACEABLE = frozenset({CRATE, PIN, PIT, SPIKES})
EXPANSIONS = 100000
BUTTONS: dict[str, tuple[bool, ...]] = {}


def buttons(names: str) -> tuple[bool, ...]:
    if names not in BUTTONS:
        BUTTONS[names] = buttons_of(names)
    return BUTTONS[names]


def failed(ram: bytearray) -> bool:
    return ram[MODE] in (LOST, OVER)


def settled(ram: bytearray) -> bool:
    return not ram[AIRBORNE] and centered(ram)


def run(ram: bytearray, presses: list[str], names: str, done: Done) -> bool:
    cartridge.step(ram, buttons(names))
    presses.append(names)
    return not failed(ram) and not done(ram)


def walk(ram: bytearray, direction: int, done: Done) -> list[str] | None:
    presses: list[str] = []
    start = hero_tile(ram)
    for _ in range(WALK_LIMIT):
        if not run(ram, presses, DIRECTION_NAMES[direction], done):
            break
        if settled(ram) and hero_tile(ram) != start:
            break
    return None if failed(ram) else presses


def wait(ram: bytearray, done: Done) -> list[str] | None:
    presses: list[str] = []
    jars = len(live_slots(ram))
    limit = WAIT_LIMIT if jars else IDLE_FRAMES
    for _ in range(limit):
        if not run(ram, presses, "", done):
            break
        if jars and len(live_slots(ram)) < jars and settled(ram):
            break
    return None if failed(ram) else presses


def tap(ram: bytearray, names: str, done: Done) -> list[str] | None:
    presses: list[str] = []
    run(ram, presses, names, done)
    return None if failed(ram) else presses


def facing_matters(ram: bytearray, tile: int) -> bool:
    return ram[GRID + tile] in FACEABLE or jar_at(ram, tile) is not None


def moves(ram: bytearray) -> list[tuple[str, int]]:
    tile, found = hero_tile(ram), [("wait", 0)]
    for direction in range(len(STEPS)):
        ahead = neighbor(tile, direction)
        if walkable(ram, ahead):
            found.append(("walk", direction))
        elif ram[FACING] != direction and ahead is not None and facing_matters(ram, ahead):
            found.append(("face", direction))
    if len(live_slots(ram)) < ram[CAPACITY] and jar_at(ram, tile) is None:
        found.append(("drop", 0))
    ahead = neighbor(tile, ram[FACING] % len(STEPS))
    slot = None if ahead is None else jar_at(ram, ahead)
    if slot is not None and ram[slot + JAR_STATE] == LIT_JAR:
        found.append(("kick", 0))
    return found


def perform(ram: bytearray, move: tuple[str, int], done: Done) -> list[str] | None:
    name, direction = move
    if name == "walk":
        return walk(ram, direction, done)
    if name == "face":
        return tap(ram, DIRECTION_NAMES[direction], done)
    if name == "drop":
        return tap(ram, "A", done)
    if name == "kick":
        return tap(ram, "B", done)
    return wait(ram, done)


def key(ram: bytearray) -> Key:
    jars = tuple(
        sorted(
            (ram[slot + JAR_TILE], ram[slot + JAR_STATE], ram[slot + JAR_FUSE] // FUSE_BUCKET)
            for slot in live_slots(ram)
        )
    )
    foes = tuple(ram[slot + FOE_KIND] for slot in FOE_SLOTS)
    grid = bytes(ram[GRID : GRID + TILES])
    phase = word(ram, CHAMBER_CLOCK) % (2 * SPIKE_PERIOD) // SPIKE_BUCKET if SPIKES in grid else 0
    return hero_tile(ram), ram[FACING], grid, jars, foes, phase


@lru_cache(maxsize=4096)
def distances(grid: bytes, goals: tuple[int, ...]) -> tuple[int, ...]:
    far = [TILES * CRATE_EXTRA] * TILES
    for goal in goals:
        far[goal] = 0
    frontier = [(0, goal) for goal in goals]
    while frontier:
        cost, tile = heapq.heappop(frontier)
        if cost > far[tile]:
            continue
        for there, extra in reach(grid, tile):
            if cost + extra < far[there]:
                far[there] = cost + extra
                heapq.heappush(frontier, (cost + extra, there))
    return tuple(far)


def reach(grid: bytes, tile: int) -> list[tuple[int, int]]:
    found: list[tuple[int, int]] = []
    for direction in range(len(STEPS)):
        here = tile
        for hop in range(HOP_TILES):
            there = neighbor(here, direction)
            if there is None or grid[there] not in FLYOVER | BREAKABLE:
                break
            if grid[there] in BREAKABLE:
                if hop == 0:
                    found.append((there, 1 + CRATE_EXTRA))
                break
            if hop == 0 and (grid[there] in LANDING or grid[there] == SPIKES):
                found.append((there, 1))
            elif grid[there] in LANDING:
                found.append((there, hop + 1 + CRATE_EXTRA))
            here = there
    return found


def toward(goal: int) -> Callable[[bytearray], int]:
    return lambda ram: distances(bytes(ram[GRID : GRID + TILES]), (goal,))[hero_tile(ram)] * TILE_FRAMES


@dataclass(order=True)
class Node:
    score: int
    order: int
    frames: int = field(compare=False)
    ram: bytearray = field(compare=False)
    presses: list[str] = field(compare=False)
    parent: "Node | None" = field(compare=False)


def history(node: Node) -> list[str]:
    parts: list[list[str]] = []
    walker: Node | None = node
    while walker is not None:
        parts.append(walker.presses)
        walker = walker.parent
    return [names for part in reversed(parts) for names in part]


def pin_down(done: Done, pin: int) -> Done:
    return lambda now: done(now) or now[GRID + pin] != PIN


def ordered(ram: bytearray, done: Done, order: tuple[int, ...], best: int) -> list[str] | None:
    presses: list[str] = []
    for pin in order:
        if ram[GRID + pin] == PIN:
            found = search(ram, pin_down(done, pin), toward(pin))
            if found is None:
                return None
            presses += found
        if len(presses) >= best:
            return None
    lift = bytes(ram[GRID : GRID + TILES]).find(bytes((LIFT,)))
    if not done(ram) and lift >= 0:
        found = search(ram, done, toward(lift))
        if found is None:
            return None
        presses += found
    return presses if done(ram) and len(presses) < best else None


def clear_chamber(ram: bytearray, done: Done, orders: int) -> list[str] | None:
    grid = bytes(ram[GRID : GRID + TILES])
    pins = tuple(sorted((tile for tile in range(TILES) if grid[tile] == PIN), key=lambda pin: toward(pin)(ram)))
    best: tuple[bytearray, list[str]] | None = None
    for order in islice(permutations(pins), orders):
        trial = bytearray(ram)
        found = ordered(trial, done, order, len(best[1]) if best else MAX_FRAMES)
        if found is not None:
            best = (trial, found)
    if best is None:
        return None
    ram[:] = best[0]
    return best[1]


def search(ram: bytearray, done: Done, rank: Callable[[bytearray], int]) -> list[str] | None:
    root = Node(rank(ram), 0, 0, bytearray(ram), [], None)
    frontier, seen, order = [root], {key(ram): 0}, 1
    for _ in range(EXPANSIONS):
        if not frontier:
            return None
        node = heapq.heappop(frontier)
        for move in moves(node.ram):
            child = bytearray(node.ram)
            presses = perform(child, move, done)
            if presses is None or not presses:
                continue
            frames = node.frames + len(presses)
            if done(child):
                ram[:] = child
                return history(Node(0, 0, frames, child, presses, node))
            state = key(child)
            if state in seen and seen[state] <= frames:
                continue
            seen[state] = frames
            heapq.heappush(frontier, Node(frames + GREED * rank(child), order, frames, child, presses, node))
            order += 1
    return None
