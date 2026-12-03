from collections.abc import Callable

from retrospeedlab.games.embercairn import cartridge
from retrospeedlab.games.embercairn.codes import INTRO, OVER, PLAY, TITLE, WIN
from retrospeedlab.games.embercairn.endless_run import quotas_banked
from retrospeedlab.games.embercairn.endless_waves import CAPPED_FROM, HEARTH, endless_plan
from retrospeedlab.games.embercairn.flow import CAMPAIGN_SEED
from retrospeedlab.games.embercairn.foes import SPEED
from retrospeedlab.games.embercairn.harm import hero_point, hurt
from retrospeedlab.games.embercairn.layout import (
    BANKED,
    CARRIED,
    ENDLESS_SEED,
    FOE_SLOTS,
    HERO_X,
    MAX_WARMTH,
    MODE,
    MODE_TIMER,
    PREVIOUS_BUTTONS,
    RNG,
    UNLOCKED,
    WARMTH,
)
from retrospeedlab.games.embercairn.motion import put
from retrospeedlab.games.embercairn.plans import NightPlan
from retrospeedlab.games.embercairn.stage import night_plan
from retrospeedlab.games.embercairn.tuning import (
    ARENA_HEIGHT,
    ARENA_WIDTH,
    OVER_RETURN_FRAMES,
    START_WARMTH,
    WALK_SPEED,
)
from retrospeedlab.games.shared.ram import Memory, word
from tests.games.embercairn.helpers import FULL_RUN, full_run, powered_on, press, replay, until
from tests.games.embercairn.pilot import Pilot

SEEDS = (0x0000, 0x0001, 0x1D2B, 0x2F00, 0x4242, 0x5A5A, 0x7FFF, 0x8001, 0xA5A5, 0xBEA7, 0xC0DE, 0xFFFF)
LEVEL_NUMBERS = range(CAPPED_FROM + 14)
TITLE_WAIT = 30
WATCHED_FRAMES = 1800
QUOTA_LIMIT = 6000
PILOT_SEEDS = (0x1D2B, 0xC0DE)
PILOT_QUOTAS = 4
WIN_LIMIT = 2000
DEN_MARGIN = 12
DEN_DISTANCE = 80
FASTEST_SPAWN = 30
BUSIEST_QUOTA = 40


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


def first_won(frames: tuple[bytes, ...]) -> int:
    return next(index for index, ram in enumerate(frames) if cartridge.won(ram))


def fairness_problems(plan: NightPlan) -> list[str]:
    problems: list[str] = []
    for x, y in plan.dens:
        if not (DEN_MARGIN <= x <= ARENA_WIDTH - DEN_MARGIN and DEN_MARGIN <= y <= ARENA_HEIGHT - DEN_MARGIN):
            problems.append(f"den {(x, y)} outside the arena")
        if abs(x - HEARTH[0]) + abs(y - HEARTH[1]) < DEN_DISTANCE:
            problems.append(f"den {(x, y)} too close to the hearth")
    if max(SPEED.values()) + plan.waves.haste >= WALK_SPEED:
        problems.append("foes outrun the keeper")
    if not 0 < plan.waves.cap <= FOE_SLOTS or plan.waves.every < FASTEST_SPAWN:
        problems.append("too many foes")
    if not 0 < plan.quota <= BUSIEST_QUOTA or plan.boss is not None or plan.hearth != HEARTH:
        problems.append("an unfair quota")
    return problems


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
    assert cartridge.level(bytes(ram)) == 0 and ram[MODE] == INTRO and ram[MAX_WARMTH] == START_WARMTH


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
    presses = fly(ram, lambda now: cartridge.level(bytes(now)) == 1, QUOTA_LIMIT)
    first, second = recorded(endless_run(TITLE_WAIT), presses), recorded(endless_run(TITLE_WAIT), presses)

    assert first == second
    assert first[-1] == bytes(ram)


def test_different_seeds_give_different_waves() -> None:
    seeds = {word(endless_run(wait), ENDLESS_SEED) for wait in range(TITLE_WAIT, TITLE_WAIT + 10)}
    layouts = {(endless_plan(seed, number).dens, endless_plan(seed, 0).scenery) for seed in seeds for number in (0, 9)}

    assert len(seeds) == 10
    assert len(layouts) >= 15


def test_every_generated_quota_is_fair() -> None:
    checked = 0
    for seed in SEEDS:
        for number in LEVEL_NUMBERS:
            assert fairness_problems(endless_plan(seed, number)) == [], (seed, number)
            checked += 1

    assert checked >= 300


def test_the_pilot_banks_generated_quotas_through_the_real_step() -> None:
    for seed in PILOT_SEEDS:
        ram = endless_run(TITLE_WAIT)
        ram[ENDLESS_SEED], ram[ENDLESS_SEED + 1] = seed & 0xFF, seed >> 8
        fly(ram, lambda now: quotas_banked(now) >= PILOT_QUOTAS, QUOTA_LIMIT * PILOT_QUOTAS)

        assert cartridge.endless(bytes(ram)) and ram[MODE] != OVER


def test_the_ramp_grows_to_its_cap() -> None:
    easy, hard, beyond = (endless_plan(SEEDS[2], number) for number in (0, CAPPED_FROM, CAPPED_FROM + 40))

    assert easy.quota < hard.quota == beyond.quota
    assert easy.waves.every > hard.waves.every == beyond.waves.every
    assert easy.waves.cap < hard.waves.cap == beyond.waves.cap
    assert len(easy.dens) <= len(hard.dens)


def test_banking_a_quota_starts_the_next_with_a_warmth_back() -> None:
    ram = endless_run(TITLE_WAIT)
    until(ram, "", lambda now: now[MODE] == PLAY, QUOTA_LIMIT)
    seed, plan = word(ram, ENDLESS_SEED), night_plan(ram)
    ram[WARMTH], ram[CARRIED] = 2, plan.quota
    put(ram, HERO_X, *plan.hearth)
    press(ram, "", 1)

    assert cartridge.level(bytes(ram)) == 1 and cartridge.endless(bytes(ram)) and not cartridge.won(bytes(ram))
    assert ram[WARMTH] == 4 and word(ram, BANKED) == 0
    assert night_plan(ram) is endless_plan(seed, 1)


def test_one_snuff_ends_the_run_and_start_returns_to_the_title() -> None:
    ram = endless_run(TITLE_WAIT)
    until(ram, "", lambda now: now[MODE] == PLAY, QUOTA_LIMIT)
    ram[WARMTH] = 1
    x, y = hero_point(ram)
    hurt(ram, x + 4, y)
    until(ram, "", lambda now: now[MODE] == OVER, QUOTA_LIMIT)

    over = bytes(ram)
    assert cartridge.endless(over) and not cartridge.won(over) and cartridge.level(over) == 0
    press(ram, "START", 1)
    assert ram[MODE] == OVER
    press(ram, "", OVER_RETURN_FRAMES)
    press(ram, "START", 1)
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1 and not cartridge.endless(bytes(ram))
