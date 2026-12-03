from collections.abc import Iterator
from itertools import pairwise

from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_word, word
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames
from retrospeedlab.games.zenith_rush import cartridge
from retrospeedlab.games.zenith_rush import layout as at
from retrospeedlab.games.zenith_rush.boss import hurt_boss
from retrospeedlab.games.zenith_rush.codes import CLEAR, FENCE, FIGHTING, GAME_OVER, INTRO, NO_BOSS, PLAY, TITLE, WIN
from retrospeedlab.games.zenith_rush.course import current_stage
from retrospeedlab.games.zenith_rush.endless_stages import DIFFICULTY_CAP, ramp
from retrospeedlab.games.zenith_rush.endless_stages import endless_stage as generated
from retrospeedlab.games.zenith_rush.formations import LEFT_SIDE, RIGHT_SIDE, Spawn
from retrospeedlab.games.zenith_rush.stages import STAGES
from retrospeedlab.games.zenith_rush.tuning import (
    CLEAR_FRAMES,
    FENCE_HALF_GAP,
    GAME_OVER_FRAMES,
    SCROLL_BASE,
    SHIP_HIT,
    SHIP_SPEED,
    WIN_RETURN_FRAMES,
)

FULL_RUN = RUNS / "zenith_rush" / "full.route"
SEEDS = (0x0000, 0x2E17, 0x5A5A, 0x8001, 0xBEEF, 0xC0DE, 0xF00D, 0xFFFF)
LEVELS = range(DIFFICULTY_CAP + 30)
FLOWN = ((0x2E17, 0), (0xBEEF, 4), (0xC0DE, DIFFICULTY_CAP), (0xF00D, DIFFICULTY_CAP + 7))
TITLE_WAIT = 20
DETERMINISM_FRAMES = 1500
FLIGHT_LIMIT = 9000
IDLE_LIMIT = 40000
DENSITY_WINDOW = 200
SUB_PIXELS = 256
SCREEN_WIDTH = 256
CURSOR_LIMIT = 0xFF
GHOST_SAFETY = 2
CAMPAIGN = tuple(spawn for stage in STAGES for spawn in stage.waves)
SHAPES = {(spawn.kind, spawn.x) for spawn in CAMPAIGN}


def booted(unlocked: bool) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, unlocked)
    return ram


def press(ram: bytearray, names: str, frames: int) -> None:
    for _ in range(frames):
        cartridge.step(ram, buttons_of(names))


def played(unlocked: bool, inputs: list[str]) -> Iterator[bytes]:
    ram = booted(unlocked)
    for names in inputs:
        cartridge.step(ram, buttons_of(names))
        yield bytes(ram)


def without(ram: bytes, address: int) -> bytes:
    return ram[:address] + ram[address + 1 :]


def endless_run(wait: int) -> bytearray:
    ram = booted(True)
    press(ram, "", wait)
    press(ram, "SELECT", 1)
    return ram


def fly_ghost(ram: bytearray, until: int) -> None:
    for _ in range(FLIGHT_LIMIT):
        if ram[at.MODE] == PLAY and ram[at.BOSS_STATE] >= until:
            return
        ram[at.SAFETY] = GHOST_SAFETY
        press(ram, "B", 1)
    raise AssertionError("The ghost never reached the boss")


def densest(spawns: tuple[Spawn, ...]) -> int:
    return max(sum(0 <= other.distance - first.distance < DENSITY_WINDOW for other in spawns) for first in spawns)


def fences_reachable(spawns: tuple[Spawn, ...]) -> bool:
    fences = [spawn for spawn in spawns if spawn.kind == FENCE]
    slack = 2 * (FENCE_HALF_GAP - SHIP_HIT)
    return all(
        abs(second.x - first.x) - slack <= SHIP_SPEED * (second.distance - first.distance) * SUB_PIXELS // SCROLL_BASE
        for first, second in pairwise(fences)
    )


def from_the_campaign(spawn: Spawn) -> bool:
    return (spawn.kind, spawn.x) in SHAPES or (spawn.kind, SCREEN_WIDTH - spawn.x) in SHAPES


def test_select_on_the_locked_title_changes_nothing() -> None:
    inputs = [""] * TITLE_WAIT + ["SELECT"] * 5 + [""] * TITLE_WAIT
    pressed, idle = list(played(False, inputs)), list(played(False, [""] * len(inputs)))
    assert all(without(a, at.PREVIOUS_BUTTONS) == without(b, at.PREVIOUS_BUTTONS) for a, b in zip(pressed, idle))
    assert pressed[-1] == idle[-1]
    assert pressed[-1][at.MODE] == TITLE


def test_unlocked_full_route_wins_on_the_same_frame() -> None:
    inputs = [names for names, frames in load_route(FULL_RUN) for _ in range(frames)]
    locked_wins: list[bool] = []
    unlocked_wins: list[bool] = []
    for locked, unlocked in zip(played(False, inputs), played(True, inputs), strict=True):
        assert without(locked, at.UNLOCKED) == without(unlocked, at.UNLOCKED)
        locked_wins.append(cartridge.won(locked))
        unlocked_wins.append(cartridge.won(unlocked))
    assert True in locked_wins
    assert locked_wins == unlocked_wins


def test_leaving_the_win_screen_unlocks_endless() -> None:
    ram = booted(False)
    for buttons in route_frames(load_route(FULL_RUN)):
        cartridge.step(ram, buttons)
        assert not ram[at.UNLOCKED]
    assert ram[at.MODE] == WIN
    press(ram, "", WIN_RETURN_FRAMES)
    press(ram, "START", 1)
    assert ram[at.MODE] == TITLE and ram[at.UNLOCKED]
    press(ram, "", 1)
    press(ram, "SELECT", 1)
    assert cartridge.endless(bytes(ram))


def test_select_on_the_unlocked_title_starts_endless() -> None:
    ram = endless_run(TITLE_WAIT)
    assert cartridge.endless(bytes(ram))
    assert not cartridge.won(bytes(ram))
    assert cartridge.level(bytes(ram)) == 0
    assert ram[at.MODE] == INTRO and ram[at.LEVEL] == 0


def test_endless_runs_are_deterministic() -> None:
    inputs = [""] * TITLE_WAIT + ["SELECT"] + ["B+LEFT", "B", "A+B+RIGHT", "B+UP"] * (DETERMINISM_FRAMES // 4)
    assert list(played(True, inputs)) == list(played(True, inputs))


def test_different_seeds_give_different_levels() -> None:
    first, second = endless_run(TITLE_WAIT), endless_run(TITLE_WAIT + 1)
    assert word(first, at.ENDLESS_SEED) != word(second, at.ENDLESS_SEED)
    assert current_stage(first).waves != current_stage(second).waves
    assert generated(0x2E17, 3) == generated.__wrapped__(0x2E17, 3)


def test_difficulty_ramps_up_to_a_cap() -> None:
    ramps = [ramp(number) for number in LEVELS]
    assert all(a[0] <= b[0] and a[1] <= b[1] and a[2] >= b[2] for a, b in pairwise(ramps))
    assert ramps[0] != ramps[DIFFICULTY_CAP] == ramps[-1]


def test_every_generated_level_is_fair() -> None:
    density_cap = max(densest(stage.waves) for stage in STAGES)
    for seed in SEEDS:
        for number in LEVELS:
            stage = generated(seed, number)
            spawns = stage.waves
            assert 0 < len(spawns) <= CURSOR_LIMIT
            assert [spawn.distance for spawn in spawns] == sorted(spawn.distance for spawn in spawns)
            assert stage.length > spawns[-1].distance
            assert stage.boss <= ramp(number)[0]
            assert all(from_the_campaign(spawn) for spawn in spawns)
            assert all(LEFT_SIDE <= spawn.x <= RIGHT_SIDE for spawn in spawns)
            assert densest(spawns) <= density_cap
            assert fences_reachable(spawns)


def test_the_real_game_flies_generated_levels_to_their_boss() -> None:
    for seed, number in FLOWN:
        ram = endless_run(TITLE_WAIT)
        set_word(ram, at.ENDLESS_SEED, seed)
        set_word(ram, at.ENDLESS_CLEARED, number)
        fly_ghost(ram, FIGHTING)
        assert ram[at.SPAWN_CURSOR] == len(generated(seed, number).waves)


def test_clearing_an_endless_level_starts_the_next() -> None:
    ram = endless_run(TITLE_WAIT)
    seed = word(ram, at.ENDLESS_SEED)
    fly_ghost(ram, FIGHTING)
    assert ram[at.BOSS_STATE] != NO_BOSS
    hurt_boss(ram, word(ram, at.BOSS_HP))
    assert ram[at.MODE] == CLEAR
    press(ram, "B", CLEAR_FRAMES)
    assert ram[at.MODE] == INTRO
    assert cartridge.level(bytes(ram)) == 1
    assert current_stage(ram) == generated(seed, 1)
    assert ram[at.SPAWN_CURSOR] == 0 and not cartridge.won(bytes(ram))


def test_endless_game_over_waits_for_start() -> None:
    ram = endless_run(TITLE_WAIT)
    for _ in range(IDLE_LIMIT):
        if ram[at.MODE] == GAME_OVER:
            break
        press(ram, "", 1)
    assert ram[at.MODE] == GAME_OVER and cartridge.endless(bytes(ram)) and not cartridge.won(bytes(ram))
    press(ram, "", GAME_OVER_FRAMES * 2)
    assert ram[at.MODE] == GAME_OVER
    press(ram, "START", 1)
    assert ram[at.MODE] == TITLE and not cartridge.endless(bytes(ram)) and ram[at.UNLOCKED]
