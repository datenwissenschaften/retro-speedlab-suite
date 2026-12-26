from dataclasses import dataclass, field

from retrospeedlab.games.goose_joust import cartridge
from retrospeedlab.games.goose_joust.bell import bell_center
from retrospeedlab.games.goose_joust.body import spot, velocity, wrapped
from retrospeedlab.games.goose_joust.codes import BELL, CHIMNEY, DAZED, PLAY, STORY, TITLE
from retrospeedlab.games.goose_joust.eggs import FRESH_FRAMES, laid
from retrospeedlab.games.goose_joust.forge import ember_spot, live_embers
from retrospeedlab.games.goose_joust.layout import BOSS_FLASH, EGG_LIFE, HERO, MODE, RIVAL_STATE
from retrospeedlab.games.goose_joust.pieces import clock, water_line
from retrospeedlab.games.goose_joust.queen import queen_alive, queen_spot
from retrospeedlab.games.goose_joust.riders import riding
from retrospeedlab.games.goose_joust.stage import current_arena
from retrospeedlab.games.goose_joust.tuning import HATCH_FRAMES
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import Memory, word

ABOVE = 16
QUEEN_ABOVE = 26
DROP_NEAR = 9
DANGER_X, DANGER_Y = 40, 36
LEVEL = 4
WATER_MARGIN = 30
BELL_MARGIN = 36
EMBER_MARGIN = 28
DEADZONE = 3
FLAP_GAP = 5
RISE_LIMIT = -8
CLEARANCE = 50
HOVER = (128, 100)
Point = tuple[int, int]


def distance(a: Point, b: Point) -> int:
    return abs(wrapped(a[0] - b[0])) + abs(a[1] - b[1])


def ripe_eggs(ram: Memory) -> list[Point]:
    return [spot(ram, base) for base in laid(ram) if word(ram, base + EGG_LIFE) <= HATCH_FRAMES - FRESH_FRAMES]


def threats(ram: Memory) -> list[Point]:
    return [spot(ram, base) for base in riding(ram) if ram[base + RIVAL_STATE] != DAZED]


def toward(dx: int) -> int:
    return 1 if dx > DEADZONE else -1 if dx < -DEADZONE else 0


def away(dx: int) -> int:
    return -1 if dx >= 0 else 1


def prey(ram: Memory, hero: Point) -> tuple[Point, int] | None:
    targets = [spot(ram, base) for base in riding(ram)]
    if targets:
        return max(targets, key=lambda point: point[1] - hero[1] - abs(wrapped(point[0] - hero[0])) // 2), ABOVE
    if queen_alive(ram) and not ram[BOSS_FLASH]:
        return queen_spot(ram), QUEEN_ABOVE
    return None


def hunt(hero: Point, target: Point, above: int) -> tuple[int, bool]:
    dx = wrapped(target[0] - hero[0])
    if hero[1] < target[1] - LEVEL - 2:
        return toward(dx), abs(dx) >= DROP_NEAR and hero[1] > target[1] - above
    return (away(dx) if abs(dx) < CLEARANCE else 0), True


def danger(ram: Memory, hero: Point) -> tuple[int, bool] | None:
    for x, y in threats(ram):
        dx = wrapped(x - hero[0])
        if abs(dx) < DANGER_X and -DANGER_Y < y - hero[1] <= LEVEL:
            return away(dx), y - hero[1] > -LEVEL
    return None


def hazard(ram: Memory, hero: Point) -> tuple[int, bool] | None:
    arena = current_arena(ram)
    water = water_line(arena, clock(ram))
    if water is not None and hero[1] > water - WATER_MARGIN:
        return 0, True
    if arena.piece == BELL:
        bx, by = bell_center(clock(ram))
        if distance((bx, by + 8), hero) < BELL_MARGIN:
            return away(wrapped(bx - hero[0])), hero[1] < by
    if arena.piece == CHIMNEY:
        for base in live_embers(ram):
            ex, ey = ember_spot(ram, base)
            if distance((ex, ey), hero) < EMBER_MARGIN:
                return away(wrapped(ex - hero[0])), ey > hero[1]
    return None


def plan(ram: Memory, hero: Point) -> tuple[int, bool]:
    for urgent in (hazard(ram, hero), danger(ram, hero)):
        if urgent is not None:
            return urgent
    eggs = ripe_eggs(ram)
    if eggs:
        x, y = min(eggs, key=lambda egg: distance(egg, hero))
        return toward(wrapped(x - hero[0])), hero[1] > y + 2
    found = prey(ram, hero)
    if found is not None:
        return hunt(hero, *found)
    return toward(wrapped(HOVER[0] - hero[0])), hero[1] > HOVER[1]


@dataclass
class Pilot:
    previous: str = ""
    since_flap: int = 0
    presses: list[str] = field(default_factory=lambda: list[str]())

    def fly(self, ram: bytearray) -> str:
        names = self.decide(ram)
        if "A" in names.split("+") and "A" in self.previous.split("+"):
            names = "+".join(part for part in names.split("+") if part != "A")
        self.since_flap = 0 if "A" in names.split("+") else self.since_flap + 1
        cartridge.step(ram, buttons_of(names))
        self.previous = names
        self.presses.append(names)
        return names

    def decide(self, ram: bytearray) -> str:
        if ram[MODE] in (TITLE, STORY):
            return "" if self.previous == "START" else "START"
        if ram[MODE] != PLAY:
            return ""
        push, climb = plan(ram, spot(ram, HERO))
        flap = climb and self.since_flap >= FLAP_GAP and velocity(ram, HERO)[1] > RISE_LIMIT
        steer = "RIGHT" if push > 0 else "LEFT" if push < 0 else ""
        return "+".join(part for part in (steer, "A" if flap else "") if part)
