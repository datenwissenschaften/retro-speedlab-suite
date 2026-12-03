from retrospeedlab.games.fusehop import cartridge
from retrospeedlab.games.fusehop.codes import CLEAR, CRAWLER, FINALE, INTRO, OVER, TITLE, WIN
from retrospeedlab.games.fusehop.endless_chambers import CAPPED_FROM, endless_chamber, ramp
from retrospeedlab.games.fusehop.layout import (
    CLEARED,
    FOE_KIND,
    FOE_X,
    FOE_Y,
    FOES,
    HERO_X,
    HERO_Y,
    LIVES,
    MODE,
    MODE_TIMER,
    PREVIOUS_BUTTONS,
    RUN_SEED,
    UNLOCKED,
)
from retrospeedlab.games.fusehop.stage import current_chamber
from retrospeedlab.games.fusehop.transitions import begin_chamber
from retrospeedlab.games.fusehop.tuning import WIN_HOLD_FRAMES
from retrospeedlab.games.shared.ram import Memory, set_word, word
from tests.games.fusehop.helpers import FULL_RUN, NOTHING, booted, full_run, press, replay, tap, until_play
from tests.games.fusehop.pilot import clear_chamber
from tests.games.fusehop.test_fusehop_chambers import fair

SEEDS = (0x0000, 0x0001, 0x1D2B, 0x2F00, 0x4242, 0x5A5A, 0x7FFF, 0x8001, 0xA5A5, 0xC0DE, 0xF00D, 0xFFFF)
LEVELS = range(CAPPED_FROM + 10)
FLOWN_SEEDS = (0x0001, 0x1D2B)
FLOWN_LEVELS = (0, CAPPED_FROM // 2, CAPPED_FROM, CAPPED_FROM + 7)
TITLE_WAIT = 30
WATCHED_FRAMES = 1800
DIFFERENT_WAITS = 10
SETTLED = (CLEAR, FINALE)
FAR_LEVEL = CAPPED_FROM + 40
FIRST_ORDER = 1
LOSS_LIMIT = 200


def without(ram: Memory, address: int) -> bytes:
    return bytes(ram[:address] + ram[address + 1 :])


def settled(ram: Memory) -> bool:
    return ram[MODE] in SETTLED


def endless_run(wait: int) -> bytearray:
    ram = booted(True)
    press(ram, "", wait)
    press(ram, "SELECT", 1)
    return ram


def endless_at(seed: int, number: int) -> bytearray:
    ram = endless_run(TITLE_WAIT)
    set_word(ram, RUN_SEED, seed)
    set_word(ram, CLEARED, number)
    begin_chamber(ram)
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
    assert current_chamber(ram) == endless_chamber(word(ram, RUN_SEED), 0)


def test_start_on_the_unlocked_title_still_starts_the_campaign() -> None:
    ram = booted(True)
    press(ram, "START", 1)

    assert ram[MODE] == INTRO and not cartridge.endless(bytes(ram))


def test_the_same_seed_and_inputs_replay_the_same_run() -> None:
    ram = until_play(endless_run(TITLE_WAIT))
    start = bytes(ram)
    presses = clear_chamber(ram, settled, FIRST_ORDER)
    assert presses is not None
    copies = [bytearray(start) for _ in range(2)]
    for copy in copies:
        for names in presses:
            press(copy, names, 1)

    assert copies[0] == copies[1] == ram


def test_different_waits_give_different_seeds_and_chambers() -> None:
    seeds = {word(endless_run(wait), RUN_SEED) for wait in range(TITLE_WAIT, TITLE_WAIT + DIFFERENT_WAITS)}
    chambers = {endless_chamber(seed, number) for seed in seeds for number in (CAPPED_FROM // 2, CAPPED_FROM)}

    assert len(seeds) == DIFFERENT_WAITS
    assert len(chambers) >= DIFFERENT_WAITS


def test_every_generated_chamber_is_walled_and_fair() -> None:
    checked = 0
    for seed in SEEDS:
        for number in LEVELS:
            assert fair(current_chamber(endless_at(seed, number))), (seed, number)
            checked += 1

    assert checked >= 300


def test_generated_chambers_are_cleared_through_the_real_step() -> None:
    for seed in FLOWN_SEEDS:
        for number in FLOWN_LEVELS:
            ram = until_play(endless_at(seed, number))
            presses = clear_chamber(ram, settled, FIRST_ORDER)

            assert presses is not None and ram[MODE] == CLEAR, (seed, number)
            press(ram, "", ram[MODE_TIMER] + 1)
            assert word(ram, CLEARED) == number + 1 and ram[MODE] == INTRO, (seed, number)


def test_the_ramp_reaches_its_cap() -> None:
    def crowd(number: int) -> int:
        return sum(row.count(mark) for row in endless_chamber(1, number).rows for mark in "%^ocdP")

    assert ramp(1, 4, 0) < ramp(1, 4, CAPPED_FROM) == ramp(1, 4, FAR_LEVEL)
    assert crowd(0) < crowd(CAPPED_FROM)


def test_clearing_a_chamber_starts_the_next_generated_one() -> None:
    ram = until_play(endless_run(TITLE_WAIT))
    seed = word(ram, RUN_SEED)
    assert clear_chamber(ram, settled, FIRST_ORDER) is not None
    press(ram, "", ram[MODE_TIMER] + 1)

    assert ram[MODE] == INTRO and cartridge.endless(bytes(ram)) and cartridge.level(bytes(ram)) == 1
    assert current_chamber(ram) == endless_chamber(seed, 1) and not cartridge.won(bytes(ram))


def test_the_last_life_ends_the_run_and_start_returns_to_the_title() -> None:
    ram = until_play(endless_run(TITLE_WAIT))
    ram[LIVES] = 1
    ram[FOES + FOE_KIND], ram[FOES + FOE_X], ram[FOES + FOE_Y] = CRAWLER, ram[HERO_X], ram[HERO_Y]
    for _ in range(LOSS_LIMIT):
        if ram[MODE] == OVER:
            break
        press(ram, "", 1)

    over = bytes(ram)
    assert (
        ram[MODE] == OVER
        and cartridge.endless(over)
        and not cartridge.won(over)
        and cartridge.level(over) == word(ram, CLEARED)
    )
    tap(ram, "START")
    assert ram[MODE] == OVER
    press(ram, "", ram[MODE_TIMER])
    tap(ram, "START")
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1 and not cartridge.endless(bytes(ram))
