from dataclasses import dataclass
from typing import ClassVar

from retrospeedlab.games.keytooth.boss import BOSS_MAX_HP
from retrospeedlab.games.keytooth.codes import SHATTER, STAIRS, STORY, TITLE, WON, WORLD
from retrospeedlab.games.keytooth.doors import door_center
from retrospeedlab.games.keytooth.floors import FLOORS
from retrospeedlab.games.keytooth.graph import exit_distances, toward_exit
from retrospeedlab.games.keytooth.layout import (
    BITE_COOLDOWN,
    BOSS_HP,
    BOSS_X,
    BOSS_Y,
    CLEARED,
    DASH_COOLDOWN,
    DASH_TIMER,
    DEPTH,
    DOORS,
    ENDLESS,
    FOE_KIND,
    FOE_SIZE,
    FOE_SLOTS,
    FOE_X,
    FOE_Y,
    FOES,
    HERO_X,
    HERO_Y,
    KNOCK_TIMER,
    MODE,
    ROOM,
    TEETH,
    TIMER,
)
from retrospeedlab.games.keytooth.plans import FloorPlan, RoomPlan
from retrospeedlab.games.keytooth.tuning import ROOM_SLOTS, SUBPIXELS, TILE
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 4
ROOM_PROGRESS = 4096
BOSS_PROGRESS = 160
KILL_PROGRESS = 512
TOOTH_PROGRESS = 512
HUNT_PROGRESS = 1
CLOSE_PROGRESS = 4
FAR_AWAY = 256
HALF_TILE = TILE // 2
SIGN_BIT_16 = 0x8000
DIRECTIONS = ("UP", "DOWN", "LEFT", "RIGHT", "UP+LEFT", "UP+RIGHT", "DOWN+LEFT", "DOWN+RIGHT")

ACTIONS: dict[str, Press] = {
    **{f"walk {direction.lower()}": held(direction, FRAMES_PER_DECISION) for direction in DIRECTIONS},
    **{f"bite {direction.lower()}": tapped("A", direction, FRAMES_PER_DECISION) for direction in DIRECTIONS},
    **{f"dash {direction.lower()}": tapped("B", direction, FRAMES_PER_DECISION) for direction in DIRECTIONS},
    "wait": held("", FRAMES_PER_DECISION),
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def pair(values: list[int]) -> int:
    return values[0] | values[1] << 8


def signed(values: list[int]) -> int:
    value = pair(values)
    return value - 0x10000 if value & SIGN_BIT_16 else value


@dataclass(frozen=True)
class KeytoothRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "floor": Shown("Floor", True),
        "teeth": Shown("Teeth", False),
        "doors": Shown("Doors opened", False),
        "foes": Shown("Foes in room", False),
        "warden": Shown("Lockwarden", False),
    }
    mode: int = ram(MODE)
    floor: int = ram(DEPTH)
    room: int = ram(ROOM)
    teeth: int = ram(TEETH)
    doors: int = ram(DOORS)
    endless: int = ram(ENDLESS)
    hero_x: list[int] = ram_array(HERO_X, 2)
    hero_y: list[int] = ram_array(HERO_Y, 2)
    dash: int = ram(DASH_TIMER)
    bite_rest: int = ram(BITE_COOLDOWN)
    dash_rest: int = ram(DASH_COOLDOWN)
    knock: int = ram(KNOCK_TIMER)
    cleared: list[int] = ram_array(CLEARED, 2)
    boss_hp: int = ram(BOSS_HP)
    boss_x: list[int] = ram_array(BOSS_X, 2)
    boss_y: list[int] = ram_array(BOSS_Y, 2)
    foe_bytes: list[int] = ram_array(FOES, FOE_SLOTS * FOE_SIZE)
    timer: list[int] = ram_array(TIMER, 3)

    def alive(self) -> int:
        return sum(1 for slot in range(FOE_SLOTS) if self.foe_bytes[slot * FOE_SIZE + FOE_KIND])

    def describe(self) -> dict[str, int]:
        return {
            "floor": self.floor,
            "teeth": self.teeth,
            "doors": self.doors,
            "foes": self.alive(),
            "warden": min(self.boss_hp, BOSS_MAX_HP),
        }

    def plan(self) -> FloorPlan | None:
        if self.endless or self.mode not in WORLD or self.finished() or self.floor >= len(FLOORS):
            return None
        return FLOORS[self.floor]

    def here(self) -> RoomPlan | None:
        plan = self.plan()
        if plan is None or self.room >= ROOM_SLOTS:
            return None
        return plan.rooms[self.room]

    def hero(self) -> tuple[int, int]:
        return signed(self.hero_x) // SUBPIXELS, signed(self.hero_y) // SUBPIXELS

    def position(self) -> Position | None:
        if self.here() is None or self.failed():
            return None
        x, y = self.hero()
        return Position(self.floor * ROOM_SLOTS + self.room, max(0, x), max(0, y), 0, bool(self.dash))

    def level(self) -> int:
        return self.floor

    def target(self, plan: FloorPlan, here: RoomPlan) -> tuple[int, int] | None:
        stairs = here.item(STAIRS)
        if stairs is not None:
            return stairs.column * TILE + HALF_TILE, stairs.row * TILE + HALF_TILE
        direction = toward_exit(plan, self.room)
        return None if direction is None else door_center(direction)

    def closeness(self, plan: FloorPlan, here: RoomPlan) -> int:
        target = self.target(plan, here)
        if target is None:
            return 0
        x, y = self.hero()
        return max(0, FAR_AWAY - abs(target[0] - x) - abs(target[1] - y)) * CLOSE_PROGRESS

    def foe_points(self) -> list[tuple[int, int]]:
        points: list[tuple[int, int]] = []
        for slot in range(FOE_SLOTS):
            base = slot * FOE_SIZE
            if self.foe_bytes[base + FOE_KIND]:
                x = signed(self.foe_bytes[base + FOE_X : base + FOE_X + 2]) // SUBPIXELS
                y = signed(self.foe_bytes[base + FOE_Y : base + FOE_Y + 2]) // SUBPIXELS
                points.append((x, y))
        return points

    def hunting(self, points: list[tuple[int, int]]) -> int:
        if not points:
            return 0
        x, y = self.hero()
        nearest = min(abs(px - x) + abs(py - y) for px, py in points)
        return max(0, FAR_AWAY - nearest) * HUNT_PROGRESS

    def room_progress(self, plan: FloorPlan, here: RoomPlan) -> int:
        if here.boss:
            warden = [(signed(self.boss_x) // SUBPIXELS, signed(self.boss_y) // SUBPIXELS)]
            return (BOSS_MAX_HP - min(self.boss_hp, BOSS_MAX_HP)) * BOSS_PROGRESS + self.hunting(warden)
        if here.trap and not pair(self.cleared) >> self.room & 1:
            kills = max(0, len(here.foes) - self.alive()) * KILL_PROGRESS
            return kills + self.hunting(self.foe_points())
        return len(here.foes) * KILL_PROGRESS * here.trap + self.closeness(plan, here)

    def progress(self) -> int:
        plan, here = self.plan(), self.here()
        if plan is None or here is None:
            return 0
        distances = exit_distances(plan)
        if self.room not in distances:
            return 0
        route = (ROOM_SLOTS - distances[self.room]) * ROOM_PROGRESS
        return route + self.room_progress(plan, here) + self.teeth * TOOTH_PROGRESS

    def dynamics(self) -> tuple[int, ...]:
        return self.dash, int(self.bite_rest > 0), int(self.dash_rest > 0), int(self.knock > 0)

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode == SHATTER

    def finished(self) -> bool:
        return self.mode in WON


class Lockwarden(Stage[KeytoothRam]):
    goal = "Defeat the Lockwarden"
    number = 5
    following = None


class HingeVault(Stage[KeytoothRam]):
    goal = "Clear the Vault of Hinges"
    number = 4
    following = Lockwarden


class BellfoundryFloor(Stage[KeytoothRam]):
    goal = "Clear the Bellfoundry"
    number = 3
    following = HingeVault


class WaxworksFloor(Stage[KeytoothRam]):
    goal = "Clear the Waxworks"
    number = 2
    following = BellfoundryFloor


class RustHalls(Stage[KeytoothRam]):
    goal = "Clear the Rust Halls"
    number = 1
    following = WaxworksFloor


class GatehouseCellar(Stage[KeytoothRam]):
    goal = "Clear the Gatehouse Cellar"
    number = 0
    following = RustHalls


class KeytoothMenu(Menu[KeytoothRam]):
    first_stage = GatehouseCellar


STAGE_CLASSES = (GatehouseCellar, RustHalls, WaxworksFloor, BellfoundryFloor, HingeVault, Lockwarden)
LEVEL_NAMES = ("Gatehouse Cellar", "Rust Halls", "Waxworks", "Bellfoundry", "Vault of Hinges", "Warden's Crown")


class Wrapper(StateMachineGymWrapper[KeytoothRam]):
    start_state_cls = KeytoothMenu
    state_classes = (KeytoothMenu, *STAGE_CLASSES)
    ram_info_cls = KeytoothRam
    action_table = ACTION_TABLE
    levels = tuple((name, (stage,)) for name, stage in zip(LEVEL_NAMES, STAGE_CLASSES, strict=True))
