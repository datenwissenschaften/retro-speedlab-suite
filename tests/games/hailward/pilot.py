import math
from collections.abc import Callable
from dataclasses import dataclass

from retrospeedlab.games.hailward import cartridge
from retrospeedlab.games.hailward.beam import aim, charged
from retrospeedlab.games.hailward.boats import HALF_WIDTHS, HEIGHTS, SPEEDS, afloat, boat_x
from retrospeedlab.games.hailward.codes import KNOT, PLAY, SHARD
from retrospeedlab.games.hailward.crown import exposed, heart_spot, icicle_spot, icicles_left
from retrospeedlab.games.hailward.floes import active_floes, floe_spot
from retrospeedlab.games.hailward.hail import active_hail, hail_spot
from retrospeedlab.games.hailward.layout import (
    BOAT_LANE,
    BOAT_LIT,
    BOAT_X,
    FOCUS,
    HAIL_HP,
    HAIL_KIND,
    HAIL_VX,
    HAIL_VY,
    MODE,
    PREVIOUS_BUTTONS,
    SWING,
    WIND,
)
from retrospeedlab.games.hailward.stage import current_wave
from retrospeedlab.games.hailward.trig import UNIT
from retrospeedlab.games.hailward.tuning import (
    AIM_MAX,
    AIM_MIN,
    COAST_EDGE,
    DRIFT_SPEED,
    FLASH_SPREAD,
    FLOE_HALF,
    HARBOR_X,
    HEATS,
    KNOT_BURST_Y,
    LANES,
    LANTERN_X,
    LANTERN_Y,
    MAST_HEIGHT,
    SPREADS,
    SUBPIXELS,
    SWING_BRAKE,
    SWING_MAX,
    TURN,
    VILLAGE_TOP,
)
from retrospeedlab.games.shared.pad import B, buttons_of
from retrospeedlab.games.shared.ram import Memory, signed_byte, word

Done = Callable[[bytearray], bool]
HORIZON_FRAMES = 150
LEAD_FRAMES = 6
REACH_STEP = 4
TOLERANCE = 6
FLARE_CROWD = 3
BLOCK_RANGE = 40
SAFETY = 1.5
SLACK = 45
BUTTONS = {names: buttons_of(names) for names in ("", "UP", "DOWN", "A", "UP+A", "DOWN+A", "B", "START")}


@dataclass(slots=True, frozen=True)
class Target:
    x: float
    y: float
    burn: bool
    urgency: float


def angle_to(x: float, y: float) -> int:
    angle = round(math.atan2(y - LANTERN_Y, x - LANTERN_X) * TURN / (2 * math.pi))
    if angle <= AIM_MAX or angle - AIM_MAX < AIM_MIN + TURN - angle:
        return angle
    return angle - TURN


def motion(ram: Memory, base: int) -> tuple[float, float]:
    heavy = ram[base + HAIL_KIND] in (SHARD, KNOT)
    drift = signed_byte(ram, WIND) // (2 if heavy else 1)
    return (signed_byte(ram, base + HAIL_VX) + drift) / SUBPIXELS, ram[base + HAIL_VY] / SUBPIXELS


def boat_speed(ram: Memory, base: int) -> float:
    return SPEEDS[ram[base]] / SUBPIXELS if ram[base + BOAT_LIT] else DRIFT_SPEED / SUBPIXELS


def boat_threat(ram: Memory, base: int, spot: tuple[float, float], fall: tuple[float, float]) -> float:
    for boat in afloat(ram):
        deck = LANES[ram[boat + BOAT_LANE]] - HEIGHTS[ram[boat]]
        frames = (deck - spot[1]) / fall[1]
        if frames < 0:
            continue
        x = spot[0] + fall[0] * frames
        where = boat_x(ram, boat) - boat_speed(ram, boat) * frames
        if abs(x - where) <= HALF_WIDTHS[ram[boat]] + 4:
            return frames
    return math.inf


def reachable_for(spot: tuple[float, float], fall: tuple[float, float], frames: float) -> float:
    for ahead in range(0, int(min(frames, HORIZON_FRAMES)) + 1, REACH_STEP):
        if not AIM_MIN <= angle_to(spot[0] + fall[0] * ahead, spot[1] + fall[1] * ahead) <= AIM_MAX:
            return ahead
    return frames


def impact_time(ram: Memory, base: int, spot: tuple[float, float], fall: tuple[float, float]) -> float:
    if ram[base + HAIL_KIND] == KNOT:
        return max(0.0, (KNOT_BURST_Y - spot[1]) / fall[1])
    frames = (VILLAGE_TOP - spot[1]) / fall[1]
    if spot[0] + fall[0] * frames < COAST_EDGE + 2:
        return frames
    return boat_threat(ram, base, spot, fall)


def threat_time(ram: Memory, base: int) -> float:
    spot, fall = hail_spot(ram, base), motion(ram, base)
    frames = impact_time(ram, base, spot, fall)
    return frames if math.isinf(frames) else reachable_for(spot, fall, frames)


def hail_targets(ram: Memory) -> list[Target]:
    found: list[Target] = []
    for base in active_hail(ram):
        frames = threat_time(ram, base)
        if not 0 < frames <= HORIZON_FRAMES:
            continue
        (x, y), (vx, vy) = hail_spot(ram, base), motion(ram, base)
        melt = ram[base + HAIL_HP] / HEATS[-1] * SAFETY
        swing = abs(angle_to(x, y) - aim(ram)) / SWING_MAX
        found.append(Target(x + vx * LEAD_FRAMES, y + vy * LEAD_FRAMES, True, frames - melt - swing))
    return found


def harbor_target(ram: Memory) -> Target | None:
    for floe in active_floes(ram):
        x, y = floe_spot(ram, floe)
        if any(0 <= boat_x(ram, boat) - x <= BLOCK_RANGE + FLOE_HALF for boat in afloat(ram)):
            return Target(x, y, True, math.inf)
    boats = sorted((word(ram, boat + BOAT_X), boat) for boat in afloat(ram))
    for _, boat in boats:
        x = boat_x(ram, boat)
        if x >= HARBOR_X - 4:
            return Target(x - 2, LANES[ram[boat + BOAT_LANE]] - MAST_HEIGHT, False, math.inf)
    return None


def crown_target(ram: Memory) -> Target:
    if exposed(ram):
        x, y = heart_spot(ram)
        return Target(x, y, True, math.inf)
    here = aim(ram)
    spots = [icicle_spot(ram, index) for index in icicles_left(ram)]
    x, y = min(spots, key=lambda spot: abs(angle_to(*spot) - here))
    return Target(x, y, True, math.inf)


def calm_target(ram: Memory) -> Target | None:
    if current_wave(ram).piece.crown:
        return crown_target(ram)
    return harbor_target(ram)


def choose(ram: Memory) -> Target | None:
    threats = sorted(hail_targets(ram), key=lambda target: target.urgency)
    if threats and threats[0].urgency < SLACK:
        return threats[0]
    calm = calm_target(ram)
    if calm is not None:
        return calm
    return threats[0] if threats else None


def crowded(ram: Memory) -> bool:
    if not charged(ram):
        return False
    threats = hail_targets(ram)
    flare = math.atan(FLASH_SPREAD / UNIT) * TURN / (2 * math.pi)
    near = [target for target in threats if abs(angle_to(target.x, target.y) - aim(ram)) < flare]
    knots = any(ram[base + HAIL_KIND] == KNOT for base in active_hail(ram))
    return len(near) >= FLARE_CROWD or knots and len(near) >= 1


def steer(ram: Memory, goal: int) -> str:
    swing = signed_byte(ram, SWING)
    stopping = swing * abs(swing) / (2 * SWING_BRAKE)
    error = goal - aim(ram) - stopping
    if error > TOLERANCE:
        return "DOWN"
    if error < -TOLERANCE:
        return "UP"
    return ""


def focus_ok(ram: Memory, target: Target, goal: int) -> bool:
    width = math.atan(SPREADS[ram[FOCUS]] / UNIT) * TURN / (2 * math.pi)
    return target.burn and abs(goal - aim(ram)) < width + 2 * TOLERANCE


def next_press(ram: bytearray) -> str:
    if ram[MODE] != PLAY:
        return ""
    if crowded(ram) and not ram[PREVIOUS_BUTTONS] & B:
        return "B"
    target = choose(ram)
    if target is None:
        return ""
    goal = angle_to(target.x, target.y)
    turn = steer(ram, goal)
    focus = "A" if focus_ok(ram, target, goal) else ""
    return "+".join(part for part in (turn, focus) if part)


def fly(ram: bytearray, done: Done, limit: int) -> list[str]:
    presses: list[str] = []
    while len(presses) < limit and not done(ram):
        names = next_press(ram)
        cartridge.step(ram, BUTTONS[names])
        presses.append(names)
    return presses
