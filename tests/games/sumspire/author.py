import heapq
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import triple
from retrospeedlab.games.speedrun.common import held, repressed, tapped
from retrospeedlab.games.speedrun.routes import compressed, format_route, load_route
from retrospeedlab.games.sumspire import cartridge
from retrospeedlab.games.sumspire.codes import CLEAR, DEFEATED, DOOR, INTRO, LARGE, MINION, PLAY, WIN
from retrospeedlab.games.sumspire.floors import CRUMBLE, LEDGE, SOLID, SPIKE, SPRING, TOWERS, Floor
from retrospeedlab.games.sumspire.foes import foe_bases, foe_center, living
from retrospeedlab.games.sumspire.glub import load_glub
from retrospeedlab.games.sumspire.hero import size_for
from retrospeedlab.games.sumspire.king import load_king
from retrospeedlab.games.sumspire.layout import (
    EATEN,
    FLOOR,
    FOE_KIND,
    FOE_VALUE,
    HEALTH,
    LEVEL,
    MODE,
    POWER,
    SIZE,
    SPAWN_SIDE,
)
from retrospeedlab.games.sumspire.towers import TOWER_PLANS
from retrospeedlab.games.sumspire.tuning import COLUMNS, ROWS, TILE

FRAMES_PER_ACTION = 6
ACTIONS = {
    "right": held("RIGHT", FRAMES_PER_ACTION),
    "left": held("LEFT", FRAMES_PER_ACTION),
    "wait": held("", FRAMES_PER_ACTION),
    "jump right": repressed("A", "RIGHT", FRAMES_PER_ACTION),
    "jump left": repressed("A", "LEFT", FRAMES_PER_ACTION),
    "jump": repressed("A", "", FRAMES_PER_ACTION),
    "float right": held("A+RIGHT", FRAMES_PER_ACTION),
    "float left": held("A+LEFT", FRAMES_PER_ACTION),
    "float": held("A", FRAMES_PER_ACTION),
    "lunge right": tapped("B", "RIGHT", FRAMES_PER_ACTION),
    "lunge left": tapped("B", "LEFT", FRAMES_PER_ACTION),
    "lunge hop right": ("B+RIGHT", "RIGHT", "RIGHT", "A+RIGHT", "A+RIGHT", "A+RIGHT"),
    "lunge hop left": ("B+LEFT", "LEFT", "LEFT", "A+LEFT", "A+LEFT", "A+LEFT"),
}
PRESSES = tuple(tuple(buttons_of(names) for names in press) for press in ACTIONS.values())
NAMES = tuple(ACTIONS.values())
SPEED = 3.0
CLIMB_COST = 1.4
GREED = 2.5
TIME_BUCKET = 60
UNREACHABLE = 1_000_000
NEARBY = (0, -1, 1, -2, 2)
BLOCKED = (SOLID, SPRING, CRUMBLE)
SUPPORTS = (SOLID, SPRING, CRUMBLE, LEDGE)
UNSAFE = (SOLID, SPRING, CRUMBLE, SPIKE)
JUMP_REACH = (4, 3, 2)
SPRING_REACH = 5
SIDE_REACH = 4
JUMP_PENALTY = 8
KING = "K"
KING_HEALTH = 2
SPAWN_LANDING = 120

Check = Callable[[bytes], bool]
Aim = Callable[[bytes], tuple[int, int]]

app = typer.Typer()


@dataclass(slots=True, frozen=True)
class Grain:
    cell: int
    velocity_shift: int
    expansions: int


FLOOR_GRAIN = Grain(2, 7, 25_000)
KING_GRAIN = Grain(6, 9, 40_000)


@dataclass(slots=True)
class Node:
    ram: bytes
    frames: int
    parent: int
    action: int


def advanced(ram: bytes, action: int) -> bytes:
    live = bytearray(ram)
    for buttons in PRESSES[action]:
        cartridge.step(live, buttons)
    return bytes(live)


def distance(start: tuple[int, int], end: tuple[int, int]) -> float:
    return max(abs(end[0] - start[0]), abs(end[1] - start[1]) * CLIMB_COST)


def cost_to(ram: bytes, aim: Aim) -> float:
    glub = load_glub(ram)
    target = aim(ram)
    floor = TOWERS[ram[LEVEL]].floors[ram[FLOOR]]
    goal = standing_cell(floor, glub.size, target)
    costs = navigation(ram[LEVEL], ram[FLOOR], glub.size, goal)
    below = (standing_cell(floor, glub.size, (glub.center_x + offset * TILE, glub.bottom)) for offset in NEARBY)
    start = next((cell for cell in below if cell in costs), None)
    if start is None:
        return UNREACHABLE
    if start == goal:
        return distance((glub.center_x, glub.center_y), target) / SPEED
    return (costs[start] + distance(cell_center(goal), target)) / SPEED


def cell_center(cell: tuple[int, int]) -> tuple[int, int]:
    return cell[0] * TILE + TILE // 2, cell[1] * TILE + TILE // 2


def standable(floor: Floor, size: int, column: int, row: int) -> bool:
    if not 0 < column < COLUMNS - 1 or not 0 < row < ROWS - 1:
        return False
    below = floor.kinds[(row + 1) * COLUMNS + column]
    supports = below in (SOLID, LEDGE, SPRING) or (below == CRUMBLE and size != LARGE)
    here = floor.kinds[row * COLUMNS + column]
    above = floor.kinds[(row - 1) * COLUMNS + column]
    return supports and here not in UNSAFE and (size != LARGE or above not in BLOCKED)


def standing_cell(floor: Floor, size: int, spot: tuple[int, int]) -> tuple[int, int]:
    column, row = max(1, min(COLUMNS - 2, spot[0] // TILE)), max(1, min(ROWS - 2, spot[1] // TILE))
    while row < ROWS - 2 and not standable(floor, size, column, row):
        row += 1
    return column, row


def reach(floor: Floor, size: int, cell: tuple[int, int]) -> int:
    column, row = cell
    return SPRING_REACH if floor.kinds[(row + 1) * COLUMNS + column] == SPRING else JUMP_REACH[size]


def kind(floor: Floor, column: int, row: int) -> int:
    return floor.kinds[row * COLUMNS + column]


def open_drop(floor: Floor, column: int, top: int, bottom: int) -> bool:
    return all(kind(floor, column, row) not in SUPPORTS for row in range(top, bottom + 1))


def open_climb(floor: Floor, column: int, top: int, bottom: int) -> bool:
    return all(kind(floor, column, row) not in BLOCKED for row in range(top, bottom + 1))


def passable(floor: Floor, cell: tuple[int, int], target: tuple[int, int]) -> bool:
    (column, row), (target_column, target_row) = cell, target
    if target_row > row:
        return open_drop(floor, target_column, row, target_row)
    if target_row < row:
        return open_climb(floor, column, target_row, row - 1) or open_climb(floor, target_column, target_row, row)
    step = 1 if target_column > column else -1
    return all(kind(floor, between, row) not in BLOCKED for between in range(column + step, target_column, step))


def moves(floor: Floor, size: int, cell: tuple[int, int]) -> list[tuple[tuple[int, int], int]]:
    column, row = cell
    found: list[tuple[tuple[int, int], int]] = []
    height = reach(floor, size, cell)
    for target_row in range(1, ROWS - 1):
        for side in range(-SIDE_REACH, SIDE_REACH + 1):
            target = (column + side, target_row)
            rise = row - target_row
            if target == cell or rise > height or not standable(floor, size, *target):
                continue
            if not passable(floor, cell, target):
                continue
            found.append((target, max(abs(side), abs(rise)) * TILE + JUMP_PENALTY * (rise > 0)))
    return found


@cache
def navigation(level: int, floor_number: int, size: int, goal: tuple[int, int]) -> dict[tuple[int, int], int]:
    floor = TOWERS[level].floors[floor_number]
    cells = [(column, row) for row in range(ROWS) for column in range(COLUMNS) if standable(floor, size, column, row)]
    incoming: dict[tuple[int, int], list[tuple[tuple[int, int], int]]] = {cell: [] for cell in cells}
    for cell in cells:
        for target, cost in moves(floor, size, cell):
            incoming[target].append((cell, cost))
    costs = {goal: 0}
    queue = [(0, goal)]
    while queue:
        cost, cell = heapq.heappop(queue)
        if cost > costs[cell] or cell not in incoming:
            continue
        for source, step in incoming[cell]:
            if source not in costs or cost + step < costs[source]:
                costs[source] = cost + step
                heapq.heappush(queue, (cost + step, source))
    return costs


def grown(ram: bytes) -> int:
    return max(ram[SIZE], size_for(TOWERS[ram[LEVEL]], triple(ram, POWER)))


def key_of(ram: bytes, grain: Grain) -> tuple[int, ...]:
    glub = load_glub(ram)
    alive = sum(1 << index for index, base in enumerate(foe_bases()) if ram[base + FOE_KIND])
    return (
        glub.left // grain.cell,
        glub.top // grain.cell,
        glub.vx >> grain.velocity_shift,
        glub.vy >> grain.velocity_shift,
        glub.grounded,
        glub.lunge_ready,
        glub.size,
        alive,
        ram[EATEN],
        triple(ram, POWER),
    )


def path_of(nodes: list[Node], index: int) -> list[str]:
    presses: list[str] = []
    while nodes[index].parent >= 0:
        presses = list(NAMES[nodes[index].action]) + presses
        index = nodes[index].parent
    return presses


def search(start: bytes, done: Check, aim: Aim, health: int, grain: Grain, size_cap: int) -> tuple[list[str], bytes]:
    nodes = [Node(start, 0, -1, -1)]
    frontier = [(cost_to(start, aim) * GREED, 0)]
    seen: dict[tuple[int, ...], int] = {}
    for _ in range(grain.expansions):
        if not frontier:
            break
        _, index = heapq.heappop(frontier)
        node = nodes[index]
        for action in range(len(PRESSES)):
            ram = advanced(node.ram, action)
            frames = node.frames + FRAMES_PER_ACTION
            if done(ram) and grown(ram) <= size_cap:
                nodes.append(Node(ram, frames, index, action))
                return path_of(nodes, len(nodes) - 1), ram
            if ram[MODE] != PLAY or ram[HEALTH] < health or grown(ram) > size_cap:
                continue
            key = key_of(ram, grain) + (frames // TIME_BUCKET,)
            if key in seen and seen[key] <= frames:
                continue
            seen[key] = frames
            nodes.append(Node(ram, frames, index, action))
            heapq.heappush(frontier, (frames + cost_to(ram, aim) * GREED, len(nodes) - 1))
    best = min(nodes, key=lambda node: cost_to(node.ram, aim))
    glub = load_glub(best.ram)
    raise RuntimeError(f"No route found; closest at {glub.center_x},{glub.center_y} aiming {aim(best.ram)}")


def marker_slots(tower: int, floor: int) -> dict[str, int]:
    plan = TOWER_PLANS[tower].floors[floor]
    markers = [char for line in plan.rows for char in line if char in plan.foes]
    return {marker: slot for slot, marker in enumerate(markers)}


def door_spot(floor: Floor) -> tuple[int, int]:
    if floor.door is None:
        raise ValueError(f"{floor.label} has no door")
    column, row = floor.door
    return column * 16 + 8, row * 16


def eaten(slot: int) -> Check:
    base = foe_bases()[slot]
    return lambda ram: ram[MODE] == PLAY and not ram[base + FOE_KIND]


def at_slot(slot: int) -> Aim:
    base = foe_bases()[slot]
    return lambda ram: foe_center(ram, base)


def through_door(ram: bytes) -> bool:
    return ram[MODE] == DOOR


def nearest_minion(ram: bytes) -> tuple[int, int]:
    glub = load_glub(ram)
    minions = [foe_center(ram, base) for base in living(ram) if ram[base + FOE_KIND] == MINION]
    if not minions:
        floor = TOWERS[ram[LEVEL]].floors[ram[FLOOR]]
        column, _ = floor.spawns[ram[SPAWN_SIDE] % len(floor.spawns)]
        return column * TILE + TILE // 2, SPAWN_LANDING
    return min(minions, key=lambda spot: distance((glub.center_x, glub.center_y), spot))


def king_spot(ram: bytes) -> tuple[int, int]:
    king = load_king(ram)
    return king.center_x, king.top + 20


def settle_into_play(ram: bytes, presses: list[str]) -> bytes:
    live = bytearray(ram)
    while live[MODE] != PLAY:
        cartridge.step(live, buttons_of(""))
        presses.append("")
    return bytes(live)


@dataclass(slots=True)
class Author:
    ram: bytes
    presses: list[str]

    def run(self, done: Check, aim: Aim, throne: bool, size_cap: int) -> None:
        health, grain = (KING_HEALTH, KING_GRAIN) if throne else (self.ram[HEALTH], FLOOR_GRAIN)
        found, self.ram = search(self.ram, done, aim, health, grain, size_cap)
        self.presses += found

    def floor(self, order: str) -> None:
        tower, floor = self.ram[LEVEL], self.ram[FLOOR]
        slots = marker_slots(tower, floor)
        planned = triple(self.ram, POWER)
        for marker in order:
            planned += triple(self.ram, foe_bases()[slots[marker]] + FOE_VALUE)
            self.run(eaten(slots[marker]), at_slot(slots[marker]), False, size_for(TOWERS[tower], planned))
        door = door_spot(TOWERS[tower].floors[floor])
        self.run(through_door, lambda ram: door, False, size_for(TOWERS[tower], planned))
        logger.info(f"Tower {tower + 1} floor {floor + 1} done at frame {len(self.presses)}")
        self.ram = settle_into_play(self.ram, self.presses)

    def king(self) -> None:
        while self.ram[MODE] != DEFEATED:
            power, king = triple(self.ram, POWER), load_king(self.ram)
            if power > king.value:
                self.run(lambda ram: ram[MODE] == DEFEATED, king_spot, True, LARGE)
                continue
            count = self.ram[EATEN]
            self.run(lambda ram: ram[MODE] == DEFEATED or ram[EATEN] > count, nearest_minion, True, LARGE)
            logger.info(f"Swallowed a grubling at frame {len(self.presses)}")
        logger.info(f"The Hoard King fell at frame {len(self.presses)}")
        while self.ram[MODE] == DEFEATED:
            self.presses.append("")
            live = bytearray(self.ram)
            cartridge.step(live, buttons_of(""))
            self.ram = bytes(live)


CRASH = "abcdefW"
RISE = "abcdeW"
ORDERS = (
    ("abW", "acW", "gefW", "jhW", "abW", "acbW", "gW", "noW", "hiW", CRASH, RISE),
    ("abcW", "abW", "efW", "iW", "pqW", "agfW", "W", "aW", "gW", CRASH, RISE),
    ("abW", "cdW", "edW", "ghW", "abcdW", "aW", "iW", "hW", CRASH, RISE),
    ("abW", "cdW", "fgW", "ijW", "agbW", "abW", "gW", "ahW", CRASH, RISE),
    ("abcW", "cdW", "fgW", "lmW", "abgW", "fW", "hW", "agW", CRASH, RISE),
    ("abW", "chW", "kiW", "olmnW", "abgW", "gaW", "abW", CRASH, KING),
)
PLAN = tuple((tower, floor, order) for tower, orders in enumerate(ORDERS) for floor, order in enumerate(orders))


def opening() -> Author:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    presses = [""] * 30 + ["START"]
    for names in presses:
        cartridge.step(ram, buttons_of(names))
    author = Author(bytes(ram), presses)
    author.ram = settle_into_play(author.ram, author.presses)
    return author


def resumed(route: Path) -> Author:
    return resumed_from([names for names, frames in load_route(route) for _ in range(frames)])


def resumed_from(presses: list[str]) -> Author:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    for names in presses:
        cartridge.step(ram, buttons_of(names))
    return Author(bytes(ram), list(presses))


@app.command()
def write(output: Path, floors: int) -> None:
    author = resumed(output) if output.exists() else opening()
    done = [(tower, floor) for tower, floor, _ in PLAN].index((author.ram[LEVEL], author.ram[FLOOR]))
    for _, _, order in PLAN[done : done + floors]:
        if order == KING:
            author.king()
        else:
            author.floor(order)
        output.write_text(format_route(compressed(author.presses)), encoding="utf-8")
        logger.info(f"Saved {output} with {len(author.presses)} frames")


def stepped(ram: bytes, names: str) -> bytes:
    live = bytearray(ram)
    cartridge.step(live, buttons_of(names))
    return bytes(live)


def waiting_frames(ram: bytes, presses: list[str]) -> int:
    count = 0
    for names in presses:
        ram = stepped(ram, names)
        count += ram[MODE] in (CLEAR, INTRO)
    return count


@app.command()
def splice(old_route: Path, output: Path, order: str) -> None:
    old = [names for names, frames in load_route(old_route) for _ in range(frames)]
    author = resumed_from([])
    position = 0
    for tower, orders in enumerate(ORDERS):
        if order not in orders:
            continue
        floor = orders.index(order)
        while not (author.ram[LEVEL] == tower and author.ram[FLOOR] == floor and author.ram[MODE] == PLAY):
            author.ram = stepped(author.ram, old[position])
            author.presses.append(old[position])
            position += 1
        before, start = len(author.presses), author.ram
        author.floor(order)
        position += waiting_frames(start, author.presses[before:])
        output.write_text(format_route(compressed(author.presses)), encoding="utf-8")
    for names in old[position:]:
        author.ram = stepped(author.ram, names)
        author.presses.append(names)
    if author.ram[MODE] not in (DEFEATED, WIN):
        raise RuntimeError(f"The spliced route ends in mode {author.ram[MODE]}, not with the king swallowed")
    output.write_text(format_route(compressed(author.presses)), encoding="utf-8")
    logger.info(f"Spliced {output} with {len(author.presses)} frames")


if __name__ == "__main__":
    app()
