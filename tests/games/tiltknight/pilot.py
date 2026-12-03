from collections.abc import Callable
from dataclasses import dataclass

from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.tiltknight import cartridge
from retrospeedlab.games.tiltknight.ball import read_ball
from retrospeedlab.games.tiltknight.codes import DROP, FINALE, LIFT, OVER, PLAY, PLUNGE
from retrospeedlab.games.tiltknight.flippers import TOP_ANGLE
from retrospeedlab.games.tiltknight.layout import (
    BELL_HP,
    CLEARED,
    FLOOR,
    LEFT_ANGLE,
    LIFT_CALLED,
    LIT,
    MODE,
    NUDGE_WAIT,
    RIGHT_ANGLE,
    TILT,
)
from retrospeedlab.games.tiltknight.tuning import FIELD_MIDDLE, LEFT_PIVOT, RIGHT_PIVOT, SUB

Done = Callable[[bytearray], bool]
BUTTONS = {names: buttons_of(names) for names in ("", "LEFT", "A", "B", "DOWN", "START")}
CATCH_Y = 150 * SUB
LOW_Y = 185 * SUB
SAVE_Y = 212 * SUB
GAP = (108 * SUB, 136 * SUB)
CALM_TILT = 50
CRADLE_SPEED = 12
CRADLE_REACH = 10 * SUB
CRADLE_Y = 196 * SUB
WAITS = range(0, 32)
FLIP_FRAMES = 10
SHOT_LIMIT = 700
SETTLE_FRAMES = 24
CHARGES = range(24, 49, 2)
PROGRESS = 1 << 20
LIFT_SCORE = 1 << 30
LOOKAHEAD = 4
BELL_WEIGHT = 8
FAILED = (DROP, OVER)
HELD = {"LEFT": LEFT_ANGLE, "A": RIGHT_ANGLE}
DELAYS = range(0, 160, 4)
EXTRAS: tuple[tuple[str, ...], ...] = ((), ("LEFT",) * FLIP_FRAMES, ("A",) * FLIP_FRAMES, ("B",))


@dataclass(slots=True, frozen=True)
class Outcome:
    presses: list[str]
    after: bytearray
    gained: int


def catch(ram: bytearray) -> str:
    ball = read_ball(ram)
    if ball.y > SAVE_Y and GAP[0] < ball.x < GAP[1] and ball.vy > 0 and not ram[NUDGE_WAIT] and ram[TILT] < CALM_TILT:
        return "B"
    if ball.y > LOW_Y or ball.y > CATCH_Y and ball.vy >= 0:
        return "LEFT" if ball.x < FIELD_MIDDLE * SUB else "A"
    return ""


def cradle_side(ram: bytearray) -> str | None:
    if ram[MODE] != PLAY:
        return None
    ball = read_ball(ram)
    if ball.speed() > CRADLE_SPEED or ball.y < CRADLE_Y:
        return None
    for side, pivot in (("LEFT", LEFT_PIVOT), ("A", RIGHT_PIVOT)):
        if ram[HELD[side]] == TOP_ANGLE and abs(ball.x - pivot * SUB) < CRADLE_REACH:
            return side
    return None


def progress(ram: bytearray) -> int:
    lifts = word(ram, CLEARED) + ram[FLOOR]
    shots = bin(ram[LIT]).count("1") + min(1, ram[LIFT_CALLED]) - ram[BELL_HP] * BELL_WEIGHT
    return lifts * LIFT_SCORE + shots * PROGRESS


def follow(ram: bytearray, presses: list[str], limit: int) -> Outcome | None:
    sim, plan = bytearray(ram), list(presses)
    start = progress(ram)
    for names in presses:
        cartridge.step(sim, BUTTONS[names])
    for _ in range(limit):
        if sim[MODE] in FAILED:
            return None
        if sim[MODE] in (LIFT, FINALE):
            return Outcome(plan, sim, progress(sim) - start + LIFT_SCORE)
        if len(plan) > SETTLE_FRAMES and cradle_side(sim) is not None:
            return Outcome(plan, sim, progress(sim) - start)
        names = catch(sim)
        cartridge.step(sim, BUTTONS[names])
        plan.append(names)
    return None


def shots(ram: bytearray, side: str) -> list[Outcome]:
    found = (follow(ram, [""] * wait + [side] * FLIP_FRAMES, SHOT_LIMIT) for wait in WAITS)
    return [outcome for outcome in found if outcome is not None]


def cost(outcome: Outcome) -> int:
    return outcome.gained - len(outcome.presses)


def gaining(options: list[Outcome]) -> Outcome | None:
    best = max(options, key=cost, default=None)
    return best if best is not None and best.gained > 0 else None


def passes(options: list[Outcome], side: str) -> list[Outcome]:
    turned = [outcome for outcome in options if cradle_side(outcome.after) not in (side, None)]
    return sorted(turned, key=lambda outcome: len(outcome.presses))[:LOOKAHEAD]


def setup(options: list[Outcome], side: str) -> list[str] | None:
    ranked: list[tuple[int, list[str]]] = []
    for first in passes(options, side):
        landing = cradle_side(first.after)
        follow_up = None if landing is None else gaining(shots(first.after, landing))
        if follow_up is not None:
            ranked.append((cost(follow_up) - len(first.presses), first.presses))
    return max(ranked)[1] if ranked else None


def best_shot(ram: bytearray, side: str) -> list[str]:
    options = shots(ram, side)
    if not options:
        return [side]
    best = gaining(options)
    if best is not None:
        return best.presses
    planned = setup(options, side)
    if planned is not None:
        return planned
    return max(options, key=lambda outcome: len(outcome.presses)).presses


def plunge(ram: bytearray) -> list[str]:
    candidates = (follow(ram, ["DOWN"] * charge + [""], SHOT_LIMIT) for charge in CHARGES)
    found = [outcome for outcome in candidates if outcome is not None]
    if not found:
        return ["DOWN"] * CHARGES[-1] + [""]
    return max(found, key=lambda outcome: outcome.gained - len(outcome.presses)).presses


def caught_for(ram: bytearray, frames: int) -> tuple[bytearray, list[str]] | None:
    sim, presses = bytearray(ram), list[str]()
    for _ in range(frames):
        names = catch(sim)
        cartridge.step(sim, BUTTONS[names])
        presses.append(names)
        if sim[MODE] != PLAY:
            return None
    return sim, presses


def rescues(ram: bytearray) -> list[Outcome]:
    found: list[Outcome] = []
    for delay in DELAYS:
        start = caught_for(ram, delay)
        if start is None:
            break
        for extra in EXTRAS:
            outcome = follow(start[0], list(extra), SHOT_LIMIT)
            if outcome is not None:
                found.append(Outcome([*start[1], *outcome.presses], outcome.after, outcome.gained))
    return found


def rescue(ram: bytearray) -> list[str]:
    options = rescues(ram)
    if not options:
        return [catch(ram)]
    return max(options, key=lambda outcome: outcome.gained - len(outcome.presses)).presses


def next_presses(ram: bytearray) -> list[str]:
    if ram[MODE] == PLUNGE:
        return plunge(ram)
    if ram[MODE] != PLAY:
        return [""]
    side = cradle_side(ram)
    if side is None:
        return rescue(ram)
    return best_shot(ram, side)


def fly(ram: bytearray, done: Done, limit: int) -> list[str]:
    presses: list[str] = []
    while len(presses) < limit and not done(ram):
        for names in next_presses(ram):
            cartridge.step(ram, BUTTONS[names])
            presses.append(names)
            if done(ram):
                break
    return presses
