from dataclasses import dataclass
from string import capwords
from typing import ClassVar

from retrospeedlab.games.caromfist.codes import (
    BOSS_CHARGE,
    BOSS_WINDUP,
    CLEAR,
    DOWN,
    INTRO,
    NONE,
    PLAY,
    STORY,
    TITLE,
    WINDUP,
    WON,
    WRECKED,
)
from retrospeedlab.games.caromfist.crews import CREWS
from retrospeedlab.games.caromfist.districts import (
    BOSS_LOCK,
    DISTRICT_NAMES,
    DISTRICTS,
    LAST_DISTRICT,
    LOCKS_PER_DISTRICT,
)
from retrospeedlab.games.caromfist.layout import (
    BEST_CAROM,
    BOSS_HP,
    BOSS_STATE,
    BOSS_X,
    BOSS_Y,
    CAMERA,
    COMBO,
    DEFEATED,
    DISTRICT,
    ENDLESS,
    ENGAGED,
    FOE_HP,
    FOE_KIND,
    FOE_SIZE,
    FOE_SLOTS,
    FOE_STATE,
    FOE_X,
    FOE_Y,
    FOES,
    HEALTH,
    HERO_STATE,
    HERO_X,
    HERO_Y,
    HERO_Z,
    LIVES,
    LOCK,
    MODE,
    QUEUE_NEXT,
)
from retrospeedlab.games.caromfist.tuning import FOLLOW, FULL_HEALTH, LOCK_SPACING
from retrospeedlab.games.speedrun.common import CartridgeRam, Menu, Press, Stage, action_table, held, tapped
from retrospeedlab.search.environment.wrapper import StateMachineGymWrapper
from retrospeedlab.search.ram import Shown, ram, ram_array
from retrospeedlab.search.route.position import Position

FRAMES_PER_DECISION = 4
LOCK_PROGRESS = 8192
ENGAGE_PROGRESS = 1024
WALK_PROGRESS = 2
KO_PROGRESS = 256
DAMAGE_PROGRESS = 16
HEALTH_PROGRESS = 64
SAFE_PROGRESS = 96
CHARGE_LANE = 9
STRIKE_LANE = 7
STRIKE_REACH = 34
JUMP_CLEAR = 12
BOSS_DAMAGE_SPAN = 5120
FAR_AWAY = 64
FOE_SPACING = 16
BOSS_SPACING = 26
STREET_END = LOCK_SPACING + FOLLOW
PLAY_MODES = frozenset({INTRO, PLAY})
DIRECTIONS = ("UP", "DOWN", "LEFT", "RIGHT", "UP+LEFT", "UP+RIGHT", "DOWN+LEFT", "DOWN+RIGHT")
PUNCH_HOLDS = ("", "LEFT", "RIGHT", "UP", "DOWN")
LEAPS = ("", "LEFT", "RIGHT")

ACTIONS: dict[str, Press] = {
    **{f"walk {direction.lower()}": held(direction, FRAMES_PER_DECISION) for direction in DIRECTIONS},
    "wait": held("", FRAMES_PER_DECISION),
    **{f"punch {hold.lower()}".strip(): tapped("A", hold, FRAMES_PER_DECISION) for hold in PUNCH_HOLDS},
    **{f"jump {hold.lower()}".strip(): tapped("B", hold, FRAMES_PER_DECISION) for hold in LEAPS},
    **{f"kick {hold.lower()}": tapped("B+A", hold, FRAMES_PER_DECISION) for hold in LEAPS if hold},
    "start": tapped("START", "", FRAMES_PER_DECISION),
}
ACTION_TABLE = action_table(ACTIONS)


def pair(values: list[int]) -> int:
    return values[0] | values[1] << 8


def crew_health(kind: int) -> int:
    return CREWS[kind].health if kind in CREWS else 0


@dataclass(frozen=True)
class CaromfistRam(CartridgeRam):
    shown: ClassVar[dict[str, Shown]] = {
        "district": Shown("District", True),
        "lock": Shown("Arena lock", True),
        "lives": Shown("Lives", False),
        "health": Shown("Health", False),
        "foes": Shown("Foes left", False),
        "carom": Shown("Best carom", False),
        "boss": Shown("Boss", False),
    }
    mode: int = ram(MODE)
    district: int = ram(DISTRICT)
    lock: int = ram(LOCK)
    endless: int = ram(ENDLESS)
    lives: int = ram(LIVES)
    health: int = ram(HEALTH)
    engaged: int = ram(ENGAGED)
    queue_next: int = ram(QUEUE_NEXT)
    defeated: int = ram(DEFEATED)
    best_carom: int = ram(BEST_CAROM)
    boss_hp: int = ram(BOSS_HP)
    boss_y: int = ram(BOSS_Y)
    boss_state: int = ram(BOSS_STATE)
    boss_x: list[int] = ram_array(BOSS_X, 2)
    hero_state: int = ram(HERO_STATE)
    combo: int = ram(COMBO)
    hero_y: int = ram(HERO_Y)
    hero_z: int = ram(HERO_Z)
    hero_x: list[int] = ram_array(HERO_X, 2)
    camera: list[int] = ram_array(CAMERA, 2)
    foe_bytes: list[int] = ram_array(FOES, FOE_SLOTS * FOE_SIZE)

    def campaign(self) -> bool:
        return not self.endless and self.district <= LAST_DISTRICT

    def lock_index(self) -> int:
        return min(self.lock, BOSS_LOCK)

    def crew(self) -> str:
        return DISTRICTS[min(self.district, LAST_DISTRICT)].locks[self.lock_index()].crew

    def boss_health(self) -> int:
        return DISTRICTS[min(self.district, LAST_DISTRICT)].boss.health

    def foes(self) -> list[tuple[int, int, int, int]]:
        found: list[tuple[int, int, int, int]] = []
        for slot in range(FOE_SLOTS):
            base = slot * FOE_SIZE
            kind = self.foe_bytes[base + FOE_KIND]
            if kind != NONE:
                x = pair(self.foe_bytes[base + FOE_X : base + FOE_X + 2])
                found.append((kind, x, self.foe_bytes[base + FOE_Y], self.foe_bytes[base + FOE_HP]))
        return found

    def foes_left(self) -> int:
        if not self.campaign() or not self.engaged:
            return 0
        return max(0, len(self.crew()) - self.queue_next) + len(self.foes())

    def boss_left(self) -> int:
        return min(self.boss_hp, self.boss_health()) if self.campaign() and self.lock >= BOSS_LOCK else 0

    def describe(self) -> dict[str, int]:
        return {
            "district": self.district,
            "lock": self.lock_index(),
            "lives": self.lives,
            "health": self.health,
            "foes": self.foes_left(),
            "carom": self.best_carom,
            "boss": self.boss_left(),
        }

    def hero(self) -> tuple[int, int]:
        return pair(self.hero_x), self.hero_y

    def hunt(self, targets: list[tuple[int, int]], spacing: int) -> int:
        if not targets:
            return 0
        x, y = self.hero()
        gaps = (abs(abs(tx - x) - spacing) + abs(ty - y) for tx, ty in targets)
        return max(0, FAR_AWAY - min(gaps))

    def fight(self) -> int:
        if self.lock >= BOSS_LOCK:
            boss_health = self.boss_health()
            dealt = max(0, boss_health - self.boss_hp) if self.boss_hp else 0
            return dealt * BOSS_DAMAGE_SPAN // boss_health + self.hunt([(pair(self.boss_x), self.boss_y)], BOSS_SPACING)
        foes = self.foes()
        damage = sum(max(0, crew_health(kind) - hp) for kind, _, _, hp in foes)
        knocked = min(self.defeated, len(self.crew()))
        return (
            knocked * KO_PROGRESS + damage * DAMAGE_PROGRESS + self.hunt([(x, y) for _, x, y, _ in foes], FOE_SPACING)
        )

    def threatened(self) -> bool:
        x, y = self.hero()
        charging = self.boss_hp and self.boss_state in (BOSS_WINDUP, BOSS_CHARGE)
        if self.lock >= BOSS_LOCK and charging and abs(self.boss_y - y) <= CHARGE_LANE:
            return True
        for slot in range(FOE_SLOTS):
            base = slot * FOE_SIZE
            if self.foe_bytes[base + FOE_KIND] == NONE or self.foe_bytes[base + FOE_STATE] != WINDUP:
                continue
            fx = pair(self.foe_bytes[base + FOE_X : base + FOE_X + 2])
            if abs(fx - x) <= STRIKE_REACH and abs(self.foe_bytes[base + FOE_Y] - y) <= STRIKE_LANE:
                return True
        return False

    def safety(self) -> int:
        return SAFE_PROGRESS if self.hero_z >= JUMP_CLEAR or not self.threatened() else 0

    def progress(self) -> int:
        if not self.campaign():
            return 0
        if self.mode == CLEAR:
            return LOCKS_PER_DISTRICT * LOCK_PROGRESS
        if self.mode not in PLAY_MODES:
            return 0
        done = self.lock_index() * LOCK_PROGRESS
        if not self.engaged:
            return done + min(STREET_END, self.hero()[0]) * WALK_PROGRESS
        health = min(self.health, FULL_HEALTH) * HEALTH_PROGRESS
        return done + ENGAGE_PROGRESS + self.fight() + health + self.safety()

    def position(self) -> Position | None:
        if not self.campaign() or self.mode not in PLAY_MODES:
            return None
        x, y = self.hero()
        area = self.district * LOCKS_PER_DISTRICT + self.lock_index()
        return Position(area, max(0, x - pair(self.camera)), y, self.defeated, self.hero_z > 0)

    def remaining_lives(self) -> int:
        return self.lives

    def level(self) -> int:
        return self.district

    def dynamics(self) -> tuple[int, ...]:
        return self.hero_state, self.combo, self.foes_left(), self.boss_left()

    def playing(self) -> bool:
        return self.mode not in (TITLE, STORY)

    def failed(self) -> bool:
        return self.mode in (DOWN, WRECKED)

    def finished(self) -> bool:
        return self.mode in WON


class Harbormaster(Stage[CaromfistRam]):
    goal = "Defeat the Harbormaster"
    number = 5
    following = None


class LampQuay(Stage[CaromfistRam]):
    goal = "Clear Lamp Quay"
    number = 4
    following = Harbormaster


class RivetDrydock(Stage[CaromfistRam]):
    goal = "Clear the Rivet Drydock"
    number = 3
    following = LampQuay


class BrineMarket(Stage[CaromfistRam]):
    goal = "Clear the Brine Market"
    number = 2
    following = RivetDrydock


class TheRopewalk(Stage[CaromfistRam]):
    goal = "Clear the Ropewalk"
    number = 1
    following = BrineMarket


class NetloftRow(Stage[CaromfistRam]):
    goal = "Clear Netloft Row"
    number = 0
    following = TheRopewalk


class CaromfistMenu(Menu[CaromfistRam]):
    first_stage = NetloftRow


STAGE_CLASSES = (NetloftRow, TheRopewalk, BrineMarket, RivetDrydock, LampQuay, Harbormaster)


class Wrapper(StateMachineGymWrapper[CaromfistRam]):
    start_state_cls = CaromfistMenu
    state_classes = (CaromfistMenu, *STAGE_CLASSES)
    ram_info_cls = CaromfistRam
    action_table = ACTION_TABLE
    levels = tuple((capwords(name), (stage,)) for name, stage in zip(DISTRICT_NAMES, STAGE_CLASSES, strict=True))
