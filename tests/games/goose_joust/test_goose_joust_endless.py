from retrospeedlab.games.goose_joust import cartridge
from retrospeedlab.games.goose_joust.arenas import LAST_ARENA
from retrospeedlab.games.goose_joust.codes import CROWN, HURT, INTRO, OVER, TITLE, TUMBLE, WIN
from retrospeedlab.games.goose_joust.endless_arenas import DIFFICULTY_CAP, LAYOUTS, crowd, endless_arena, roster, tier
from retrospeedlab.games.goose_joust.harm import tumble
from retrospeedlab.games.goose_joust.layout import (
    ENDLESS_CLEARED,
    ENDLESS_SEED,
    LIVES,
    MODE,
    MODE_TIMER,
    PREVIOUS_BUTTONS,
    UNLOCKED,
)
from retrospeedlab.games.goose_joust.stage import current_arena
from retrospeedlab.games.goose_joust.tuning import WIN_RETURN_FRAMES
from retrospeedlab.games.shared.ram import Memory, set_word, word
from tests.games.goose_joust.helpers import FULL_RUN, booted, full_run, press, replay, tap, until, until_play
from tests.games.goose_joust.pilot import Pilot

SEEDS = (0x0000, 0x0001, 0x1D2B, 0x4242, 0x7FFF, 0xA5A5, 0xC0DE, 0xFFFF)
TITLE_WAIT = 30
WATCHED_FRAMES = 1800
DIFFERENT_WAITS = 10
PLAYED = ((0x1D2B, 0), (0xC0DE, DIFFICULTY_CAP + 2))
PILOT_LIMIT = 12_000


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
    assert ram[MODE] == CROWN
    until(ram, "", lambda now: now[MODE] == WIN, WIN_RETURN_FRAMES * 3)
    press(ram, "", WIN_RETURN_FRAMES)
    assert not ram[UNLOCKED]
    tap(ram, "START")
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1


def test_select_on_the_unlocked_title_starts_endless() -> None:
    ram = endless_run(TITLE_WAIT)

    assert cartridge.endless(bytes(ram)) and not cartridge.won(bytes(ram))
    assert cartridge.level(bytes(ram)) == 0 and ram[MODE] == INTRO
    assert current_arena(ram) == endless_arena(word(ram, ENDLESS_SEED), 0)


def test_start_on_the_unlocked_title_still_starts_the_campaign() -> None:
    ram = booted(True)
    press(ram, "START", 1)

    assert ram[MODE] == INTRO and not cartridge.endless(bytes(ram))


def test_the_same_seed_and_inputs_replay_the_same_run() -> None:
    runs = [until_play(endless_run(TITLE_WAIT)) for _ in range(3)]
    for ram in runs:
        press(ram, "RIGHT", 120)
        for _ in range(20):
            tap(ram, "A+LEFT")
            press(ram, "LEFT", 6)

    assert runs[0] == runs[1] == runs[2]


def test_different_waits_give_different_seeds_and_arenas() -> None:
    seeds = {word(endless_run(wait), ENDLESS_SEED) for wait in range(TITLE_WAIT, TITLE_WAIT + DIFFERENT_WAITS)}
    arenas = {endless_arena(seed, DIFFICULTY_CAP) for seed in seeds}

    assert len(seeds) == DIFFERENT_WAITS
    assert len(arenas) >= DIFFERENT_WAITS // 2


def test_generated_arenas_use_campaign_layouts_without_the_finale() -> None:
    for seed in SEEDS:
        for number in range(DIFFICULTY_CAP + 6):
            arena = endless_arena(seed, number)
            assert any(arena.ledges == layout.ledges and arena.piece == layout.piece for layout in LAYOUTS)
            assert arena.roster == roster(number) and arena.crowd == crowd(number)


def test_the_ramp_reaches_its_cap() -> None:
    assert roster(0) < roster(DIFFICULTY_CAP) == roster(DIFFICULTY_CAP + 40)
    assert crowd(0) < crowd(DIFFICULTY_CAP) == crowd(DIFFICULTY_CAP + 40)
    assert tier(0) < tier(DIFFICULTY_CAP) == tier(DIFFICULTY_CAP + 40)
    assert LAST_ARENA == len(LAYOUTS)


def test_generated_arenas_are_cleared_through_the_real_step() -> None:
    for seed, number in PLAYED:
        ram = endless_run(TITLE_WAIT)
        set_word(ram, ENDLESS_SEED, seed)
        set_word(ram, ENDLESS_CLEARED, number)
        until_play(ram)
        ram[LIVES] = 9
        pilot = Pilot()
        for _ in range(PILOT_LIMIT):
            if word(ram, ENDLESS_CLEARED) > number:
                break
            if ram[MODE] == TUMBLE:
                ram[LIVES] = 9
            pilot.fly(ram)

        assert word(ram, ENDLESS_CLEARED) == number + 1 and cartridge.endless(bytes(ram)), (seed, number)


def test_losing_the_last_life_ends_the_run_and_start_returns_to_the_title() -> None:
    ram = until_play(endless_run(TITLE_WAIT))
    ram[LIVES] = 1
    assert tumble(ram, None) == HURT
    until(ram, "", lambda now: now[MODE] == OVER, PILOT_LIMIT)

    over = bytes(ram)
    assert cartridge.endless(over) and not cartridge.won(over)
    assert cartridge.level(over) == word(ram, ENDLESS_CLEARED)
    tap(ram, "START")
    assert ram[MODE] == OVER
    press(ram, "", ram[MODE_TIMER])
    tap(ram, "START")
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1 and not cartridge.endless(bytes(ram))
