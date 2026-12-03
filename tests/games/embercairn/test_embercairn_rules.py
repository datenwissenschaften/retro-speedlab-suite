import time

from retrospeedlab.games.embercairn import cartridge
from retrospeedlab.games.embercairn.boss import boss_alive
from retrospeedlab.games.embercairn.codes import (
    DROWSE,
    HEART,
    INTRO,
    KINDLE,
    LURCHER,
    PICK,
    PLAY,
    SMUDGE,
    SNUFF,
    UPGRADE_KINDS,
    WIN,
)
from retrospeedlab.games.embercairn.embers import drop, ember_bases
from retrospeedlab.games.embercairn.foes import living, spawn_foe
from retrospeedlab.games.embercairn.harm import hero_point, hurt
from retrospeedlab.games.embercairn.layout import (
    BANKED,
    BOSS_HP,
    CAIRN_FUEL,
    CARRIED,
    CURSOR,
    FOE_SLOTS,
    HERO_X,
    INVULNERABLE,
    KILLS,
    MAX_WARMTH,
    MODE,
    NIGHT,
    OPTIONS,
    PENDING,
    TIMER,
    UPGRADES,
    WARMTH,
)
from retrospeedlab.games.embercairn.motion import put
from retrospeedlab.games.embercairn.nights import LAST_NIGHT, NIGHTS
from retrospeedlab.games.embercairn.ring import flame_count, lit
from retrospeedlab.games.embercairn.tuning import CAIRN_COST, START_WARMTH
from retrospeedlab.games.shared.ram import set_word, triple, word
from tests.games.embercairn.helpers import full_run, on_night, playing, press, until

RING_SPOT = (60, 60)
FOE_SPOT = (60, 30)
FAR_SPOT = (200, 180)
LOAD_FRAMES = 300
FRAME_BUDGET = 0.002
BURN_LIMIT = 400


def lit_cairn(spot: tuple[int, int]) -> bytearray:
    ram = playing()
    put(ram, HERO_X, *spot)
    press(ram, "A", 1)
    press(ram, "", 1)
    return ram


def test_the_first_cairn_is_free_and_moving_a_burning_one_costs_embers() -> None:
    ram = lit_cairn(RING_SPOT)
    assert lit(ram) and ram[CARRIED] == 0

    fuel = word(ram, CAIRN_FUEL)
    press(ram, "A", 1)
    assert word(ram, CAIRN_FUEL) < fuel

    ram[CARRIED] = CAIRN_COST + 1
    press(ram, "", 1)
    press(ram, "A", 1)
    assert ram[CARRIED] == 1 and word(ram, CAIRN_FUEL) > fuel - 2


def test_a_cold_cairn_relights_for_free() -> None:
    ram = lit_cairn(RING_SPOT)
    set_word(ram, CAIRN_FUEL, 1)
    press(ram, "", 1)
    assert not lit(ram)

    press(ram, "A", 1)
    assert lit(ram) and ram[CARRIED] == 0


def test_the_flames_burn_a_foe_that_crosses_the_ring_and_it_drops_an_ember() -> None:
    ram = lit_cairn(RING_SPOT)
    put(ram, HERO_X, *FAR_SPOT)
    spawn_foe(ram, SMUDGE, *FOE_SPOT)
    ram[INVULNERABLE] = 255
    until(ram, "", lambda now: word(now, KILLS) == 1, BURN_LIMIT)

    assert living(ram) == 0
    assert any(ram[base] for base in ember_bases())


def test_embers_are_carried_home_and_banked_with_a_warmth_back() -> None:
    ram = playing()
    x, y = NIGHTS[0].hearth
    put(ram, HERO_X, x + 40, y)
    drop(ram, x + 40, y, 3)
    press(ram, "", 1)
    assert ram[CARRIED] == 3

    ram[WARMTH] = 2
    put(ram, HERO_X, x, y)
    press(ram, "", 1)
    assert ram[CARRIED] == 0 and word(ram, BANKED) == 3 and ram[WARMTH] == 3


def test_banking_the_quota_calls_the_night_boss() -> None:
    plan = NIGHTS[0]
    ram = playing()
    ram[CARRIED] = plan.quota
    put(ram, HERO_X, *plan.hearth)
    press(ram, "", 1)

    assert plan.boss is not None
    assert boss_alive(ram) and ram[BOSS_HP] == plan.boss.health


def test_a_hit_spills_half_the_carried_embers() -> None:
    ram = playing()
    ram[CARRIED] = 7
    x, y = hero_point(ram)
    hurt(ram, x + 4, y)

    assert ram[CARRIED] == 3 and ram[WARMTH] == START_WARMTH - 1


def test_a_snuffed_keeper_restarts_the_night_with_the_upgrades_she_brought() -> None:
    ram = playing()
    ram[UPGRADES + KINDLE] = 2
    ram[WARMTH] = 1
    x, y = hero_point(ram)
    hurt(ram, x + 4, y)
    assert ram[MODE] == SNUFF

    until(ram, "", lambda now: now[MODE] == PLAY, LOAD_FRAMES)
    assert ram[UPGRADES + KINDLE] == 0 and ram[WARMTH] == START_WARMTH and ram[NIGHT] == 0


def test_a_level_up_offers_three_picks_while_the_clock_runs() -> None:
    ram = playing()
    ram[CARRIED] = 6
    put(ram, HERO_X, *NIGHTS[0].hearth)
    press(ram, "", 1)
    assert ram[MODE] == PICK and ram[PENDING] == 1
    assert len({ram[OPTIONS + index] for index in range(3)}) == 3

    clock = triple(ram, TIMER)
    press(ram, "DOWN", 1)
    assert ram[CURSOR] == 1 and triple(ram, TIMER) == clock + 1

    chosen = ram[OPTIONS + 1]
    before = ram[UPGRADES + chosen]
    press(ram, "A", 1)
    assert chosen < UPGRADE_KINDS and ram[MODE] == PLAY and ram[UPGRADES + chosen] == before + 1


def test_kindle_adds_a_flame_and_warm_heart_adds_warmth() -> None:
    ram = playing()
    ram[UPGRADES + KINDLE] = 3
    assert flame_count(ram) == 5

    ram[OPTIONS], ram[PENDING], ram[MODE] = HEART, 1, PICK
    press(ram, "A", 1)
    assert ram[MAX_WARMTH] == START_WARMTH + 1 == ram[WARMTH]


def test_the_ash_tide_rises_at_once() -> None:
    ram = on_night(LAST_NIGHT)

    assert boss_alive(ram) and word(ram, BANKED) == 0


def test_burning_the_ash_tide_wins_the_run() -> None:
    frames = full_run()
    first = next(index for index, frame in enumerate(frames) if cartridge.won(frame))

    assert frames[first][NIGHT] == LAST_NIGHT and frames[first - 1][MODE] == PLAY


def test_the_full_run_clears_every_night_in_order() -> None:
    nights = [frame[NIGHT] for frame in full_run() if frame[MODE] == INTRO]

    assert sorted(set(nights)) == list(range(len(NIGHTS)))
    assert nights == sorted(nights)


def test_foes_stay_capped_and_a_full_arena_steps_fast() -> None:
    ram = on_night(5)
    press(ram, "A", 1)
    kinds = (SMUDGE, LURCHER, DROWSE)
    for slot in range(FOE_SLOTS + 5):
        spawn_foe(ram, kinds[slot % len(kinds)], 20 + slot * 5, 20 + slot * 4)
    assert living(ram) == FOE_SLOTS

    started = time.perf_counter()
    for _ in range(LOAD_FRAMES):
        ram[INVULNERABLE], ram[MODE] = 255, PLAY
        press(ram, "RIGHT", 1)
    assert (time.perf_counter() - started) / LOAD_FRAMES < FRAME_BUDGET
    assert living(ram) <= FOE_SLOTS


def test_the_win_screen_follows_the_last_boss() -> None:
    ram = bytearray(full_run()[-1])
    until(ram, "", lambda now: now[MODE] == WIN, LOAD_FRAMES)

    assert cartridge.won(bytes(ram)) and cartridge.level(bytes(ram)) == LAST_NIGHT
