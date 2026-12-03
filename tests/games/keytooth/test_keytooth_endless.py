from collections.abc import Callable

from retrospeedlab.games.keytooth import cartridge
from retrospeedlab.games.keytooth.codes import INTRO, LOCKED, OVER, PLAY, STAIRS, TITLE, WIN
from retrospeedlab.games.keytooth.endless_floors import CAPPED_FROM, FIRST_ROOMS, MAX_ROOMS, endless_floor
from retrospeedlab.games.keytooth.endless_run import floors_cleared
from retrospeedlab.games.keytooth.flow import CAMPAIGN_SEED
from retrospeedlab.games.keytooth.harm import hero_point, hurt
from retrospeedlab.games.keytooth.layout import ENDLESS_SEED, MODE, MODE_TIMER, PREVIOUS_BUTTONS, RNG, TEETH, UNLOCKED
from retrospeedlab.games.keytooth.plans import FloorPlan
from retrospeedlab.games.keytooth.stage import floor_plan
from retrospeedlab.games.keytooth.tuning import FLOOR_BONUS, MAX_TEETH, OVER_RETURN_FRAMES, START_TEETH
from retrospeedlab.games.shared.ram import Memory, word
from tests.games.keytooth.helpers import FULL_RUN, full_run, powered_on, press, replay, until
from tests.games.keytooth.maps import locks_on_cheapest_route, map_problems
from tests.games.keytooth.pilot import Pilot

SEEDS = (0x0000, 0x0001, 0x1D2B, 0x2F00, 0x4242, 0x5A5A, 0x7FFF, 0x8001, 0xA5A5, 0xBEA7, 0xC0DE, 0xFFFF)
FLOOR_NUMBERS = range(CAPPED_FROM + 14)
TITLE_WAIT = 30
WATCHED_FRAMES = 1800
FLOOR_LIMIT = 9000
PILOT_SEEDS = (0x1D2B, 0xC0DE)
PILOT_FLOORS = 3
WIN_LIMIT = 2000


def without(ram: Memory, address: int) -> bytes:
    return bytes(ram[:address] + ram[address + 1 :])


def endless_run(wait: int) -> bytearray:
    ram = powered_on(True)
    press(ram, "", wait)
    press(ram, "SELECT", 1)
    return ram


def fly(ram: bytearray, done: Callable[[bytearray], bool], limit: int) -> list[str]:
    pilot = Pilot()
    for _ in range(limit):
        if done(ram):
            return pilot.presses
        pilot.fly(ram)
    raise AssertionError(f"The pilot did not get there in {limit} frames")


def first_won(frames: list[bytes] | tuple[bytes, ...]) -> int:
    return next(index for index, ram in enumerate(frames) if cartridge.won(ram))


def test_select_on_the_locked_title_changes_nothing() -> None:
    pressed, idle = powered_on(False), powered_on(False)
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
    for before, after in zip(locked, unlocked, strict=True):
        assert without(before, UNLOCKED) == without(after, UNLOCKED)
        assert after[UNLOCKED] == 1


def test_the_win_unlocks_endless_only_when_leaving_the_win_screen() -> None:
    frames = full_run()
    ram = bytearray(frames[-1])

    assert all(not frame[UNLOCKED] for frame in frames)
    until(ram, "", lambda now: now[MODE] == WIN and not now[MODE_TIMER], WIN_LIMIT)
    assert not ram[UNLOCKED]
    press(ram, "START", 1)
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1


def test_select_on_the_unlocked_title_starts_endless() -> None:
    ram = endless_run(TITLE_WAIT)

    assert cartridge.endless(bytes(ram)) and not cartridge.won(bytes(ram))
    assert cartridge.level(bytes(ram)) == 0 and ram[MODE] == INTRO and ram[TEETH] == START_TEETH


def test_start_on_the_unlocked_title_still_starts_the_campaign_with_its_fixed_seed() -> None:
    early, late = powered_on(True), powered_on(True)
    press(late, "", TITLE_WAIT)
    press(early, "START", 1)
    press(late, "START", 1)

    assert early[MODE] == INTRO and not cartridge.endless(bytes(early))
    assert word(early, RNG) == word(late, RNG) == CAMPAIGN_SEED


def recorded(ram: bytearray, presses: list[str]) -> list[bytes]:
    frames: list[bytes] = []
    for names in presses:
        press(ram, names, 1)
        frames.append(bytes(ram))
    return frames


def test_the_same_seed_and_inputs_replay_the_same_run() -> None:
    ram = endless_run(TITLE_WAIT)
    presses = fly(ram, lambda now: cartridge.level(bytes(now)) == 1, FLOOR_LIMIT)
    first, second = recorded(endless_run(TITLE_WAIT), presses), recorded(endless_run(TITLE_WAIT), presses)

    assert first == second
    assert first[-1] == bytes(ram)


def test_different_seeds_give_different_floors() -> None:
    seeds = {word(endless_run(wait), ENDLESS_SEED) for wait in range(TITLE_WAIT, TITLE_WAIT + 10)}
    layouts = {
        (endless_floor(seed, number).doors, endless_floor(seed, number).rooms) for seed in seeds for number in (0, 9)
    }

    assert len(seeds) == 10
    assert len(layouts) >= 15


def test_every_generated_floor_is_whole_and_reaches_its_stairs_through_one_lock_at_most() -> None:
    checked = 0
    for seed in SEEDS:
        for number in FLOOR_NUMBERS:
            plan = endless_floor(seed, number)
            assert FIRST_ROOMS <= room_count(plan) <= MAX_ROOMS
            assert map_problems(plan) == [], (seed, number)
            assert locks_on_cheapest_route(plan) <= 1, (seed, number)
            assert plan.room(plan.exit_room()).item(STAIRS) is not None
            checked += 1

    assert checked >= 300


def test_the_pilot_clears_generated_floors_through_the_real_step() -> None:
    for seed in PILOT_SEEDS:
        ram = endless_run(TITLE_WAIT)
        ram[ENDLESS_SEED], ram[ENDLESS_SEED + 1] = seed & 0xFF, seed >> 8
        fly(ram, lambda now: floors_cleared(now) >= PILOT_FLOORS, FLOOR_LIMIT * PILOT_FLOORS)

        assert cartridge.endless(bytes(ram)) and ram[MODE] != OVER


def room_count(plan: FloorPlan) -> int:
    return sum(room is not None for room in plan.rooms)


def lock_count(plan: FloorPlan) -> int:
    return sum(kind == LOCKED for kind in plan.doors)


def test_the_ramp_grows_to_its_cap() -> None:
    easy, hard, beyond = (endless_floor(SEEDS[2], number) for number in (0, CAPPED_FROM, CAPPED_FROM + 40))

    assert room_count(easy) == FIRST_ROOMS
    assert room_count(hard) == room_count(beyond) == MAX_ROOMS
    assert lock_count(hard) >= lock_count(easy)


def test_clearing_a_floor_starts_the_next_one_with_two_more_teeth() -> None:
    ram = endless_run(TITLE_WAIT)
    fly(ram, lambda now: now[MODE] == PLAY, FLOOR_LIMIT)
    ram[TEETH] = 2
    seed = word(ram, ENDLESS_SEED)
    fly(ram, lambda now: cartridge.level(bytes(now)) == 1, FLOOR_LIMIT)

    assert ram[MODE] == INTRO and cartridge.endless(bytes(ram)) and not cartridge.won(bytes(ram))
    assert ram[TEETH] >= min(MAX_TEETH, FLOOR_BONUS + 1)
    until(ram, "", lambda now: now[MODE] == PLAY, FLOOR_LIMIT)
    assert floor_plan(ram) is endless_floor(seed, 1)


def test_one_shatter_ends_the_run_and_start_returns_to_the_title() -> None:
    ram = endless_run(TITLE_WAIT)
    until(ram, "", lambda now: now[MODE] == PLAY, FLOOR_LIMIT)
    ram[TEETH] = 0
    hurt(ram, *hero_point(ram))
    until(ram, "", lambda now: now[MODE] == OVER, FLOOR_LIMIT)

    over = bytes(ram)
    assert cartridge.endless(over) and not cartridge.won(over) and cartridge.level(over) == 0
    press(ram, "START", 1)
    assert ram[MODE] == OVER
    press(ram, "", OVER_RETURN_FRAMES)
    press(ram, "START", 1)
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1 and not cartridge.endless(bytes(ram))
