from hashlib import sha256

from retrospeedlab.games.drumfort import cartridge
from retrospeedlab.games.drumfort import layout as at
from retrospeedlab.games.drumfort.codes import FERROX, GAME_OVER, INTRO, NIBBLER, TITLE, WIN
from retrospeedlab.games.drumfort.endless import (
    COGS_FLOOR,
    DIFFICULTY_CAP,
    GAP_FLOOR,
    REST_FLOOR,
    SOURCES,
    endless_stage,
    tier,
)
from retrospeedlab.games.drumfort.flow import enter_stage
from retrospeedlab.games.drumfort.grid import LANES
from retrospeedlab.games.drumfort.stages import ALL_CARDS, Stage
from retrospeedlab.games.drumfort.tuning import GAME_OVER_FRAMES, START_LOCKS, WIN_RETURN_FRAMES
from retrospeedlab.games.drumfort.waves import Wave
from retrospeedlab.games.shared.ram import Memory, set_word, word
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.drumfort.bench import FULL_RUN, lone_foe, press
from tests.games.drumfort.pilot import Pilot, fight_field

SEEDS = (0x0000, 0x1D2B, 0x5A5A, 0x8001, 0xC0DE, 0xFFFF)
LEVELS = range(DIFFICULTY_CAP + 80)
FLOWN_SEEDS = (0x0001, 0x0309, 0x4242, 0xEA60)
FLOWN_LEVELS = (0, 6, 12, DIFFICULTY_CAP, DIFFICULTY_CAP + 9, DIFFICULTY_CAP + 30)
FIELD_LIMIT = 9000
TITLE_WAIT = 20
OTHER_WAIT = 21
WATCHED_TAPS = 1500
NEAR_GATE = 30


def booted(unlocked: bool) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, unlocked)
    return ram


def endless_run(wait: int) -> bytearray:
    ram = booted(True)
    press(ram, "", wait)
    press(ram, "SELECT", 1)
    return ram


def field(seed: int, number: int) -> Pilot:
    ram = endless_run(TITLE_WAIT)
    set_word(ram, at.ENDLESS_SEED, seed)
    set_word(ram, at.ENDLESS_CLEARS, number)
    enter_stage(ram)
    return Pilot(ram, [], 0)


def without(ram: Memory, address: int) -> bytes:
    return bytes(ram[:address] + ram[address + 1 :])


def kinds(wave: Wave) -> list[int]:
    return [spawn.kind for spawn in wave.spawns]


def built_from_campaign(stage: Stage, number: int) -> bool:
    window = SOURCES[max(0, tier(number) - 1) : tier(number) + 1]
    return all(
        any(kinds(wave) == kinds(source.waves[index])[: len(wave.spawns)] for source in window)
        for index, wave in enumerate(stage.waves)
    )


def fair(stage: Stage, number: int) -> bool:
    spawns = [spawn for wave in stage.waves for spawn in wave.spawns]
    return (
        built_from_campaign(stage, number)
        and len(spawns) <= at.FOE_SLOTS
        and all(spawn.kind != FERROX and 0 <= spawn.lane < LANES and spawn.gap >= GAP_FLOOR for spawn in spawns)
        and stage.cogs >= COGS_FLOOR
        and stage.rest >= REST_FLOOR
        and stage.cards == ALL_CARDS
    )


def test_select_on_the_locked_title_changes_nothing() -> None:
    pressed, idle = booted(False), booted(False)
    for _ in range(WATCHED_TAPS):
        press(pressed, "SELECT", 1)
        press(idle, "", 1)
        assert without(pressed, at.PREVIOUS_BUTTONS) == without(idle, at.PREVIOUS_BUTTONS)
        press(pressed, "", 1)
        press(idle, "", 1)
        assert pressed == idle


def test_the_unlocked_full_run_wins_on_the_same_frame_and_differs_only_in_the_unlock() -> None:
    locked, unlocked = booted(False), booted(True)
    for buttons in route_frames(load_route(FULL_RUN)):
        cartridge.step(locked, buttons)
        cartridge.step(unlocked, buttons)
        assert without(locked, at.UNLOCK) == without(unlocked, at.UNLOCK)
        assert cartridge.won(bytes(locked)) == cartridge.won(bytes(unlocked))
    assert cartridge.won(bytes(unlocked)) and (locked[at.UNLOCK], unlocked[at.UNLOCK]) == (0, 1)


def test_leaving_the_win_screen_unlocks_endless() -> None:
    ram = booted(False)
    for buttons in route_frames(load_route(FULL_RUN)):
        cartridge.step(ram, buttons)
        assert not ram[at.UNLOCK]
    assert ram[at.MODE] == WIN
    press(ram, "", WIN_RETURN_FRAMES)
    press(ram, "START", 1)
    assert (ram[at.MODE], ram[at.UNLOCK]) == (TITLE, 1)
    press(ram, "", 1)
    press(ram, "SELECT", 1)
    assert cartridge.endless(ram)


def test_select_on_the_unlocked_title_starts_endless() -> None:
    ram = endless_run(TITLE_WAIT)
    assert cartridge.endless(ram) and not cartridge.won(bytes(ram))
    assert (cartridge.level(bytes(ram)), ram[at.MODE], ram[at.LOCKS]) == (0, INTRO, START_LOCKS)
    assert word(ram, at.COGS) == endless_stage(word(ram, at.ENDLESS_SEED), 0).cogs


def test_the_same_seed_and_inputs_give_the_same_run() -> None:
    def fingerprint(wait: int) -> str:
        pilot = Pilot(endless_run(wait), [], 0)
        fight_field(pilot, FIELD_LIMIT)
        return sha256(bytes(pilot.ram) + "".join(pilot.presses).encode()).hexdigest()

    assert fingerprint(TITLE_WAIT) == fingerprint(TITLE_WAIT)
    first, other = endless_run(TITLE_WAIT), endless_run(OTHER_WAIT)
    assert word(first, at.ENDLESS_SEED) != word(other, at.ENDLESS_SEED)
    first_seed, other_seed = word(first, at.ENDLESS_SEED), word(other, at.ENDLESS_SEED)
    assert any(endless_stage(first_seed, number) != endless_stage(other_seed, number) for number in LEVELS)
    assert len({endless_stage(seed, DIFFICULTY_CAP).waves for seed in SEEDS}) == len(SEEDS)


def test_every_generated_field_is_built_fairly_from_campaign_waves() -> None:
    assert all(fair(endless_stage(seed, number), number) for seed in SEEDS for number in LEVELS)


def test_the_pilot_clears_fields_from_the_first_to_past_the_difficulty_cap() -> None:
    for seed in FLOWN_SEEDS:
        for number in FLOWN_LEVELS:
            pilot = field(seed, number)
            assert fight_field(pilot, FIELD_LIMIT), (seed, number)
            assert not cartridge.won(bytes(pilot.ram))


def test_clearing_a_field_counts_it_and_opens_the_next() -> None:
    pilot = Pilot(endless_run(TITLE_WAIT), [], 0)
    seed = word(pilot.ram, at.ENDLESS_SEED)
    assert fight_field(pilot, FIELD_LIMIT)
    ram = pilot.ram
    assert (cartridge.level(bytes(ram)), ram[at.MODE], ram[at.LOCKS]) == (1, INTRO, START_LOCKS)
    assert word(ram, at.COGS) == endless_stage(seed, 1).cogs
    assert cartridge.endless(ram) and not cartridge.won(bytes(ram))


def test_the_endless_game_over_waits_for_start_and_keeps_the_unlock() -> None:
    ram = endless_run(TITLE_WAIT)
    press(ram, "", 1)
    while ram[at.MODE] == INTRO:
        press(ram, "", 1)
    for lane in range(START_LOCKS):
        lone_foe(ram, NIBBLER, lane, NEAR_GATE)
        press(ram, "", NEAR_GATE)
    assert ram[at.MODE] == GAME_OVER and cartridge.endless(ram) and cartridge.level(bytes(ram)) == 0
    press(ram, "", GAME_OVER_FRAMES)
    assert ram[at.MODE] == GAME_OVER and cartridge.endless(ram)
    press(ram, "START", 1)
    assert ram[at.MODE] == TITLE and not cartridge.endless(ram) and ram[at.UNLOCK] == 1
