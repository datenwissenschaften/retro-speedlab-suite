from retrospeedlab.games.goose_joust import cartridge
from retrospeedlab.games.goose_joust.arenas import ARENAS
from retrospeedlab.games.goose_joust.bell import TOLL_PERIOD, bell_center
from retrospeedlab.games.goose_joust.body import place, set_velocity, spot
from retrospeedlab.games.goose_joust.codes import (
    CLEAR,
    CORMORANT,
    CROWN,
    DAZED,
    DRAKE,
    FLYING,
    GLIDE,
    HATCHING,
    PLAY,
    SWIMMING,
    TUMBLE,
)
from retrospeedlab.games.goose_joust.eggs import laid
from retrospeedlab.games.goose_joust.flow import begin_arena
from retrospeedlab.games.goose_joust.forge import EMBER_BASES, FORGE_PERIOD, ember_spot
from retrospeedlab.games.goose_joust.layout import (
    BODY_GROUND,
    BOSS,
    BOSS_FLASH,
    BOSS_HP,
    BOSS_STATE,
    CLOCK,
    EGG_LIFE,
    HERO,
    HITS_TAKEN,
    INVULNERABLE,
    LIVES,
    MODE,
    RIVAL_STATE,
    SETTLED,
    SPAWN_TIMER,
    SPAWNED,
    UNSEATED,
)
from retrospeedlab.games.goose_joust.queen import QUEEN_HP
from retrospeedlab.games.goose_joust.riders import RIVAL_BASES, present
from retrospeedlab.games.goose_joust.rivals import hatch_rival
from retrospeedlab.games.goose_joust.tuning import FLOOR_TOP, SPAWN_FRAMES, START_LIVES
from retrospeedlab.games.shared.ram import set_word
from tests.games.goose_joust.helpers import in_arena, press

MILLPOND, BELFRY, CHIMNEYS, FLOODGATE, SWAN_KEEP = 0, 1, 3, 4, 5
HELD_BACK = 255
QUEEN_SPOT = (128, 100)
ON_HER_BACK = 18
SWIM_WAIT = 200


def quiet(number: int) -> bytearray:
    ram = in_arena(number)
    ram[SPAWN_TIMER], ram[INVULNERABLE] = HELD_BACK, 0
    return ram


def rider(ram: bytearray, x: int, y: int) -> int:
    base = RIVAL_BASES[0]
    hatch_rival(ram, base, DRAKE, x, y)
    ram[base + RIVAL_STATE] = FLYING
    return base


def test_a_flap_lifts_the_goose_and_it_lands_on_a_ledge() -> None:
    ram = quiet(BELFRY)
    press(ram, "", 2)
    floor = spot(ram, HERO)[1]
    press(ram, "A", 1)
    press(ram, "", 6)
    assert spot(ram, HERO)[1] < floor and not ram[HERO + BODY_GROUND]
    press(ram, "", 60)

    assert ram[HERO + BODY_GROUND] and spot(ram, HERO)[1] == FLOOR_TOP


def test_the_goose_wraps_from_one_edge_to_the_other() -> None:
    ram = quiet(BELFRY)
    place(ram, HERO, 2, FLOOR_TOP)
    press(ram, "LEFT", 20)

    assert spot(ram, HERO)[0] > 200


def test_coming_down_on_a_rider_unseats_it_and_the_egg_counts_once_gathered() -> None:
    ram = quiet(BELFRY)
    place(ram, HERO, 40, 120)
    rider(ram, 40, 128)
    press(ram, "", 1)
    assert ram[UNSEATED] == 1 and not present(ram) and len(laid(ram)) == 1
    egg = laid(ram)[0]
    for _ in range(200):
        place(ram, HERO, *spot(ram, egg))
        press(ram, "", 1)
        if not laid(ram):
            break

    assert ram[SETTLED] == 1 and not laid(ram)


def test_a_rider_above_the_goose_costs_a_life() -> None:
    ram = quiet(BELFRY)
    place(ram, HERO, 40, 128)
    rider(ram, 40, 118)
    press(ram, "", 1)

    assert ram[MODE] == TUMBLE and ram[LIVES] == START_LIVES - 1


def test_level_lances_bounce_apart() -> None:
    ram = quiet(BELFRY)
    place(ram, HERO, 32, 120)
    base = rider(ram, 40, 120)
    press(ram, "", 1)

    assert ram[MODE] == PLAY and present(ram) == [base]
    press(ram, "", 6)
    assert spot(ram, HERO)[0] < 30 and spot(ram, base)[0] > 42


def test_an_egg_left_alone_hatches_a_new_rider() -> None:
    ram = quiet(BELFRY)
    rider(ram, 40, 128)
    place(ram, HERO, 40, 120)
    press(ram, "", 1)
    place(ram, HERO, 20, FLOOR_TOP)
    set_word(ram, laid(ram)[0] + EGG_LIFE, 2)
    press(ram, "", 3)

    assert not laid(ram) and ram[present(ram)[0] + RIVAL_STATE] == HATCHING
    press(ram, "", SPAWN_FRAMES)
    assert ram[present(ram)[0] + RIVAL_STATE] == FLYING


def test_the_pond_takes_a_life() -> None:
    ram = quiet(MILLPOND)
    place(ram, HERO, 120, 196)
    set_velocity(ram, HERO, 0, 30)
    press(ram, "", 20)

    assert ram[MODE] == TUMBLE


def test_the_toll_dazes_riders_near_the_bell() -> None:
    ram = quiet(BELFRY)
    set_word(ram, CLOCK, TOLL_PERIOD - 1)
    x, y = bell_center(TOLL_PERIOD)
    base = rider(ram, x + 40, y + 20)
    place(ram, HERO, 20, FLOOR_TOP)
    press(ram, "", 1)

    assert ram[base + RIVAL_STATE] == DAZED


def test_forge_embers_burn_the_goose() -> None:
    ram = quiet(CHIMNEYS)
    set_word(ram, CLOCK, FORGE_PERIOD - 1)
    press(ram, "", 2)
    ember = ember_spot(ram, EMBER_BASES[0])
    place(ram, HERO, ember[0], ember[1] + 8)
    ram[INVULNERABLE] = 0
    press(ram, "", 1)

    assert ram[MODE] == TUMBLE


def test_a_clean_arena_gives_a_goose() -> None:
    ram = quiet(BELFRY)
    lives = ram[LIVES]
    ram[SPAWNED], ram[HITS_TAKEN] = ARENAS[BELFRY].roster, 0
    press(ram, "", 1)

    assert ram[MODE] == CLEAR and ram[LIVES] == lives + 1


def test_landing_on_the_queen_eight_times_wins_the_campaign() -> None:
    ram = in_arena(SWAN_KEEP)
    for _ in range(QUEEN_HP):
        ram[BOSS_STATE], ram[BOSS_FLASH] = GLIDE, 0
        place(ram, BOSS, QUEEN_SPOT[0], QUEEN_SPOT[1])
        place(ram, HERO, QUEEN_SPOT[0], QUEEN_SPOT[1] - ON_HER_BACK)
        ram[INVULNERABLE] = 0
        press(ram, "", 1)

    assert ram[BOSS_HP] == 0 and ram[MODE] == CROWN and cartridge.won(bytes(ram))


def test_a_cormorant_drops_into_the_water_to_swim() -> None:
    ram = quiet(FLOODGATE)
    base = RIVAL_BASES[0]
    hatch_rival(ram, base, CORMORANT, 60, 120)
    place(ram, HERO, 200, 62)
    press(ram, "", SPAWN_FRAMES + SWIM_WAIT)

    assert ram[base + RIVAL_STATE] == SWIMMING


def test_starting_an_arena_resets_its_tally() -> None:
    ram = in_arena(BELFRY)
    ram[UNSEATED], ram[SETTLED] = 4, 4
    begin_arena(ram)

    assert (ram[UNSEATED], ram[SETTLED], ram[SPAWNED], ram[MODE]) == (0, 0, 0, PLAY)
