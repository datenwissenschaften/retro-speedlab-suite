from dataclasses import dataclass

from retrospeedlab.engine.route import Route
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import triple, word
from retrospeedlab.games.speedrun.routes import compressed
from retrospeedlab.games.zenith_rush import cartridge
from retrospeedlab.games.zenith_rush import layout as at
from retrospeedlab.games.zenith_rush.boss import boss_of
from retrospeedlab.games.zenith_rush.codes import CLEAR, DEFEATED, DYING, FIGHTING, GAME_OVER, PLAY, WIN

DECISION = 6
HORIZON = 42
DIRECTIONS = ("", "UP", "DOWN", "LEFT", "RIGHT", "UP+LEFT", "UP+RIGHT", "DOWN+LEFT", "DOWN+RIGHT")
DEATH = -1_000_000_000
SCROLL_WEIGHT = 6
BOSS_WEIGHT = 40
SCORE_DIVISOR = 40
CHAIN_WEIGHT = 30
COMFORT_Y = 168
BOSS_COMFORT_Y = 150
INTRO_WAIT = 30
PARRY_DELAYS = (4, 12)
PARRY_WEIGHT = 60


@dataclass(slots=True)
class Pilot:
    ram: bytearray
    presses: list[str]

    def press(self, names: str, frames: int) -> None:
        buttons = buttons_of(names)
        for _ in range(frames):
            cartridge.step(self.ram, buttons)
            self.presses.append(names)


def boss_damage(ram: bytes | bytearray) -> int:
    if ram[at.BOSS_STATE] != FIGHTING:
        return 0
    return boss_of(ram).hp - word(ram, at.BOSS_HP)


def worth(ram: bytes | bytearray, level: int) -> int:
    if ram[at.MODE] in (DYING, GAME_OVER):
        return DEATH
    if ram[at.LEVEL] > level or ram[at.MODE] in (CLEAR, DEFEATED, WIN):
        return -DEATH
    comfort = BOSS_COMFORT_Y if ram[at.BOSS_STATE] == FIGHTING else COMFORT_Y
    return (
        word(ram, at.SCROLL) * SCROLL_WEIGHT
        + boss_damage(ram) * BOSS_WEIGHT
        + triple(ram, at.SCORE) // SCORE_DIVISOR
        + ram[at.CHAIN] * CHAIN_WEIGHT
        + word(ram, at.PARRIES) * PARRY_WEIGHT
        - abs(ram[at.SHIP_Y] - comfort)
    )


def rollout(ram: bytearray, plan: tuple[str, ...], level: int) -> int:
    trial = bytearray(ram)
    for names in plan:
        cartridge.step(trial, buttons_of(names))
        if trial[at.MODE] != PLAY:
            break
    return worth(trial, level)


def plans(choice: str) -> tuple[tuple[str, ...], ...]:
    steady = choice.replace("A+", "")
    opening = (choice,) * DECISION
    rest = HORIZON - DECISION
    late = tuple(("B",) * delay + ("A+B",) + ("B",) * (rest - delay - 1) for delay in PARRY_DELAYS)
    return opening + (steady,) * rest, opening + ("B",) * rest, *(opening + parry for parry in late)


def choices() -> list[str]:
    return [f"B+{move}" if move else "B" for move in DIRECTIONS] + [
        f"A+B+{move}" if move else "A+B" for move in DIRECTIONS
    ]


def best_choice(ram: bytearray, level: int) -> str:
    def value(choice: str) -> int:
        return max(rollout(ram, plan, level) for plan in plans(choice))

    return max(choices(), key=value)


def fly_stage(pilot: Pilot, frame_limit: int) -> bool:
    level = pilot.ram[at.LEVEL]
    while len(pilot.presses) < frame_limit:
        mode = pilot.ram[at.MODE]
        if pilot.ram[at.LEVEL] > level or mode in (DEFEATED, WIN):
            return True
        if mode in (CLEAR, DYING) or mode != PLAY:
            pilot.press("", 1)
            continue
        pilot.press(best_choice(pilot.ram, level), DECISION)
    return False


def start_pilot() -> Pilot:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    pilot = Pilot(ram, [])
    pilot.press("", INTRO_WAIT)
    pilot.press("START", 1)
    pilot.press("", 1)
    pilot.press("A", 1)
    return pilot


def stage_route(stages: int, frame_limit: int) -> Route:
    pilot = start_pilot()
    for _ in range(stages):
        if not fly_stage(pilot, frame_limit):
            raise RuntimeError(f"The pilot could not clear stage {pilot.ram[at.LEVEL] + 1} in {frame_limit} frames")
    return compressed(pilot.presses)
