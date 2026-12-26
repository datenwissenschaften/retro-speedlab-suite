from collections.abc import Callable
from dataclasses import dataclass

from retrospeedlab.engine.route import Route
from retrospeedlab.games.drumfort import cartridge
from retrospeedlab.games.drumfort import layout as at
from retrospeedlab.games.drumfort.assault import call_bonus, stage_of, waiting
from retrospeedlab.games.drumfort.cast import DEFENDERS, FOES
from retrospeedlab.games.drumfort.codes import BULWARK, CORKER, DEFEATED, FUSE, GAME_OVER, PLAY, SPARKER, WIN, WINDER
from retrospeedlab.games.drumfort.drum import lane_of_row, slot, turning
from retrospeedlab.games.drumfort.endless import cleared
from retrospeedlab.games.drumfort.grid import COLUMNS, LANES
from retrospeedlab.games.drumfort.roster import foe_hp, foe_x, live_foes
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import Memory, word
from retrospeedlab.games.speedrun.routes import compressed

KINDS = {"W": WINDER, "C": CORKER, "B": BULWARK, "S": SPARKER, "F": FUSE}
INTRO_WAIT = 30
TURN_GAP = 30
TURN_MARGIN = 5
URGENCY_EDGE = 300
URGENCY_STEP = 16
CALL_SAFE_X = 150
CALL_POWER = 5
READY_FACTOR = 7
ENDLESS_PLAN = 4
PLANS = (
    "W00 C01 C02 W10 W20 C11 C03 W30 C21 C12 W40 C31 C41 C22 C32 C42 C04 C13",
    "W00 C01 W10 C02 W20 C11 C12 B05 B15 B25 B35 B45 W30 C03 C21 W40 C22 C31 C41 C32 C42",
    "W00 C01 W10 S02 W20 C11 S12 B05 B15 B25 B35 B45 W30 C21 W40 S22 C31 C41 S32 C03 S42 C13",
    "W00 C01 W10 S02 W20 C11 S12 B05 B15 B25 B35 B45 W30 C21 W40 S22 C31 C41 S32 C03 S42 C13",
    "W00 C01 W10 S02 C11 W20 S12 C21 B05 B15 B25 B35 B45 W30 S22 W40 C31 C41 S32 C03 S42 C13 C23",
    "W00 C01 W10 S02 C11 W20 S12 C21 W30 S22 C03 W40 C31 S32 C41 S42 C13 C23 C33 C43 S04 S14",
)


@dataclass(slots=True, frozen=True)
class Build:
    kind: int
    row: int
    column: int


def plan(text: str) -> tuple[Build, ...]:
    return tuple(Build(KINDS[token[0]], int(token[1]), int(token[2])) for token in text.split())


@dataclass(slots=True)
class Pilot:
    ram: bytearray
    presses: list[str]
    last_turn: int

    def press(self, names: str, frames: int) -> None:
        buttons = buttons_of(names)
        for _ in range(frames):
            cartridge.step(self.ram, buttons)
            self.presses.append(names)

    def tap(self, names: str) -> None:
        self.press(names, 1)
        self.press("", 1)


def threat(ram: Memory, lane: int) -> int:
    foes = [base for base in live_foes(ram) if ram[base + at.FOE_LANE] == lane]
    return sum(foe_hp(ram, base) * max(1, (URGENCY_EDGE - foe_x(ram, base)) // URGENCY_STEP) for base in foes)


def row_power(ram: Memory, row: int) -> int:
    kinds = (ram[slot(row, column) + at.DEFENDER_KIND] for column in range(COLUMNS))
    return sum(DEFENDERS[kind].firepower for kind in kinds if kind)


def coverage(ram: Memory, turn: int) -> int:
    return sum(row_power(ram, (lane - turn) % LANES) * threat(ram, lane) for lane in range(LANES))


def wanted_turn(ram: Memory) -> int:
    current = ram[at.TURN]
    best = max(
        range(LANES), key=lambda turn: (coverage(ram, turn), -min((turn - current) % LANES, (current - turn) % LANES))
    )
    gain = coverage(ram, best) - coverage(ram, current)
    return best if gain * TURN_MARGIN > coverage(ram, current) and gain > 0 else current


def turn_press(ram: Memory, target: int) -> str:
    return "B+DOWN" if (target - ram[at.TURN]) % LANES <= LANES // 2 else "B+UP"


def next_build(ram: Memory, builds: tuple[Build, ...]) -> Build | None:
    for build in builds:
        if not ram[slot(build.row, build.column) + at.DEFENDER_KIND]:
            return build
    return None


def steer_press(ram: Memory, build: Build) -> str:
    lane = lane_of_row(ram, build.row)
    if lane != ram[at.CURSOR_LANE]:
        return "UP" if lane < ram[at.CURSOR_LANE] else "DOWN"
    if build.column != ram[at.CURSOR_COLUMN]:
        return "LEFT" if build.column < ram[at.CURSOR_COLUMN] else "RIGHT"
    cards = stage_of(ram).cards
    if cards[ram[at.CARD]] != build.kind:
        return "SELECT"
    return "A" if word(ram, at.COGS) >= DEFENDERS[build.kind].cost and not turning(ram) else ""


def total_power(ram: Memory) -> int:
    return sum(row_power(ram, row) for row in range(LANES))


def wave_weight(ram: Memory) -> int:
    spawns = stage_of(ram).waves[ram[at.WAVE]].spawns
    return sum(FOES[spawn.kind].hp + FOES[spawn.kind].shield for spawn in spawns)


def safe_to_call(ram: Memory) -> bool:
    if not waiting(ram):
        return False
    if total_power(ram) * READY_FACTOR < wave_weight(ram):
        return False
    foes = list(live_foes(ram))
    if any(foe_x(ram, base) < CALL_SAFE_X for base in foes):
        return False
    return sum(foe_hp(ram, base) for base in foes) <= total_power(ram) * CALL_POWER or call_bonus(ram) == 0


def decide(pilot: Pilot, builds: tuple[Build, ...]) -> str:
    ram = pilot.ram
    frames = len(pilot.presses)
    target = wanted_turn(ram)
    if target != ram[at.TURN] and not turning(ram) and frames - pilot.last_turn >= TURN_GAP:
        pilot.last_turn = frames
        return turn_press(ram, target)
    build = next_build(ram, builds)
    press = "" if build is None else steer_press(ram, build)
    if press:
        return press
    return "START" if safe_to_call(ram) else ""


def fight(pilot: Pilot, builds: tuple[Build, ...], done: Callable[[Memory], bool], frame_limit: int) -> bool:
    while len(pilot.presses) < frame_limit:
        mode = pilot.ram[at.MODE]
        if done(pilot.ram) or mode in (DEFEATED, WIN):
            return True
        if mode == GAME_OVER:
            return False
        if mode != PLAY:
            pilot.press("", 1)
            continue
        pilot.tap(decide(pilot, builds))
    return False


def fight_stage(pilot: Pilot, frame_limit: int) -> bool:
    level = pilot.ram[at.LEVEL]
    return fight(pilot, plan(PLANS[level]), lambda ram: ram[at.LEVEL] > level, frame_limit)


def fight_field(pilot: Pilot, frame_limit: int) -> bool:
    number = cleared(pilot.ram)
    return fight(pilot, plan(PLANS[ENDLESS_PLAN]), lambda ram: cleared(ram) > number, frame_limit)


def start_pilot() -> Pilot:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    pilot = Pilot(ram, [], 0)
    pilot.press("", INTRO_WAIT)
    pilot.press("START", 1)
    pilot.press("A", 1)
    return pilot


def stage_route(stages: int, frame_limit: int) -> Route:
    pilot = start_pilot()
    for _ in range(stages):
        if not fight_stage(pilot, frame_limit):
            raise RuntimeError(f"The pilot lost stage {pilot.ram[at.LEVEL] + 1} after {len(pilot.presses)} frames")
    return compressed(pilot.presses)
