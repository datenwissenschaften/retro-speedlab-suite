from retrospeedlab.games.hailward.beam import aim
from retrospeedlab.games.hailward.boats import boat_base
from retrospeedlab.games.hailward.codes import CHIP, HAIL, INTRO, LOST, PLAY, SHARD, SMACK
from retrospeedlab.games.hailward.crown import exposed, heart_spot
from retrospeedlab.games.hailward.floes import floe_base, floe_spot
from retrospeedlab.games.hailward.hail import active_hail, drop_hail
from retrospeedlab.games.hailward.layout import (
    AIM,
    BOAT_HULL,
    BOAT_KIND,
    BOAT_LANE,
    BOAT_X,
    CHARGE,
    FLOE_HP,
    FLOE_LANE,
    FLOE_X,
    FLOES_LEFT,
    HAIL_HP,
    HAIL_KIND,
    HEART,
    HOME,
    ICICLE_HEALTH,
    LAUNCH_TIMER,
    LIGHT_MASK,
    MODE,
    RETRIES,
    SPAWN_TIMER,
    WAVE,
)
from retrospeedlab.games.hailward.stage import lights
from retrospeedlab.games.hailward.tuning import (
    AIM_MAX,
    AIM_MIN,
    CHARGE_FULL,
    ENTRY_X,
    HEART_HP,
    HOME_X,
    ICICLES,
    LANES,
    LANTERN_X,
    LANTERN_Y,
    LIGHTS_FULL,
    LOST_FRAMES,
    MAST_HEIGHT,
    SUBPIXELS,
    TURN,
)
from retrospeedlab.games.hailward.village import ALL_LIT
from retrospeedlab.games.shared.ram import set_word, word
from tests.games.hailward.helpers import playing, press
from tests.games.hailward.pilot import angle_to

QUIET = 255
CROWN_WAVE = 6
FLOE_WAVE = 4
UPWARD = -TURN // 4
OPEN_SKY = (LANTERN_X, LANTERN_Y - 50)


def calm(wave: int) -> bytearray:
    ram = playing(wave)
    ram[SPAWN_TIMER], ram[LAUNCH_TIMER] = QUIET, QUIET
    return ram


def point(ram: bytearray, angle: int) -> None:
    set_word(ram, AIM, angle & 0xFFFF)


def stones(ram: bytearray, kind: int) -> list[int]:
    return [base for base in active_hail(ram) if ram[base + HAIL_KIND] == kind]


def sail(ram: bytearray, x: int) -> int:
    base = boat_base(0)
    ram[base + BOAT_KIND], ram[base + BOAT_LANE], ram[base + BOAT_HULL] = SMACK, 1, 2
    set_word(ram, base + BOAT_X, x * SUBPIXELS)
    return base


def test_up_and_down_swing_the_beam_within_its_arc() -> None:
    ram = calm(0)
    start = aim(ram)
    press(ram, "UP", 10)
    assert aim(ram) < start
    press(ram, "UP", 200)
    assert aim(ram) == AIM_MIN
    press(ram, "DOWN", 300)
    assert aim(ram) == AIM_MAX


def test_the_beam_melts_hail_and_focus_melts_it_faster() -> None:
    wide, focused = calm(0), calm(0)
    for ram, hold in ((wide, ""), (focused, "A")):
        point(ram, UPWARD)
        drop_hail(ram, HAIL, OPEN_SKY, (0, 0))
        press(ram, hold, 6)
    assert stones(wide, HAIL) and wide[stones(wide, HAIL)[0] + HAIL_HP] > 0
    assert not stones(focused, HAIL) and focused[CHARGE] == 1


def test_a_shattered_shard_splits_into_chips() -> None:
    ram = calm(0)
    point(ram, UPWARD)
    drop_hail(ram, SHARD, OPEN_SKY, (0, 0))
    press(ram, "A", 20)

    assert not stones(ram, SHARD) and len(stones(ram, CHIP)) <= 2


def test_hail_on_the_village_puts_out_a_window() -> None:
    ram = calm(0)
    point(ram, AIM_MAX)
    drop_hail(ram, HAIL, (10, 150), (0, 16))
    press(ram, "", 30)

    assert lights(ram) == LIGHTS_FULL - 1 and not ram[LIGHT_MASK] & 1


def test_a_boat_sails_fast_only_in_the_light() -> None:
    dark, lit = calm(0), calm(0)
    point(dark, UPWARD)
    for ram in (dark, lit):
        sail(ram, 220)
    point(lit, angle_to(220, LANES[1] - MAST_HEIGHT))
    press(dark, "", 30)
    press(lit, "", 30)

    assert word(lit, boat_base(0) + BOAT_X) < word(dark, boat_base(0) + BOAT_X) < 220 * SUBPIXELS


def test_a_boat_that_reaches_the_quay_is_home() -> None:
    ram = calm(0)
    sail(ram, HOME_X + 6)
    press(ram, "", 40)

    assert ram[HOME] == 1 and not ram[boat_base(0) + BOAT_KIND]


def test_hail_that_hits_a_boat_cracks_its_hull() -> None:
    ram = calm(0)
    point(ram, UPWARD)
    base = sail(ram, 200)
    drop_hail(ram, HAIL, (200, LANES[1] - 30), (0, 16))
    press(ram, "", 30)

    assert ram[base + BOAT_HULL] == 1


def test_a_full_meter_flashes_the_hail_out_of_the_sky() -> None:
    ram = calm(0)
    point(ram, UPWARD)
    ram[CHARGE] = CHARGE_FULL
    for offset in (-20, 0, 20):
        drop_hail(ram, HAIL, (LANTERN_X + offset, LANTERN_Y - 60), (0, 0))
    press(ram, "B", 1)

    assert not stones(ram, HAIL) and ram[CHARGE] == 0


def test_drift_ice_stops_a_boat_until_it_melts() -> None:
    ram = calm(FLOE_WAVE)
    floe = floe_base(0)
    ram[FLOES_LEFT], ram[floe + FLOE_LANE] = 0, 2
    set_word(ram, floe + FLOE_X, 170 * SUBPIXELS)
    set_word(ram, floe + FLOE_HP, 40)
    base = sail(ram, 200)
    point(ram, UPWARD)
    press(ram, "", 400)
    blocked = word(ram, base + BOAT_X)
    assert blocked > 170 * SUBPIXELS

    point(ram, angle_to(*floe_spot(ram, floe)))
    press(ram, "A", 60)
    assert not ram[floe + FLOE_LANE] and word(ram, base + BOAT_X) < blocked


def test_the_crown_shields_its_heart_until_every_icicle_melts() -> None:
    ram = calm(CROWN_WAVE)
    point(ram, angle_to(*heart_spot(ram)))
    press(ram, "A", 30)
    assert word(ram, HEART) == HEART_HP

    ram[ICICLE_HEALTH : ICICLE_HEALTH + ICICLES] = bytes(ICICLES)
    point(ram, angle_to(*heart_spot(ram)))
    press(ram, "A", 10)
    assert exposed(ram) and word(ram, HEART) < HEART_HP


def test_a_dark_village_starts_the_night_again() -> None:
    ram = calm(1)
    ram[LIGHT_MASK] = 0
    press(ram, "", 1)
    assert ram[MODE] == LOST
    press(ram, "", LOST_FRAMES)

    assert ram[MODE] == INTRO and ram[WAVE] == 1 and ram[RETRIES] == 1 and ram[LIGHT_MASK] == ALL_LIT


def test_a_new_boat_waits_at_the_horizon() -> None:
    ram = playing(0)
    while ram[MODE] == PLAY and not ram[boat_base(0) + BOAT_KIND]:
        press(ram, "", 1)

    assert ENTRY_X - 1 <= word(ram, boat_base(0) + BOAT_X) // SUBPIXELS <= ENTRY_X
