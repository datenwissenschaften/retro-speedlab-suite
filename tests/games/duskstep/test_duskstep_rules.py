from retrospeedlab.games.duskstep import cartridge
from retrospeedlab.games.duskstep.campaign import CAMPAIGN, FINALE_ROUTE, TOWER_COLUMNS
from retrospeedlab.games.duskstep.codes import CLEAR, DROP, FELL, FINALE, INTRO, LOST, MIDNIGHT, NOON, PLAY, SPIKED
from retrospeedlab.games.duskstep.fox import fox_px, fox_py, layer, place_fox, speed
from retrospeedlab.games.duskstep.layout import (
    BLOCKED_TIMER,
    CHECKPOINT_SEGMENT,
    COMBO,
    DEATH,
    JUMPS,
    LAYER,
    LIVES,
    MAGPIE_LAYER,
    MAGPIE_X,
    MODE,
    MODE_TIMER,
    ROUTE,
    STUMBLES,
    STUMBLING,
)
from retrospeedlab.games.duskstep.magpie import magpie_px, perch
from retrospeedlab.games.duskstep.stage import route_end
from retrospeedlab.games.duskstep.street import pattern
from retrospeedlab.games.duskstep.transitions import begin_route
from retrospeedlab.games.duskstep.tuning import (
    BASE_SPEED,
    CHECKPOINT_EVERY,
    COMBO_STEP,
    COUNT_LIMIT,
    DECAY_FRAMES,
    DROP_FRAMES,
    FIRST_LIVES,
    FOX_WIDTH,
    LOST_FRAMES,
    MOST_COMBO,
    RAIL_BOOST,
    SEGMENT_WIDTH,
    SPAWN_OFFSET,
    STANDING_Y,
    STUMBLE_FRAMES,
    SUBPIXELS,
    SWAP_FRAMES,
    TILE,
)
from retrospeedlab.games.shared.ram import set_triple, set_word, word
from tests.games.duskstep.helpers import playing, press

RUN_FRAMES = 20
SETTLE_FRAMES = 60
FALL_FRAMES = 90
LEAD = 2 * TILE


def street(route: int, band: int) -> str:
    return "".join(pattern(each.layers[band]) for each in CAMPAIGN[route].segments)


def first(route: int, band: int, code: str) -> int:
    return street(route, band).index(code) * TILE


def standing(ram: bytearray, x: int, band: int, combo: int) -> None:
    place_fox(ram, x, band)
    ram[COMBO] = combo


def on_route(route: int) -> bytearray:
    ram = playing()
    ram[ROUTE] = route
    begin_route(ram)
    press(ram, "", ram[MODE_TIMER] + 1)
    return ram


def apex(ram: bytearray, holding: str) -> int:
    press(ram, "A", 1)
    highest = fox_py(ram)
    for _ in range(SETTLE_FRAMES):
        press(ram, holding, 1)
        highest = min(highest, fox_py(ram))
    return STANDING_Y - highest


def until_lost(ram: bytearray) -> None:
    for _ in range(FALL_FRAMES):
        if ram[MODE] == LOST:
            return
        press(ram, "", 1)
    raise AssertionError("She never fell")


def test_she_runs_on_her_own_at_the_base_pace() -> None:
    ram = playing()
    start = fox_px(ram) * SUBPIXELS
    press(ram, "", RUN_FRAMES)
    assert ram[MODE] == PLAY and fox_px(ram) == (start + RUN_FRAMES * BASE_SPEED) // SUBPIXELS


def test_holding_a_jumps_higher_than_a_tap() -> None:
    held, tapped = playing(), playing()
    assert apex(held, "A") > apex(tapped, "") + TILE


def test_a_clean_landing_raises_the_pace_and_standing_still_lowers_it() -> None:
    ram = playing()
    press(ram, "A", 1)
    press(ram, "", SETTLE_FRAMES)
    assert ram[COMBO] == 0
    ram = playing()
    press(ram, "A", 1)
    press(ram, "", RUN_FRAMES)
    assert ram[COMBO] == 1 and speed(ram) == BASE_SPEED + COMBO_STEP
    press(ram, "", DECAY_FRAMES)
    assert ram[COMBO] == 0


def test_a_hop_under_an_awning_gains_no_pace() -> None:
    ram = playing()
    standing(ram, first(0, NOON, "n") + TILE, NOON, 3)
    press(ram, "A", 1)
    press(ram, "", 4)
    assert ram[COMBO] == 3 and fox_py(ram) == STANDING_Y


def test_a_rail_speeds_her_up_and_holds_the_pace() -> None:
    ram = playing()
    standing(ram, first(0, MIDNIGHT, ">"), MIDNIGHT, 3)
    assert speed(ram) == BASE_SPEED + 3 * COMBO_STEP + RAIL_BOOST
    press(ram, "", 2 * DECAY_FRAMES)
    assert ram[COMBO] == 3


def test_running_into_a_wall_stumbles_and_resets_the_pace() -> None:
    ram = playing()
    wall = first(0, NOON, "4")
    standing(ram, wall - LEAD, NOON, MOST_COMBO)
    press(ram, "", RUN_FRAMES)
    assert fox_px(ram) == wall - FOX_WIDTH and ram[COMBO] == 0 and ram[STUMBLING]
    assert word(ram, STUMBLES) == 1
    press(ram, "", STUMBLE_FRAMES)
    assert fox_px(ram) == wall - FOX_WIDTH


def test_a_step_takes_her_to_the_same_spot_of_the_other_street_after_a_short_wait() -> None:
    ram = playing()
    x = fox_px(ram)
    press(ram, "B", 1)
    assert layer(ram) == MIDNIGHT and fox_px(ram) >= x
    press(ram, "", 1)
    press(ram, "B", 1)
    assert layer(ram) == MIDNIGHT
    press(ram, "", SWAP_FRAMES)
    press(ram, "B", 1)
    assert layer(ram) == NOON


def test_a_step_into_a_wall_of_the_other_street_is_refused() -> None:
    ram = playing()
    wall = first(0, NOON, "4")
    standing(ram, wall + 2, MIDNIGHT, 0)
    press(ram, "B", 1)
    assert layer(ram) == MIDNIGHT and ram[BLOCKED_TIMER]


def test_a_pit_drops_her_and_costs_a_life() -> None:
    ram = playing()
    standing(ram, first(0, NOON, "."), NOON, 0)
    until_lost(ram)
    assert ram[DEATH] == FELL and ram[LIVES] == FIRST_LIVES - 1


def test_spikes_snag_her() -> None:
    ram = on_route(1)
    standing(ram, first(1, MIDNIGHT, "^") - FOX_WIDTH, MIDNIGHT, 0)
    press(ram, "", RUN_FRAMES)
    assert ram[MODE] == LOST and ram[DEATH] == SPIKED


def test_a_mishap_respawns_her_at_the_last_checkpoint_at_the_base_pace() -> None:
    ram = playing()
    checkpoint = CHECKPOINT_EVERY * SEGMENT_WIDTH
    standing(ram, checkpoint - TILE, NOON, MOST_COMBO)
    press(ram, "", RUN_FRAMES)
    assert ram[CHECKPOINT_SEGMENT] == CHECKPOINT_EVERY
    standing(ram, first(0, NOON, "."), NOON, MOST_COMBO)
    until_lost(ram)
    press(ram, "", LOST_FRAMES)
    assert ram[MODE] == PLAY and fox_px(ram) == checkpoint + SPAWN_OFFSET and ram[COMBO] == 0
    assert layer(ram) == NOON


def test_the_last_life_drops_the_parcel_and_restarts_the_route() -> None:
    ram = playing()
    ram[LIVES] = 1
    set_triple(ram, CHECKPOINT_SEGMENT, CHECKPOINT_EVERY)
    standing(ram, first(0, NOON, "."), NOON, 0)
    until_lost(ram)
    press(ram, "", LOST_FRAMES)
    assert ram[MODE] == DROP
    press(ram, "", DROP_FRAMES)
    assert ram[MODE] == INTRO and ram[LIVES] == FIRST_LIVES and ram[ROUTE] == 0
    assert fox_px(ram) == SPAWN_OFFSET and not ram[CHECKPOINT_SEGMENT]


def test_the_postbox_clears_the_route_and_gives_a_life() -> None:
    ram = playing()
    standing(ram, route_end(ram) - TILE, NOON, 0)
    press(ram, "", RUN_FRAMES)
    assert ram[MODE] == CLEAR
    press(ram, "", ram[MODE_TIMER] + 1)
    assert ram[ROUTE] == 1 and ram[LIVES] == FIRST_LIVES + 1 and ram[MODE] == INTRO


def test_the_magpie_flies_on_and_waits_at_the_clocktower() -> None:
    ram = on_route(FINALE_ROUTE)
    ahead = magpie_px(ram) - fox_px(ram)
    press(ram, "", RUN_FRAMES)
    assert magpie_px(ram) - fox_px(ram) > ahead
    set_triple(ram, MAGPIE_X, (perch(ram) - TILE) * SUBPIXELS)
    standing(ram, SPAWN_OFFSET, NOON, 0)
    press(ram, "", RUN_FRAMES)
    assert magpie_px(ram) == perch(ram)


def test_the_magpie_is_caught_only_in_its_own_street() -> None:
    ram = on_route(FINALE_ROUTE)
    perched = CAMPAIGN[FINALE_ROUTE].magpie[-1]
    set_triple(ram, MAGPIE_X, perch(ram) * SUBPIXELS)
    ram[MAGPIE_LAYER] = perched
    tower = route_end(ram) - TOWER_COLUMNS * TILE
    standing(ram, tower - FOX_WIDTH - TILE, 1 - perched, 0)
    press(ram, "", SETTLE_FRAMES)
    assert ram[MODE] == PLAY and fox_px(ram) == tower - FOX_WIDTH
    press(ram, "B", 1)
    assert ram[MODE] == FINALE and cartridge.won(bytes(ram)) and ram[LAYER] == perched


def test_counters_hold_at_their_limit() -> None:
    ram = playing()
    set_word(ram, JUMPS, COUNT_LIMIT)
    press(ram, "A", 1)
    assert word(ram, JUMPS) == COUNT_LIMIT


def test_every_route_but_the_finale_ends_at_its_postbox() -> None:
    for number, route in enumerate(CAMPAIGN[:FINALE_ROUTE]):
        ram = on_route(number)
        assert route_end(ram) == len(route.segments) * SEGMENT_WIDTH
