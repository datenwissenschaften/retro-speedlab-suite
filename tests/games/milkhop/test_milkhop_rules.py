from retrospeedlab.games.milkhop import cartridge
from retrospeedlab.games.milkhop.codes import (
    CANAL,
    DRIFTED,
    FINALE,
    INTRO,
    LOST,
    PLAY,
    ROAD,
    SPILL,
    SPLASHED,
    SQUASHED,
    WET,
)
from retrospeedlab.games.milkhop.districts import CAMPAIGN, FINALE_DISTRICT
from retrospeedlab.games.milkhop.girl import girl_px, place_girl
from retrospeedlab.games.milkhop.layout import (
    AIR_FRAMES,
    AIRBORNE,
    CLOCK,
    DEATH,
    DELIVERED_COUNT,
    DISTRICT,
    GIRL_ROW,
    HOP_FROM_ROW,
    HOP_FROM_X,
    HOP_TO_X,
    LIVES,
    MODE,
    MODE_TIMER,
    REVERSED,
)
from retrospeedlab.games.milkhop.stage import current_district, order_column, order_row
from retrospeedlab.games.milkhop.traffic import footing, hits, raised, velocity
from retrospeedlab.games.milkhop.transitions import begin_district
from retrospeedlab.games.milkhop.tuning import (
    FIRST_LIVES,
    HOP_FRAMES,
    LANDING_FRAMES,
    LONG_HOP_FRAMES,
    LOST_FRAMES,
    RIGHT_EDGE,
    SOUTH_QUAY,
    SPILL_FRAMES,
    START_COLUMN,
    SUBPIXELS,
    TILE,
    WINDUP_FRAMES,
)
from retrospeedlab.games.shared.ram import set_word
from tests.games.milkhop.helpers import playing, press

SCAN_FRAMES = 600
SAFETY = (-4, 0, 4)


def lane_row(kind: int) -> int:
    return next(row for row, lane in enumerate(current_district(playing()).lanes) if lane.kind == kind)


def standing_at(ram: bytearray, x: int, row: int) -> None:
    place_girl(ram, x * SUBPIXELS, row)


def dangerous(ram: bytearray, row: int, x: int) -> bool:
    district = current_district(ram)
    return hits(ram, district, row, x) if district.lanes[row].kind == ROAD else not footing(ram, district, row, x)


def spot_where(ram: bytearray, row: int, wanted: bool) -> int:
    for _ in range(SCAN_FRAMES):
        for x in range(TILE, RIGHT_EDGE, TILE):
            if all(dangerous(ram, row, x + shift) == wanted for shift in SAFETY):
                return x
        press(ram, "", 1)
    raise AssertionError(f"No spot on row {row}")


def test_a_hop_lands_one_row_on_and_waits_a_moment_before_the_next() -> None:
    ram = playing()
    press(ram, "UP", 1)
    assert ram[AIRBORNE] == HOP_FRAMES and ram[GIRL_ROW] == SOUTH_QUAY - 1
    press(ram, "", HOP_FRAMES)
    assert not ram[AIRBORNE]


def test_holding_a_direction_hops_again_after_the_landing() -> None:
    ram = playing()
    standing_at(ram, START_COLUMN * TILE, SOUTH_QUAY)
    press(ram, "RIGHT", HOP_FRAMES + LANDING_FRAMES + 1)
    assert girl_px(ram) == (START_COLUMN + 1) * TILE and ram[AIRBORNE] == HOP_FRAMES


def test_a_long_hop_winds_up_then_clears_two_rows() -> None:
    ram = playing()
    press(ram, "A+UP", 1)
    assert not ram[AIRBORNE] and ram[GIRL_ROW] == SOUTH_QUAY
    press(ram, "", WINDUP_FRAMES)
    assert ram[AIRBORNE] == LONG_HOP_FRAMES and ram[GIRL_ROW] == SOUTH_QUAY - 2
    assert ram[HOP_FROM_ROW] == SOUTH_QUAY


def test_a_hop_off_the_side_of_the_street_is_refused() -> None:
    ram = playing()
    standing_at(ram, 0, SOUTH_QUAY)
    press(ram, "LEFT", 1)
    assert not ram[AIRBORNE] and girl_px(ram) == 0


def test_standing_in_traffic_bumps_her_but_flying_over_it_does_not() -> None:
    ram = playing()
    row = lane_row(ROAD)
    x = spot_where(ram, row, True)
    flying = bytearray(ram)
    standing_at(ram, x, row)
    press(ram, "", 1)
    assert ram[MODE] == LOST and ram[DEATH] == SQUASHED and ram[LIVES] == FIRST_LIVES - 1

    standing_at(flying, x, row)
    set_word(flying, HOP_FROM_X, x * SUBPIXELS)
    set_word(flying, HOP_TO_X, x * SUBPIXELS)
    flying[HOP_FROM_ROW], flying[AIRBORNE], flying[AIR_FRAMES] = row, 3, HOP_FRAMES
    press(flying, "", 1)
    assert flying[MODE] == PLAY


def test_open_water_splashes_and_a_barge_carries_her() -> None:
    ram = playing()
    row = lane_row(CANAL)
    water = bytearray(ram)
    standing_at(water, spot_where(water, row, True), row)
    press(water, "", 1)
    assert water[MODE] == LOST and water[DEATH] == SPLASHED

    x = spot_where(ram, row, False)
    standing_at(ram, x, row)
    drift = velocity(ram, current_district(ram).lanes[row])
    press(ram, "", 4)
    assert ram[MODE] == PLAY and girl_px(ram) == x + 4 * drift // SUBPIXELS


def test_a_boat_that_carries_her_off_the_street_sweeps_her_away() -> None:
    ram = playing()
    row = lane_row(CANAL)
    lane = current_district(ram).lanes[row]
    edge = RIGHT_EDGE + 4 if velocity(ram, lane) > 0 else -4
    for _ in range(SCAN_FRAMES):
        if footing(ram, current_district(ram), row, edge):
            break
        press(ram, "", 1)
    standing_at(ram, edge, row)
    press(ram, "", 8)
    assert ram[MODE] == LOST and ram[DEATH] in (DRIFTED, SPLASHED)


def test_a_delivery_at_the_door_turns_every_lane() -> None:
    ram = playing()
    lane = current_district(ram).lanes[lane_row(CANAL)]
    before = velocity(ram, lane)
    standing_at(ram, order_column(ram) * TILE, order_row(ram))
    press(ram, "", 1)
    assert ram[DELIVERED_COUNT] == 1 and ram[REVERSED] == 1 and velocity(ram, lane) == -before
    assert order_row(ram) == SOUTH_QUAY


def test_the_wrong_door_delivers_nothing() -> None:
    ram = playing()
    standing_at(ram, (order_column(ram) + 1) % 16 * TILE, order_row(ram))
    press(ram, "", 1)
    assert ram[DELIVERED_COUNT] == 0 and not ram[REVERSED]


def test_a_raised_drawbridge_drops_her_in_the_canal() -> None:
    ram = playing()
    ram[DISTRICT] = FINALE_DISTRICT
    begin_district(ram)
    press(ram, "", ram[MODE_TIMER] + 1)
    district = current_district(ram)
    row = next(row for row, lane in enumerate(district.lanes) if lane.kind in WET and lane.down)
    lane = district.lanes[row]
    deck = lane.things[0].x
    set_word(ram, CLOCK, lane.down - 2)
    standing_at(ram, deck, row)
    press(ram, "", 1)
    assert ram[MODE] == PLAY and not raised(ram, lane)
    press(ram, "", 2)
    assert ram[MODE] == LOST and ram[DEATH] == SPLASHED


def test_the_last_life_tips_the_crate_and_restarts_the_district() -> None:
    ram = playing()
    ram[LIVES], ram[DELIVERED_COUNT] = 1, 3
    row = lane_row(CANAL)
    standing_at(ram, spot_where(ram, row, True), row)
    press(ram, "", 1)
    assert ram[MODE] == LOST and ram[LIVES] == 0
    press(ram, "", LOST_FRAMES)
    assert ram[MODE] == SPILL
    press(ram, "", SPILL_FRAMES)
    assert ram[MODE] == INTRO and ram[LIVES] == FIRST_LIVES and ram[DELIVERED_COUNT] == 0 and ram[DISTRICT] == 0
    assert girl_px(ram) == START_COLUMN * TILE and ram[GIRL_ROW] == SOUTH_QUAY


def test_a_mishap_respawns_her_at_the_last_door() -> None:
    ram = playing()
    standing_at(ram, order_column(ram) * TILE, order_row(ram))
    press(ram, "", 1)
    door = (girl_px(ram), ram[GIRL_ROW])
    row = lane_row(CANAL)
    standing_at(ram, spot_where(ram, row, True), row)
    press(ram, "", 1)
    press(ram, "", LOST_FRAMES)
    assert ram[MODE] == PLAY and (girl_px(ram), ram[GIRL_ROW]) == door


def test_the_last_bottle_of_a_district_gives_a_life_and_opens_the_next() -> None:
    ram = playing()
    quota = len(CAMPAIGN[0].orders)
    ram[DELIVERED_COUNT] = quota - 1
    standing_at(ram, order_column(ram) * TILE, order_row(ram))
    press(ram, "", 1)
    press(ram, "", ram[MODE_TIMER] + 1)
    assert ram[DISTRICT] == 1 and ram[LIVES] == FIRST_LIVES + 1 and ram[DELIVERED_COUNT] == 0


def test_the_finale_bottle_wins() -> None:
    ram = playing()
    ram[DISTRICT] = FINALE_DISTRICT
    begin_district(ram)
    press(ram, "", ram[MODE_TIMER])
    ram[DELIVERED_COUNT] = len(CAMPAIGN[FINALE_DISTRICT].orders) - 1
    standing_at(ram, order_column(ram) * TILE, order_row(ram))
    press(ram, "", 1)
    assert ram[MODE] == FINALE and cartridge.won(bytes(ram))
