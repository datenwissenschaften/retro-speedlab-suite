import heapq
from dataclasses import dataclass
from functools import lru_cache
from string import capwords
from typing import ClassVar

from retrospeedlab.games.fusehop.codes import (
    CLEAR,
    COLLAPSE,
    CRATE,
    FLYOVER,
    INTRO,
    LANDING,
    LIFT,
    LOST,
    PIN,
    PLAY,
    SPIKES,
    STEPS,
    STORY,
    TITLE,
    WON,
)
from retrospeedlab.games.fusehop.layout import (
    AIRBORNE,
    BORER_HP,
    BORER_X,
    BORER_Y,
    CAPACITY,
    CHAMBER,
    ENDLESS,
    FUSE,
    GRID,
    HERO_X,
    HERO_Y,
    JAR_FUSE,
    JAR_SIZE,
    JAR_TILE,
    JARS,
    LIVES,
    MINE,
    MODE,
)
from retrospeedlab.games.fusehop.mines import LAST_MINE, MINE_NAMES
from retrospeedlab.games.fusehop.tuning import (
    BORER_LIFE,
    BORER_SIZE,
    CHAMBERS_PER_MINE,
    COLUMNS,
    FIELD_HEIGHT,
    FIELD_WIDTH,
    FIRST_FUSE,
    HOP_TILES,
    JAR_SLOTS,
    ROWS,
    TILE,
    TILES,
)
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 4
CRATE_WEIGHT = 4
TILE_PROGRESS = 16
FAR_AWAY = TILES * CRATE_WEIGHT * TILE_PROGRESS
PIN_PROGRESS = 2 * FAR_AWAY
THREAT_PROGRESS = PIN_PROGRESS // 2
CHAMBER_PROGRESS = 16 * PIN_PROGRESS
HIT_PROGRESS = CHAMBER_PROGRESS // (BORER_LIFE + 1)
PLAY_MODES = frozenset({INTRO, PLAY, CLEAR})
DIRECTIONS = ("UP", "DOWN", "LEFT", "RIGHT")
UNREACHABLE = TILES * CRATE_WEIGHT
WALKS = LANDING | {SPIKES}
BREAKABLE = frozenset({CRATE, PIN})
PIN_SLOTS = 8
CACHED_GRIDS = 4096

ACTIONS: dict[str, Press] = {
    **{f"walk {name.lower()}": held(name, FRAMES_PER_DECISION) for name in DIRECTIONS},
    **{f"drop jar {name.lower()}": tapped("A", name, FRAMES_PER_DECISION) for name in DIRECTIONS},
    **{f"kick {name.lower()}": tapped("B", name, FRAMES_PER_DECISION) for name in DIRECTIONS},
    "drop jar": tapped("A", "", FRAMES_PER_DECISION),
    "wait": held("", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def lanes(tile: int) -> tuple[tuple[int, ...], ...]:
    row, column = divmod(tile, COLUMNS)
    found: list[tuple[int, ...]] = []
    for step_x, step_y in STEPS:
        spots = [(row + step_y * hop, column + step_x * hop) for hop in range(1, HOP_TILES + 1)]
        found.append(tuple(r * COLUMNS + c for r, c in spots if 0 <= r < ROWS and 0 <= c < COLUMNS))
    return tuple(found)


LANES = tuple(lanes(tile) for tile in range(TILES))


def moves(grid: bytes, tile: int) -> list[tuple[int, int]]:
    found: list[tuple[int, int]] = []
    for lane in LANES[tile]:
        for hop, there in enumerate(lane, 1):
            here = grid[there]
            if hop == 1 and here in WALKS:
                found.append((there, 1))
            elif hop == 1 and here in BREAKABLE:
                found.append((there, CRATE_WEIGHT))
            elif hop > 1 and here in LANDING:
                found.append((there, hop + CRATE_WEIGHT))
            if here not in FLYOVER:
                break
    return found


def near(tile: int, other: int) -> bool:
    return abs(tile // COLUMNS - other // COLUMNS) <= 1 and abs(tile % COLUMNS - other % COLUMNS) <= 1


AREAS = tuple(tuple(other for other in range(TILES) if near(tile, other)) for tile in range(TILES))


@lru_cache(maxsize=CACHED_GRIDS)
def weighted_distances(grid: bytes) -> tuple[int, ...]:
    pins = [tile for tile in range(TILES) if grid[tile] == PIN]
    goals = pins or [tile for tile in range(TILES) if grid[tile] == LIFT]
    far = [UNREACHABLE] * TILES
    frontier = [(0, goal) for goal in goals]
    for goal in goals:
        far[goal] = 0
    while frontier:
        cost, tile = heapq.heappop(frontier)
        if cost > far[tile]:
            continue
        for there, extra in moves(grid, tile):
            if cost + extra < far[there]:
                far[there] = cost + extra
                heapq.heappush(frontier, (cost + extra, there))
    return tuple(far)


@dataclass(frozen=True)
class FusehopRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "mine": Shown("Mine", True),
        "chamber": Shown("Chamber", True),
        "lives": Shown("Lives", False),
        "pins": Shown("Pins left", False),
        "jars": Shown("Jars", False),
        "borer": Shown("Borer armor", False),
    }
    mode: int = ram(MODE)
    mine: int = ram(MINE)
    chamber: int = ram(CHAMBER)
    endless: int = ram(ENDLESS)
    lives: int = ram(LIVES)
    capacity: int = ram(CAPACITY)
    fuse: int = ram(FUSE)
    airborne: int = ram(AIRBORNE)
    hero_x: int = ram(HERO_X)
    hero_y: int = ram(HERO_Y)
    borer_hp: int = ram(BORER_HP)
    borer_x: int = ram(BORER_X)
    borer_y: int = ram(BORER_Y)
    grid: list[int] = ram_array(GRID, TILES)
    jar_bytes: list[int] = ram_array(JARS, JAR_SLOTS * JAR_SIZE)

    def campaign(self) -> bool:
        return not self.endless and self.mine <= LAST_MINE and self.chamber < CHAMBERS_PER_MINE

    def in_play(self) -> bool:
        return self.campaign() and self.mode in PLAY_MODES

    def on_field(self) -> bool:
        return self.hero_x < FIELD_WIDTH and self.hero_y < FIELD_HEIGHT

    def tile(self) -> int:
        return self.hero_y // TILE * COLUMNS + self.hero_x // TILE

    def at_borer(self) -> bool:
        return self.mine == LAST_MINE and self.chamber == CHAMBERS_PER_MINE - 1

    def pins(self) -> int:
        return self.grid.count(PIN)

    def lit(self) -> list[int]:
        slots = range(0, len(self.jar_bytes), JAR_SIZE)
        return [self.jar_bytes[slot + JAR_TILE] for slot in slots if self.jar_bytes[slot]]

    def burning(self) -> int:
        slots = range(0, len(self.jar_bytes), JAR_SIZE)
        return sum(
            max(0, FIRST_FUSE - self.jar_bytes[slot + JAR_FUSE])
            for slot in slots
            if self.jar_bytes[slot]
            and any(self.grid[tile] in BREAKABLE for tile in AREAS[self.jar_bytes[slot + JAR_TILE] % TILES])
        )

    def threatened(self) -> int:
        lit = self.lit()
        return sum(1 for tile in range(TILES) if self.grid[tile] == PIN and any(near(tile, jar) for jar in lit))

    def describe(self) -> dict[str, int]:
        return {
            "mine": self.mine,
            "chamber": self.chamber,
            "lives": self.lives,
            "pins": self.pins(),
            "jars": self.capacity,
            "borer": min(self.borer_hp, BORER_LIFE),
        }

    def guide(self) -> int:
        return max(0, FAR_AWAY - weighted_distances(bytes(self.grid))[self.tile()] * TILE_PROGRESS)

    def borer_guide(self) -> int:
        center_x, center_y = self.borer_x + BORER_SIZE // 2, self.borer_y + BORER_SIZE // 2
        gap = (abs(center_x - self.hero_x) + abs(center_y - self.hero_y)) // TILE
        hits = BORER_LIFE - min(self.borer_hp, BORER_LIFE)
        return hits * HIT_PROGRESS + max(0, TILES - gap)

    def progress(self) -> int:
        if not self.in_play() or not self.on_field():
            return 0
        chambers = self.chamber * CHAMBER_PROGRESS
        if self.mode == CLEAR:
            return chambers + CHAMBER_PROGRESS
        if self.at_borer():
            return chambers + self.borer_guide()
        blown = max(0, PIN_SLOTS - self.pins()) * PIN_PROGRESS
        return chambers + blown + self.threatened() * THREAT_PROGRESS + self.burning() + self.guide()

    def position(self) -> Position | None:
        if not self.in_play() or not self.on_field():
            return None
        area = self.mine * CHAMBERS_PER_MINE + self.chamber
        return Position(area, self.hero_x, self.hero_y, self.pins(), bool(self.airborne))

    def remaining_lives(self) -> int:
        return self.lives

    def level(self) -> int:
        return self.mine

    def dynamics(self) -> tuple[int, ...]:
        return self.pins(), self.capacity, self.fuse, min(self.borer_hp, BORER_LIFE), len(self.lit())

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode in (LOST, COLLAPSE)

    def finished(self) -> bool:
        return self.mode in WON


class BorersDeep(Stage[FusehopRam]):
    goal = "Defeat the Tunnel Borer"
    number = 5
    following = None


class BrineWorks(Stage[FusehopRam]):
    goal = "Blast through Brine Works"
    number = 4
    following = BorersDeep


class GlowmossSeam(Stage[FusehopRam]):
    goal = "Blast through Glowmoss Seam"
    number = 3
    following = BrineWorks


class CinderShaft(Stage[FusehopRam]):
    goal = "Blast through Cinder Shaft"
    number = 2
    following = GlowmossSeam


class SaltpanGallery(Stage[FusehopRam]):
    goal = "Blast through Saltpan Gallery"
    number = 1
    following = CinderShaft


class OchreDrift(Stage[FusehopRam]):
    goal = "Blast through Ochre Drift"
    number = 0
    following = SaltpanGallery


class FusehopMenu(Menu[FusehopRam]):
    first_stage = OchreDrift


STAGE_CLASSES = (OchreDrift, SaltpanGallery, CinderShaft, GlowmossSeam, BrineWorks, BorersDeep)


class Wrapper(StateMachineGymWrapper[FusehopRam]):
    start_state_cls = FusehopMenu
    state_classes = (FusehopMenu, *STAGE_CLASSES)
    ram_info_cls = FusehopRam
    action_table = ACTION_TABLE
    levels = tuple((capwords(name), (stage,)) for name, stage in zip(MINE_NAMES, STAGE_CLASSES, strict=True))
