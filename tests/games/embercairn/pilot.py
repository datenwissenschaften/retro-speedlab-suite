import math
from dataclasses import dataclass, field

from retrospeedlab.games.embercairn import cartridge
from retrospeedlab.games.embercairn.boss import boss_alive, boss_half, boss_point
from retrospeedlab.games.embercairn.codes import (
    BLAZE,
    BROTH,
    GUST,
    HEART,
    KINDLE,
    LURE,
    OAK,
    PICK,
    PLAY,
    POCKETS,
    STORY,
    STRIDE,
    TITLE,
    WIDEN,
)
from retrospeedlab.games.embercairn.embers import carry_cap
from retrospeedlab.games.embercairn.foes import foe_bases
from retrospeedlab.games.embercairn.harm import hero_point, shielded
from retrospeedlab.games.embercairn.layout import (
    BANKED,
    CARRIED,
    CURSOR,
    DASH_COOLDOWN,
    FOE_X,
    MAX_WARMTH,
    MODE,
    OPTION_COUNT,
    OPTIONS,
    WARMTH,
)
from retrospeedlab.games.embercairn.motion import point_at
from retrospeedlab.games.embercairn.ring import lit, ring_radius
from retrospeedlab.games.embercairn.stage import night_plan
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import word

PREFERENCE = (KINDLE, BLAZE, WIDEN, GUST, STRIDE, POCKETS, LURE, HEART, OAK, BROTH)
ORBIT_GAP = 12
LEAD = 0.45
DANGER = 13
DEADZONE = 2
NEAR_HEARTH = 4
RETURN_SHARE = 2


def toward(x: int, y: int, tx: int, ty: int) -> str:
    parts: list[str] = []
    if ty < y - DEADZONE:
        parts.append("UP")
    elif ty > y + DEADZONE:
        parts.append("DOWN")
    if tx < x - DEADZONE:
        parts.append("LEFT")
    elif tx > x + DEADZONE:
        parts.append("RIGHT")
    return "+".join(parts)


def threats(ram: bytearray) -> list[tuple[int, int, int]]:
    points = [(*point_at(ram, base + FOE_X), 0) for base in foe_bases() if ram[base]]
    boss = night_plan(ram).boss
    if boss is not None and boss_alive(ram):
        points.append((*boss_point(ram), boss_half(boss)))
    return points


def nearest(ram: bytearray, x: int, y: int) -> tuple[int, int, int] | None:
    points = threats(ram)
    if not points:
        return None
    gap, px, py = min((max(abs(px - x), abs(py - y)) - half, px, py) for px, py, half in points)
    return gap, px, py


def orbit(ram: bytearray, center: tuple[int, int], x: int, y: int) -> str:
    radius = ring_radius(ram) + ORBIT_GAP
    angle = math.atan2(y - center[1], x - center[0]) + LEAD
    tx, ty = center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle)
    return toward(x, y, round(tx), round(ty))


def wants_bank(ram: bytearray) -> bool:
    carried, plan = ram[CARRIED], night_plan(ram)
    if not carried:
        return False
    needed = max(1, plan.quota - word(ram, BANKED)) if plan.quota and not boss_alive(ram) else carry_cap(ram)
    return carried >= min(needed, carry_cap(ram)) or ram[WARMTH] * RETURN_SHARE <= ram[MAX_WARMTH]


def wants_cairn(ram: bytearray) -> bool:
    return not lit(ram)


@dataclass
class Pilot:
    previous: str = ""
    presses: list[str] = field(default_factory=lambda: [])

    def fly(self, ram: bytearray) -> str:
        names = self.decide(ram)
        held = set(self.previous.split("+"))
        names = "+".join(part for part in names.split("+") if part and not (part in "AB" and part in held))
        cartridge.step(ram, buttons_of(names))
        self.previous = names
        self.presses.append(names)
        return names

    def decide(self, ram: bytearray) -> str:
        mode = ram[MODE]
        if mode in (TITLE, STORY):
            return "" if self.previous == "START" else "START"
        if mode == PICK:
            return self.pick(ram)
        if mode == PLAY:
            return self.play(ram)
        return ""

    def pick(self, ram: bytearray) -> str:
        options = [ram[OPTIONS + index] for index in range(OPTION_COUNT)]
        target = options.index(min(options, key=PREFERENCE.index))
        if self.previous:
            return ""
        return "A" if ram[CURSOR] == target else "DOWN"

    def play(self, ram: bytearray) -> str:
        x, y = hero_point(ram)
        hearth = night_plan(ram).hearth
        at_hearth = max(abs(x - hearth[0]), abs(y - hearth[1])) <= NEAR_HEARTH
        if wants_cairn(ram) or wants_bank(ram):
            steer = toward(x, y, *hearth)
            if at_hearth and wants_cairn(ram):
                return "A"
            return self.dodge(ram, x, y, steer)
        return self.dodge(ram, x, y, orbit(ram, hearth, x, y))

    def dodge(self, ram: bytearray, x: int, y: int, steer: str) -> str:
        close = nearest(ram, x, y)
        if close is None or close[0] > DANGER or shielded(ram) or ram[DASH_COOLDOWN]:
            return steer
        away = toward(close[1], close[2], 2 * x - close[1], 2 * y - close[2]) or steer
        return f"{away}+B" if away else "B"
