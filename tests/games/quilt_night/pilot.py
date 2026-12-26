from dataclasses import dataclass

from retrospeedlab.games.quilt_night import cartridge
from retrospeedlab.games.quilt_night.claim import cell_index, neighbors, walls
from retrospeedlab.games.quilt_night.cloth import (
    OPEN,
    SEAM,
    Point,
    cloth_bits,
    edge,
    flanks,
    heading_to,
    on_seam,
    stepped,
)
from retrospeedlab.games.quilt_night.codes import (
    DIRECTIONS,
    DOWN,
    LEFT,
    LOST,
    OVER,
    PLAY,
    RIGHT,
    STORY,
    TITLE,
    UNRAVEL,
    UP,
)
from retrospeedlab.games.quilt_night.layout import MODE, SEWN, STITCHES
from retrospeedlab.games.quilt_night.needle import aligned, needle_point
from retrospeedlab.games.quilt_night.pins import pinned
from retrospeedlab.games.quilt_night.stage import current_quilt
from retrospeedlab.games.quilt_night.tuning import CELLS, SEAM_SPEED, STITCH_REST_EVERY, STITCH_SPEED
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import Memory, word

NAMES = {UP: "UP", DOWN: "DOWN", LEFT: "LEFT", RIGHT: "RIGHT"}
CROSS = {UP: (LEFT, RIGHT), DOWN: (LEFT, RIGHT), LEFT: (UP, DOWN), RIGHT: (UP, DOWN)}
REVERSE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}
PIXELS_PER_STEP = 4
SAFETY_FRAMES = 12
# The skip lands on a whole stitch rest beat, so the needle keeps the rhythm of an unskipped start.
SKIP = [""] * (STITCH_REST_EVERY - 1) + ["A"]
FRAME_SLACK = 40
DODGE_STEPS = 6
WAIT_FRAMES = 4
FAILED = (LOST, UNRAVEL, OVER)


@dataclass(slots=True, frozen=True)
class Settings:
    reach: int
    start_every: int
    depths: tuple[int, ...]
    widths: tuple[int, ...]
    simulated: int


THOROUGH = Settings(48, 2, (3, 5, 8, 11, 14, 18), (4, 8, 12, 16, 20, 26, 32), 10)
QUICK = Settings(32, 4, (4, 8, 12), (6, 12, 20), 4)


@dataclass(slots=True, frozen=True)
class Plan:
    walk: tuple[Point, ...]
    stitch: tuple[Point, ...]
    gain: int

    def estimate(self) -> float:
        frames = (len(self.walk) - 1) * PIXELS_PER_STEP / SEAM_SPEED
        frames += (len(self.stitch) - 1) * PIXELS_PER_STEP / STITCH_SPEED
        return self.gain / (frames + FRAME_SLACK)


def seam_routes(ram: Memory, start: Point, reach: int) -> dict[Point, tuple[Point, ...]]:
    routes: dict[Point, tuple[Point, ...]] = {start: (start,)}
    frontier = [start]
    for here in frontier:
        if len(routes[here]) > reach:
            continue
        for direction in DIRECTIONS:
            there = stepped(here, direction)
            if there not in routes and edge(ram, here, direction) == SEAM:
                routes[there] = (*routes[here], there)
                frontier.append(there)
    return routes


def stitch_path(ram: Memory, start: Point, legs: tuple[tuple[int, int], ...], spool: int) -> tuple[Point, ...] | None:
    points, seen = [start], {start}
    for direction, count in legs:
        for _ in range(count):
            here = points[-1]
            target = stepped(here, direction)
            if edge(ram, here, direction) != OPEN or pinned(ram, target) or target in seen or len(points) > spool:
                return None
            points.append(target)
            seen.add(target)
            if on_seam(ram, target):
                return tuple(points)
    return None


def smaller_piece(open_cells: bytearray, points: tuple[Point, ...]) -> int:
    cut = walls(list(points))
    seeds = [cell_index(cell) for cell in flanks(points[0], heading_to(points[0], points[1]))]
    if any(seed is None or not open_cells[seed] for seed in seeds):
        return 0
    sides = [{seed} for seed in seeds if seed is not None]
    frontiers = [[seed] for seed in seeds if seed is not None]
    while all(frontiers):
        for side, frontier in zip(sides, frontiers):
            here = frontier.pop()
            for there in neighbors(here):
                if open_cells[there] and there not in side and (min(here, there), max(here, there)) not in cut:
                    if any(there in other for other in sides if other is not side):
                        return 0
                    side.add(there)
                    frontier.append(there)
    return next(len(side) for side, frontier in zip(sides, frontiers) if not frontier)


def shapes(direction: int, settings: Settings, spool: int) -> list[tuple[tuple[int, int], ...]]:
    found: list[tuple[tuple[int, int], ...]] = [((direction, spool),)]
    for depth in settings.depths:
        for side in CROSS[direction]:
            found.append(((direction, depth), (side, spool)))
            for width in settings.widths:
                found.append(((direction, depth), (side, width), (REVERSE[direction], spool)))
    return found


def plans(ram: Memory, settings: Settings) -> list[Plan]:
    spool = current_quilt(ram).spool
    bits = cloth_bits(ram)
    open_cells = bytearray(not bits >> index & 1 for index in range(CELLS))
    found: list[Plan] = []
    for walk in seam_routes(ram, needle_point(ram), settings.reach).values():
        if (len(walk) - 1) % settings.start_every:
            continue
        for direction in DIRECTIONS:
            if edge(ram, walk[-1], direction) != OPEN or pinned(ram, stepped(walk[-1], direction)):
                continue
            for legs in shapes(direction, settings, spool):
                stitch = stitch_path(ram, walk[-1], legs, spool)
                if stitch is not None:
                    found.append(Plan(walk, stitch, smaller_piece(open_cells, stitch)))
    return sorted((plan for plan in found if plan.gain), key=Plan.estimate, reverse=True)


def press_for(path: tuple[Point, ...], index: int, stitch_from: int) -> str:
    name = NAMES[heading_to(path[index], path[index + 1])]
    return f"A+{name}" if index >= stitch_from else name


def survives(ram: bytearray, frames: int) -> bool:
    for _ in range(frames):
        if ram[MODE] in FAILED:
            return False
        if ram[MODE] != PLAY:
            return True
        cartridge.step(ram, buttons_of(""))
    return True


def simulate(ram: Memory, plan: Plan) -> tuple[list[str], bytearray] | None:
    sim, presses = bytearray(ram), list[str]()
    path = plan.walk + plan.stitch[1:]
    stitch_from, index, held = len(plan.walk) - 1, 0, ""
    stitches = word(sim, STITCHES)
    limit = len(path) * PIXELS_PER_STEP * 2 + FRAME_SLACK
    while word(sim, STITCHES) == stitches:
        if sim[MODE] != PLAY or len(presses) > limit:
            return None
        if aligned(sim):
            here = needle_point(sim)
            if index + 1 < len(path) and here == path[index + 1]:
                index += 1
            if here != path[index] or index + 1 >= len(path):
                return None
            held = press_for(path, index, stitch_from)
        presses.append(held)
        cartridge.step(sim, buttons_of(held))
    return (presses, sim) if survives(bytearray(sim), SAFETY_FRAMES) else None


def dodge(ram: Memory) -> list[str] | None:
    for direction in DIRECTIONS:
        sim, presses = bytearray(ram), [NAMES[direction]] * (DODGE_STEPS * PIXELS_PER_STEP // SEAM_SPEED)
        for held in presses:
            cartridge.step(sim, buttons_of(held))
        if sim[MODE] == PLAY and survives(sim, SAFETY_FRAMES):
            return presses
    return None


def next_presses(ram: Memory, settings: Settings) -> list[str]:
    best: tuple[float, list[str]] | None = None
    for plan in plans(ram, settings)[: settings.simulated]:
        outcome = simulate(ram, plan)
        if outcome is None:
            continue
        presses, after = outcome
        rate = (word(after, SEWN) - word(ram, SEWN)) / (len(presses) + FRAME_SLACK)
        if best is None or rate > best[0]:
            best = (rate, presses)
    if best is not None:
        return best[1]
    return dodge(ram) or [""] * WAIT_FRAMES


def driver_presses(ram: Memory, settings: Settings) -> list[str]:
    if ram[MODE] == PLAY:
        return next_presses(ram, settings)
    if ram[MODE] == STORY:
        return SKIP
    return ["START" if ram[MODE] == TITLE else ""]
