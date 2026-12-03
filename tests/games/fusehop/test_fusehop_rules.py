from retrospeedlab.games.fusehop.borer import hit_borer
from retrospeedlab.games.fusehop.codes import CLEAR, CRATE, FLOOR, LIFT, LOCKED_LIFT, LOST, PIT, PLAY, SPIKES
from retrospeedlab.games.fusehop.foes import update_foes
from retrospeedlab.games.fusehop.grid import kind, set_kind
from retrospeedlab.games.fusehop.jars import jar_at, live_slots
from retrospeedlab.games.fusehop.layout import (
    AIRBORNE,
    BORER_HP,
    BORER_VENT,
    CAPACITY,
    CHAMBER,
    CHAMBER_CLOCK,
    FOE_X,
    FOE_Y,
    FOES,
    FUSE,
    HERO_X,
    HERO_Y,
    LIVES,
    MINE,
    MODE,
)
from retrospeedlab.games.fusehop.transitions import begin_mine
from retrospeedlab.games.fusehop.tuning import COLUMNS, FIRST_FUSE, SPIKE_PERIOD
from retrospeedlab.games.shared.ram import set_word
from tests.games.fusehop.helpers import arena, at_tile, press, until_play

FUSE_WAIT = FIRST_FUSE + 4
FLIGHT_WAIT = 20
WALK_LIMIT = 200
CHAIN_WAIT = 45
KICK_WAIT = 60
CRAWL_WAIT = 240

CORRIDOR = (
    "###############",
    "#S..%......o.L#",
    *("###############",) * 11,
)
PINNED = (
    "###############",
    "#S.P.........L#",
    *("###############",) * 11,
)
SPIKED = (
    "###############",
    "#S^..........L#",
    *("###############",) * 11,
)
CRAWLING = (
    "###############",
    "#S.......c...L#",
    *("###############",) * 11,
)


def tile(row: int, column: int) -> int:
    return row * COLUMNS + column


def walk_to(ram: bytearray, names: str, row: int, column: int) -> None:
    for _ in range(WALK_LIMIT):
        if at_tile(ram, row, column):
            return
        press(ram, names, 1)
    raise AssertionError(f"Holding {names} never reached row {row} column {column}")


def test_crates_and_pits_stop_a_walk() -> None:
    ram = arena(CORRIDOR)
    press(ram, "RIGHT", 120)

    assert at_tile(ram, 1, 3)
    press(ram, "UP", 20)
    assert at_tile(ram, 1, 3)


def test_a_jar_blocks_the_way_back_but_not_the_tile_she_stands_on() -> None:
    ram = arena(CORRIDOR)
    press(ram, "A", 1)
    walk_to(ram, "RIGHT", 1, 2)
    press(ram, "LEFT", 30)

    assert at_tile(ram, 1, 2) and jar_at(ram, tile(1, 1)) is not None


def test_riding_a_jar_breaks_the_crate_and_flies_through_the_breach() -> None:
    ram = arena(CORRIDOR)
    walk_to(ram, "RIGHT", 1, 3)
    press(ram, "RIGHT+A", 1)
    press(ram, "", FUSE_WAIT)

    assert kind(ram, tile(1, 4)) != CRATE and ram[AIRBORNE]
    press(ram, "", FLIGHT_WAIT)
    assert at_tile(ram, 1, 6) and ram[MODE] == PLAY


def test_a_launch_crosses_a_pit_and_lands_on_the_lift() -> None:
    ram = arena(CORRIDOR)
    set_kind(ram, tile(1, 4), FLOOR)
    walk_to(ram, "RIGHT", 1, 10)
    press(ram, "A", 1)
    press(ram, "", FUSE_WAIT + FLIGHT_WAIT)

    assert kind(ram, tile(1, 11)) == PIT and ram[MODE] == CLEAR


def test_a_launch_with_no_floor_in_reach_stays_put() -> None:
    ram = arena(("###############", "#S.oo#.......L#", *("###############",) * 11))
    walk_to(ram, "RIGHT", 1, 2)
    press(ram, "A", 1)
    press(ram, "", FUSE_WAIT + FLIGHT_WAIT)

    assert at_tile(ram, 1, 2) and not ram[AIRBORNE] and ram[MODE] == PLAY


def test_the_lift_stays_locked_until_every_pin_is_blown() -> None:
    ram = arena(PINNED)
    assert kind(ram, tile(1, 13)) == LOCKED_LIFT
    walk_to(ram, "RIGHT", 1, 2)
    press(ram, "A", 1)
    walk_to(ram, "LEFT", 1, 1)
    press(ram, "", FUSE_WAIT)

    assert kind(ram, tile(1, 3)) == FLOOR and kind(ram, tile(1, 13)) == LIFT


def test_one_blast_sets_off_a_neighbouring_jar() -> None:
    ram = arena(CORRIDOR)
    ram[CAPACITY] = 2
    walk_to(ram, "RIGHT", 1, 3)
    press(ram, "A", 1)
    walk_to(ram, "LEFT", 1, 2)
    press(ram, "A", 1)
    walk_to(ram, "LEFT", 1, 1)
    both = len(live_slots(ram))
    press(ram, "", CHAIN_WAIT)

    assert both == 2 and not live_slots(ram)


def test_the_jar_limit_holds() -> None:
    ram = arena(CORRIDOR)
    press(ram, "A", 1)
    walk_to(ram, "RIGHT", 1, 2)
    press(ram, "A", 1)

    assert len(live_slots(ram)) == 1 == ram[CAPACITY]


def test_a_kicked_jar_slides_to_the_wall_and_bursts_on_a_crawler() -> None:
    ram = arena(CRAWLING)
    walk_to(ram, "RIGHT", 1, 3)
    press(ram, "A", 1)
    walk_to(ram, "LEFT", 1, 2)
    press(ram, "RIGHT", 1)
    press(ram, "B", 1)
    for _ in range(KICK_WAIT):
        press(ram, "", 1)
        if not ram[FOES]:
            break

    assert not ram[FOES] and not live_slots(ram)


def test_a_crawler_touch_costs_a_life_but_a_flying_hero_is_safe() -> None:
    ram = arena(CRAWLING)
    lives = ram[LIVES]
    press(ram, "", CRAWL_WAIT)

    assert ram[MODE] == LOST and ram[LIVES] == lives - 1
    flying = arena(CRAWLING)
    flying[FOES + FOE_X], flying[FOES + FOE_Y] = flying[HERO_X], flying[HERO_Y]
    flying[AIRBORNE] = 1
    assert not update_foes(flying)
    flying[AIRBORNE] = 0
    assert update_foes(flying)


def test_rising_spikes_hurt_and_lowered_spikes_let_her_pass() -> None:
    ram = arena(SPIKED)
    press(ram, "RIGHT", 12)
    assert kind(ram, tile(1, 2)) == SPIKES and ram[MODE] == PLAY
    standing = arena(SPIKED)
    walk_to(standing, "RIGHT", 1, 2)
    set_word(standing, CHAMBER_CLOCK, SPIKE_PERIOD - 1)
    press(standing, "", 2)

    assert standing[MODE] == LOST


def test_the_borer_shrugs_off_blasts_until_it_vents() -> None:
    ram = until_play_at_borer()
    hp = ram[BORER_HP]
    hit_borer(ram)
    assert ram[BORER_HP] == hp
    ram[BORER_VENT] = 10
    hit_borer(ram)

    assert ram[BORER_HP] == hp - 1 and not ram[BORER_VENT]


def until_play_at_borer() -> bytearray:
    ram = arena(CORRIDOR)
    ram[MINE], ram[CHAMBER] = 5, 3
    begin_mine(ram)
    return until_play(ram)


def test_a_quick_fuse_shortens_every_jar() -> None:
    ram = arena(("###############", "#Sf..........L#", *("###############",) * 11))
    walk_to(ram, "RIGHT", 1, 2)

    assert ram[FUSE] < FIRST_FUSE and kind(ram, tile(1, 2)) == FLOOR
