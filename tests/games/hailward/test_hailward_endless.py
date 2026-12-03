from retrospeedlab.games.hailward import cartridge
from retrospeedlab.games.hailward.codes import FINALE, INTRO, OVER, PLAY, TITLE, WIN
from retrospeedlab.games.hailward.endless_waves import CAPPED_FROM, COASTS, endless_wave, ramp
from retrospeedlab.games.hailward.layout import (
    BOAT_SLOTS,
    ENDLESS_CLEARED,
    ENDLESS_SEED,
    LIGHT_MASK,
    MODE,
    MODE_TIMER,
    PREVIOUS_BUTTONS,
    UNLOCKED,
)
from retrospeedlab.games.hailward.stage import current_wave
from retrospeedlab.games.hailward.tuning import WIN_HOLD_FRAMES
from retrospeedlab.games.hailward.waves import WAVES
from retrospeedlab.games.shared.ram import Memory, word
from tests.games.hailward.helpers import FULL_RUN, NOTHING, booted, endless_at, full_run, press, replay, tap
from tests.games.hailward.pilot import fly

SEEDS = (0x0000, 0x0001, 0x1D2B, 0x2F00, 0x4242, 0x5A5A, 0x7FFF, 0x8001, 0xA5A5, 0xC0DE, 0xF00D, 0xFFFF)
LEVELS = range(CAPPED_FROM + 20)
FLOWN = ((SEEDS[2], 0), (SEEDS[5], CAPPED_FROM // 2), (SEEDS[9], CAPPED_FROM + 3))
TITLE_WAIT = 30
WATCHED_FRAMES = 600
SQUALL_LIMIT = 60 * 120
DIFFERENT_WAITS = 10
FASTEST_SPAWN = 20


def without(ram: Memory, address: int) -> bytes:
    return bytes(ram[:address] + ram[address + 1 :])


def endless_run(wait: int) -> bytearray:
    ram = booted(True)
    press(ram, "", wait)
    press(ram, "SELECT", 1)
    return ram


def first_won(frames: tuple[bytes, ...]) -> int:
    return next(index for index, ram in enumerate(frames) if cartridge.won(ram))


def test_select_on_the_locked_title_changes_nothing() -> None:
    pressed, idle = booted(False), booted(False)
    press(pressed, "", TITLE_WAIT)
    press(idle, "", TITLE_WAIT)
    press(pressed, "SELECT", 1)
    press(idle, "", 1)

    assert without(pressed, PREVIOUS_BUTTONS) == without(idle, PREVIOUS_BUTTONS)
    for _ in range(WATCHED_FRAMES):
        press(pressed, "", 1)
        press(idle, "", 1)
        assert pressed == idle
    assert pressed[MODE] == TITLE and not cartridge.endless(bytes(pressed))


def test_the_full_route_wins_on_the_same_frame_when_unlocked() -> None:
    locked, unlocked = full_run(), tuple(replay(FULL_RUN, True))

    assert len(locked) == len(unlocked)
    assert first_won(locked) == first_won(unlocked)
    for before, after in zip(locked, unlocked):
        assert without(before, UNLOCKED) == without(after, UNLOCKED)
        assert after[UNLOCKED] == 1


def test_the_win_unlocks_endless_only_when_leaving_the_win_screen() -> None:
    frames = full_run()
    ram = bytearray(frames[-1])

    assert all(not frame[UNLOCKED] for frame in frames)
    assert ram[MODE] == FINALE
    while ram[MODE] != WIN:
        cartridge.step(ram, NOTHING)
    press(ram, "", WIN_HOLD_FRAMES)
    assert not ram[UNLOCKED]
    tap(ram, "START")
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1


def test_select_on_the_unlocked_title_starts_endless() -> None:
    ram = endless_run(TITLE_WAIT)

    assert cartridge.endless(bytes(ram)) and not cartridge.won(bytes(ram))
    assert cartridge.level(bytes(ram)) == 0 and ram[MODE] == INTRO
    assert current_wave(ram) == endless_wave(word(ram, ENDLESS_SEED), 0)


def test_start_on_the_unlocked_title_still_starts_the_campaign() -> None:
    ram = booted(True)
    press(ram, "START", 1)

    assert ram[MODE] == INTRO and not cartridge.endless(bytes(ram)) and current_wave(ram) == WAVES[0]


def test_the_same_seed_and_inputs_replay_the_same_run() -> None:
    ram = endless_run(TITLE_WAIT)
    presses = fly(ram, lambda now: word(now, ENDLESS_CLEARED) == 1, SQUALL_LIMIT)
    copy = endless_run(TITLE_WAIT)
    for names in presses:
        press(copy, names, 1)

    assert copy == ram and word(ram, ENDLESS_CLEARED) == 1


def test_different_waits_give_different_seeds_and_squalls() -> None:
    seeds = {word(endless_run(wait), ENDLESS_SEED) for wait in range(TITLE_WAIT, TITLE_WAIT + DIFFERENT_WAITS)}
    squalls = {endless_wave(seed, CAPPED_FROM) for seed in seeds}

    assert len(seeds) == DIFFERENT_WAITS
    assert len(squalls) > 1


def test_every_generated_squall_is_fair() -> None:
    for seed in SEEDS:
        for number in LEVELS:
            wave = endless_wave(seed, number)
            assert endless_wave(seed, number) == wave
            assert 0 < wave.fleet.quota and 0 < wave.fleet.afloat <= BOAT_SLOTS, (seed, number)
            assert wave.storm.every >= FASTEST_SPAWN and wave.storm.every <= 255, (seed, number)
            assert 0 <= wave.coast < COASTS and not wave.piece.crown, (seed, number)
            assert wave.piece.floe_every <= 255 and wave.piece.knot_every <= 255, (seed, number)


def test_the_pilot_weathers_generated_squalls_through_the_real_step() -> None:
    for seed, number in FLOWN:
        ram = endless_at(seed, number)
        fly(ram, lambda now: word(now, ENDLESS_CLEARED) > number or now[MODE] == OVER, SQUALL_LIMIT)

        assert word(ram, ENDLESS_CLEARED) == number + 1 and ram[MODE] in (INTRO, PLAY), (seed, number)


def test_the_ramp_reaches_its_cap() -> None:
    easy, hard = endless_wave(SEEDS[0], 0), endless_wave(SEEDS[0], CAPPED_FROM)

    assert ramp(CAPPED_FROM) == ramp(CAPPED_FROM + 40)
    assert easy.fleet.quota < hard.fleet.quota and easy.storm.every > hard.storm.every
    assert hard.storm == endless_wave(SEEDS[0], CAPPED_FROM + 40).storm


def test_a_dark_village_ends_the_run_and_start_returns_to_the_title() -> None:
    ram = endless_at(SEEDS[3], 2)
    ram[LIGHT_MASK] = 0
    press(ram, "", 1)
    while ram[MODE] != OVER:
        press(ram, "", 1)

    over = bytes(ram)
    assert cartridge.endless(over) and not cartridge.won(over) and cartridge.level(over) == 2
    tap(ram, "START")
    assert ram[MODE] == OVER
    press(ram, "", ram[MODE_TIMER])
    tap(ram, "START")
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1 and not cartridge.endless(bytes(ram))
