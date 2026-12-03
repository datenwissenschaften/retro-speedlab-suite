import heapq
from collections import deque
from dataclasses import dataclass, field

from retrospeedlab.games.keytooth import cartridge
from retrospeedlab.games.keytooth.boss import CHARGE, boss_point, exposed
from retrospeedlab.games.keytooth.codes import (
    ALTAR,
    EAST,
    LOCK,
    LOCKED,
    NORTH,
    PLAY,
    SOLID,
    SOUTH,
    SPIKES,
    STAIRS,
    TOOTH,
    WEST,
)
from retrospeedlab.games.keytooth.foes import foe_point, living
from retrospeedlab.games.keytooth.graph import passages
from retrospeedlab.games.keytooth.harm import hero_point
from retrospeedlab.games.keytooth.layout import (
    ALTAR_USED,
    BITE_COOLDOWN,
    BOSS_MODE,
    DASH_COOLDOWN,
    LOOSE,
    LOOSE_LIFE,
    LOOSE_SIZE,
    LOOSE_SLOTS,
    LOOSE_X,
    LOOSE_Y,
    MODE,
    RELICS,
    ROOM,
    TEETH,
)
from retrospeedlab.games.keytooth.pickups import orb_centers, room_tooth_taken
from retrospeedlab.games.keytooth.plans import FloorPlan, RoomPlan, edge_of
from retrospeedlab.games.keytooth.stage import barred, cleared, floor_plan, opened, tile_at
from retrospeedlab.games.keytooth.tuning import HERO_HALF, MAX_TEETH, TILE
from retrospeedlab.games.shared.pad import buttons_of

Tile = tuple[int, int]
HALF = TILE // 2
STEPS = {EAST: (1, 0), WEST: (-1, 0), NORTH: (0, -1), SOUTH: (0, 1)}
GAPS = {EAST: (16, 6), WEST: (-1, 6), NORTH: (7, -1), SOUTH: (7, 13)}
DOOR_TILES = {EAST: (15, 6), WEST: (0, 6), NORTH: (7, 0), SOUTH: (7, 12)}
INNER_TILES = {EAST: (14, 6), WEST: (1, 6), NORTH: (7, 1), SOUTH: (7, 11)}
PUSHES = {EAST: "RIGHT", WEST: "LEFT", NORTH: "UP", SOUTH: "DOWN"}
OPPOSITES = {"RIGHT": "LEFT", "LEFT": "RIGHT", "UP": "DOWN", "DOWN": "UP"}
LOCK_COST = 3
BLOCKED_COST = 100
BITE_RANGE = 24
OVERLAP = 12
BOSS_RANGE = 30
BOSS_TOO_CLOSE = 22
GREED_RANGE = 56
DODGE_RANGE = 90
WARY_RANGE = 52
EVADE_STEP = 20
ROOM_MIDDLE = (128, 104)
COMPASS = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))
FIGHT_RANGE = 34
SIGHT_STEP = 4
DEADZONE = 1


@dataclass
class Pilot:
    previous: str = ""
    presses: list[str] = field(default_factory=lambda: [])

    def fly(self, ram: bytearray) -> str:
        names = self.decide(ram)
        if "A" in self.previous.split("+") and "A" in names.split("+"):
            names = "+".join(part for part in names.split("+") if part != "A")
        if "B" in self.previous.split("+") and "B" in names.split("+"):
            names = "+".join(part for part in names.split("+") if part != "B")
        self.previous = names
        self.presses.append(names)
        cartridge.step(ram, buttons_of(names))
        return names

    def decide(self, ram: bytearray) -> str:
        if ram[MODE] != PLAY:
            return ""
        plan = floor_plan(ram)
        here = plan.room(ram[ROOM])
        hero = hero_point(ram)
        if here.boss and not cleared(ram, ram[ROOM]):
            return duel(ram, plan, hero)
        foe = nearest_foe(ram, hero)
        must_fight = barred(ram, plan, ram[ROOM])
        if foe is not None and (must_fight or close(hero, foe, FIGHT_RANGE)):
            return attack(ram, plan, hero, foe)
        return travel(ram, plan, hero, goal_point(ram, plan, here, hero))


def close(first: tuple[int, int], second: tuple[int, int], reach: int) -> bool:
    return (first[0] - second[0]) ** 2 + (first[1] - second[1]) ** 2 <= reach * reach


def nearest_foe(ram: bytearray, hero: tuple[int, int]) -> tuple[int, int] | None:
    foes = [foe_point(ram, slot) for slot in living(ram)]
    if not foes:
        return None
    return min(foes, key=lambda point: (point[0] - hero[0]) ** 2 + (point[1] - hero[1]) ** 2)


def room_cost(ram: bytearray, plan: FloorPlan, index: int, direction: int, kind: int) -> int:
    edge = edge_of(index, direction)
    if kind != LOCKED or edge is None or opened(ram, edge):
        return 1
    return LOCK_COST if ram[TEETH] >= 2 else BLOCKED_COST


def exit_direction(ram: bytearray, plan: FloorPlan) -> int | None:
    goal, start = plan.exit_room(), ram[ROOM]
    best: dict[int, int] = {start: 0}
    first: dict[int, int] = {}
    queue = [(0, start)]
    while queue:
        cost, index = heapq.heappop(queue)
        if index == goal:
            return first[index] if index in first else None
        for direction, other, kind in passages(plan, index):
            total = cost + room_cost(ram, plan, index, direction, kind)
            if other not in best or total < best[other]:
                best[other] = total
                first[other] = first[index] if index in first else direction
                heapq.heappush(queue, (total, other))
    return None


def wanted_items(ram: bytearray, plan: FloorPlan, here: RoomPlan) -> list[tuple[int, int]]:
    points: list[tuple[int, int]] = []
    if ram[TEETH] < MAX_TEETH:
        points += [(ram[base + LOOSE_X], ram[base + LOOSE_Y]) for base in loose_slots() if ram[base + LOOSE_LIFE]]
        tooth = here.item(TOOTH)
        if tooth is not None and not room_tooth_taken(ram, ram[ROOM]):
            points.append((tooth.column * TILE + HALF, tooth.row * TILE + HALF))
    altar = here.item(ALTAR)
    if altar is not None and not ram[ALTAR_USED]:
        choice = 0 if not ram[RELICS] >> plan.relics[0] & 1 else 1
        points.append(orb_centers(altar.column, altar.row)[choice])
    return points


def loose_slots() -> range:
    return range(LOOSE, LOOSE + LOOSE_SLOTS * LOOSE_SIZE, LOOSE_SIZE)


def goal_point(ram: bytearray, plan: FloorPlan, here: RoomPlan, hero: tuple[int, int]) -> tuple[int, int]:
    greedy = [point for point in wanted_items(ram, plan, here) if close(hero, point, GREED_RANGE)]
    if greedy:
        return greedy[0]
    stairs = here.item(STAIRS)
    if stairs is not None:
        return stairs.column * TILE + HALF, stairs.row * TILE + HALF
    if here.item(ALTAR) is not None and not ram[ALTAR_USED]:
        return wanted_items(ram, plan, here)[-1]
    direction = exit_direction(ram, plan)
    if direction is None:
        return hero
    column, row = GAPS[direction]
    return column * TILE + HALF, row * TILE + HALF


def passable(ram: bytearray, plan: FloorPlan, tile: Tile) -> bool:
    code = tile_at(ram, plan, *tile)
    return code not in SOLID and code != SPIKES


def path(ram: bytearray, plan: FloorPlan, start: Tile, goal: Tile) -> list[Tile]:
    previous: dict[Tile, Tile] = {}
    seen, queue = {start}, deque([start])
    while queue:
        tile = queue.popleft()
        if tile == goal:
            break
        for dx, dy in STEPS.values():
            step = (tile[0] + dx, tile[1] + dy)
            inside = -1 <= step[0] <= 16 and -1 <= step[1] <= 13
            if inside and step not in seen and (step == goal or passable(ram, plan, step)):
                seen.add(step)
                previous[step] = tile
                queue.append(step)
    if goal not in seen:
        return []
    route = [goal]
    while route[-1] != start:
        route.append(previous[route[-1]])
    return route[::-1]


def clear_line(ram: bytearray, plan: FloorPlan, start: tuple[int, int], end: tuple[int, int]) -> bool:
    steps = max(abs(end[0] - start[0]), abs(end[1] - start[1])) // SIGHT_STEP + 1
    for index in range(steps + 1):
        x = start[0] + (end[0] - start[0]) * index // steps
        y = start[1] + (end[1] - start[1]) * index // steps
        for cx in (x - HERO_HALF - 1, x + HERO_HALF):
            for cy in (y - HERO_HALF - 1, y + HERO_HALF):
                if not passable(ram, plan, (cx // TILE, cy // TILE)):
                    return False
    return True


def waypoint(ram: bytearray, plan: FloorPlan, hero: tuple[int, int], goal: tuple[int, int]) -> tuple[int, int]:
    if clear_line(ram, plan, hero, goal):
        return goal
    route = path(ram, plan, (hero[0] // TILE, hero[1] // TILE), (goal[0] // TILE, goal[1] // TILE))
    centers = [(column * TILE + HALF, row * TILE + HALF) for column, row in route[1:]]
    for point in reversed(centers):
        if clear_line(ram, plan, hero, point):
            return point
    return centers[0] if centers else goal


def toward(dx: int, dy: int) -> str:
    names: list[str] = []
    if dy < -DEADZONE:
        names.append("UP")
    if dy > DEADZONE:
        names.append("DOWN")
    if dx < -DEADZONE:
        names.append("LEFT")
    if dx > DEADZONE:
        names.append("RIGHT")
    return "+".join(names)


def center(tile: Tile) -> tuple[int, int]:
    return tile[0] * TILE + HALF, tile[1] * TILE + HALF


def travel(ram: bytearray, plan: FloorPlan, hero: tuple[int, int], goal: tuple[int, int]) -> str:
    push = ""
    for direction, gap in GAPS.items():
        if center(gap) == goal and tile_at(ram, plan, *DOOR_TILES[direction]) == LOCK:
            goal, push = center(INNER_TILES[direction]), PUSHES[direction]
    target = waypoint(ram, plan, hero, goal)
    names = toward(target[0] - hero[0], target[1] - hero[1])
    if not push:
        return names
    kept = [part for part in names.split("+") if part and part != OPPOSITES[push]]
    return "+".join(kept if push in kept else [*kept, push])


def facing_names(dx: int, dy: int) -> str:
    names: list[str] = []
    if 2 * abs(dy) > abs(dx):
        names.append("UP" if dy < 0 else "DOWN")
    if 2 * abs(dx) > abs(dy):
        names.append("LEFT" if dx < 0 else "RIGHT")
    return "+".join(names)


def attack(ram: bytearray, plan: FloorPlan, hero: tuple[int, int], foe: tuple[int, int]) -> str:
    dx, dy = foe[0] - hero[0], foe[1] - hero[1]
    if close(hero, foe, BITE_RANGE) and (close(hero, foe, OVERLAP) or clear_line(ram, plan, hero, foe)):
        return f"{facing_names(dx, dy)}+A" if not ram[BITE_COOLDOWN] else facing_names(-dx, -dy)
    return travel(ram, plan, hero, foe)


def evade(ram: bytearray, plan: FloorPlan, hero: tuple[int, int], threat: tuple[int, int]) -> str:
    best, choice = -1, ""
    for dx, dy in COMPASS:
        spot = (hero[0] + dx * EVADE_STEP, hero[1] + dy * EVADE_STEP)
        if not clear_line(ram, plan, hero, spot):
            continue
        room_center = (spot[0] - ROOM_MIDDLE[0]) ** 2 + (spot[1] - ROOM_MIDDLE[1]) ** 2
        score = (spot[0] - threat[0]) ** 2 + (spot[1] - threat[1]) ** 2 - room_center // 4
        if score > best:
            best, choice = score, toward(dx * EVADE_STEP, dy * EVADE_STEP)
    return choice


def duel(ram: bytearray, plan: FloorPlan, hero: tuple[int, int]) -> str:
    foe = nearest_foe(ram, hero)
    if foe is not None and close(hero, foe, FIGHT_RANGE):
        return attack(ram, plan, hero, foe)
    boss = boss_point(ram)
    dx, dy = boss[0] - hero[0], boss[1] - hero[1]
    if ram[BOSS_MODE] == CHARGE and close(hero, boss, DODGE_RANGE) and not ram[DASH_COOLDOWN]:
        return f"{facing_names(-dy, dx)}+B"
    if not exposed(ram):
        return evade(ram, plan, hero, boss) if close(hero, boss, WARY_RANGE) else ""
    if close(hero, boss, BOSS_TOO_CLOSE):
        return evade(ram, plan, hero, boss)
    if close(hero, boss, BOSS_RANGE):
        return f"{facing_names(dx, dy)}+A" if not ram[BITE_COOLDOWN] else facing_names(dx, dy)
    return travel(ram, plan, hero, boss)
