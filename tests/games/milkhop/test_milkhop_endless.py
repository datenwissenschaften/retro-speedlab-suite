from retrospeedlab.games.milkhop import cartridge
from retrospeedlab.games.milkhop.codes import BRIDGE, CANAL, FINALE, INTRO, OVER, PATH, PLAY, QUAY, ROAD, TITLE, WIN
from retrospeedlab.games.milkhop.endless_districts import (
    CAPPED_FROM,
    DOOR_COLUMNS,
    SAFE_GAP,
    canal_traffic,
    road_traffic,
)
from retrospeedlab.games.milkhop.girl import girl_px
from retrospeedlab.games.milkhop.lanes import District, Lane
from retrospeedlab.games.milkhop.layout import (
    CLEARED,
    GIRL_ROW,
    LIVES,
    MODE,
    MODE_TIMER,
    PREVIOUS_BUTTONS,
    RUN_SEED,
    UNLOCKED,
)
from retrospeedlab.games.milkhop.stage import current_district, generated
from retrospeedlab.games.milkhop.transitions import start_street, switch
from retrospeedlab.games.milkhop.tuning import (
    NORTH_QUAY,
    ROWS,
    SOUTH_QUAY,
    START_COLUMN,
    SUBPIXELS,
    TILE,
    WIN_HOLD_FRAMES,
)
from retrospeedlab.games.shared.ram import Memory, set_word, word
from tests.games.milkhop.helpers import FULL_RUN, NOTHING, booted, full_run, press, replay, sink, tap
from tests.games.milkhop.pilot import deliver_next

SEEDS = (0x0000, 0x0001, 0x1D2B, 0x2F00, 0x4242, 0x5A5A, 0x7FFF, 0x8001, 0xA5A5, 0xC0DE, 0xF00D, 0xFFFF)
LEVELS = range(CAPPED_FROM + 14)
FLOWN_SEEDS = SEEDS[:2]
FLOWN_LEVELS = (0, CAPPED_FROM // 2, CAPPED_FROM, CAPPED_FROM + 7)
CROSSING_LIMIT = 1500
TITLE_WAIT = 30
WATCHED_FRAMES = 1800
DIFFERENT_WAITS = 10
MOST_IN_A_ROW = 3
LEAST_BOATS = 4
WIDEST_SPEED = 32


def without(ram: Memory, address: int) -> bytes:
    return bytes(ram[:address] + ram[address + 1 :])


def endless_run(wait: int) -> bytearray:
    ram = booted(True)
    press(ram, "", wait)
    press(ram, "SELECT", 1)
    return ram


def endless_at(seed: int, number: int) -> bytearray:
    ram = endless_run(TITLE_WAIT)
    set_word(ram, RUN_SEED, seed)
    set_word(ram, CLEARED, number)
    start_street(ram, START_COLUMN * TILE * SUBPIXELS)
    switch(ram, PLAY, 0)
    return ram


def first_won(frames: tuple[bytes, ...]) -> int:
    return next(index for index, ram in enumerate(frames) if cartridge.won(ram))


def gaps(lane: Lane) -> list[int]:
    things = sorted(lane.things, key=lambda thing: thing.x)
    ends = [thing.x + thing.length for thing in things]
    starts = [thing.x for thing in things[1:]] + [things[0].x + lane.period]
    return [(start - end) // TILE for start, end in zip(starts, ends, strict=True) if start > end]


def fair_lane(lane: Lane) -> bool:
    if lane.kind == ROAD:
        return bool(lane.things) and min(gaps(lane)) >= SAFE_GAP and 0 < abs(lane.speed) <= WIDEST_SPEED
    if lane.kind == CANAL:
        covered = sum(thing.length for thing in lane.things)
        return covered * LEAST_BOATS >= lane.period and 0 < abs(lane.speed) <= WIDEST_SPEED
    return lane.kind == PATH


def fair(district: District) -> bool:
    kinds = [lane.kind for lane in district.lanes]
    run = longest = 0
    for kind in kinds[1:-1]:
        run = 0 if kind == PATH else run + 1
        longest = max(longest, run)
    door = DOOR_COLUMNS[0] <= district.orders[0] <= DOOR_COLUMNS[1]
    lanes_fair = all(fair_lane(lane) for lane in district.lanes[1:-1])
    quays = kinds[0] == kinds[-1] == QUAY and len(kinds) == ROWS
    return quays and door and lanes_fair and longest <= MOST_IN_A_ROW and BRIDGE not in kinds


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
    assert current_district(ram) == generated(word(ram, RUN_SEED), 0)


def test_start_on_the_unlocked_title_still_starts_the_campaign() -> None:
    ram = booted(True)
    press(ram, "START", 1)

    assert ram[MODE] == INTRO and not cartridge.endless(bytes(ram))


def test_the_same_seed_and_inputs_replay_the_same_run() -> None:
    ram = endless_run(TITLE_WAIT)
    press(ram, "", ram[MODE_TIMER])
    presses = deliver_next(ram, CROSSING_LIMIT)
    assert presses is not None
    copies = [endless_run(TITLE_WAIT) for _ in range(2)]
    for copy in copies:
        press(copy, "", copy[MODE_TIMER])
        for names in presses:
            press(copy, names, 1)

    assert copies[0] == copies[1] == ram


def test_different_waits_give_different_seeds_and_streets() -> None:
    seeds = {word(endless_run(wait), RUN_SEED) for wait in range(TITLE_WAIT, TITLE_WAIT + DIFFERENT_WAITS)}
    streets = {generated(seed, number) for seed in seeds for number in (CAPPED_FROM // 2, CAPPED_FROM)}

    assert len(seeds) == DIFFERENT_WAITS
    assert len(streets) >= DIFFERENT_WAITS


def test_every_generated_street_is_fair() -> None:
    checked = 0
    for seed in SEEDS:
        for number in LEVELS:
            assert fair(generated(seed, number)), (seed, number)
            checked += 1

    assert checked >= 300


def test_generated_streets_are_crossed_through_the_real_step() -> None:
    for seed in FLOWN_SEEDS:
        for number in FLOWN_LEVELS:
            ram = endless_at(seed, number)
            presses = deliver_next(ram, CROSSING_LIMIT)

            assert presses is not None, (seed, number)
            press(ram, "", ram[MODE_TIMER] + 1)
            assert word(ram, CLEARED) == number + 1 and ram[MODE] == PLAY, (seed, number)


def test_the_ramp_reaches_its_cap() -> None:
    easy, hard, beyond = road_traffic(0), road_traffic(CAPPED_FROM), road_traffic(CAPPED_FROM + 40)

    assert easy.speeds < hard.speeds and easy.gaps > hard.gaps and len(easy.units) < len(hard.units)
    assert hard == beyond and canal_traffic(CAPPED_FROM) == canal_traffic(CAPPED_FROM + 40)


def test_a_delivery_scrolls_on_to_the_next_generated_street() -> None:
    ram = endless_run(TITLE_WAIT)
    seed = word(ram, RUN_SEED)
    press(ram, "", ram[MODE_TIMER])
    assert deliver_next(ram, CROSSING_LIMIT) is not None
    door = girl_px(ram)
    assert ram[GIRL_ROW] == NORTH_QUAY
    press(ram, "", ram[MODE_TIMER] + 1)

    assert ram[MODE] == PLAY and cartridge.endless(bytes(ram)) and cartridge.level(bytes(ram)) == 1
    assert current_district(ram) == generated(seed, 1) and not cartridge.won(bytes(ram))
    assert (girl_px(ram), ram[GIRL_ROW]) == (door, SOUTH_QUAY)


def test_the_last_life_ends_the_run_and_start_returns_to_the_title() -> None:
    ram = endless_run(TITLE_WAIT)
    ram[LIVES] = 1
    sink(ram)
    press(ram, "", ram[MODE_TIMER])

    over = bytes(ram)
    assert ram[MODE] == OVER and cartridge.endless(over) and not cartridge.won(over)
    assert cartridge.level(over) == word(ram, CLEARED)
    tap(ram, "START")
    assert ram[MODE] == OVER
    press(ram, "", ram[MODE_TIMER])
    tap(ram, "START")
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1 and not cartridge.endless(bytes(ram))
