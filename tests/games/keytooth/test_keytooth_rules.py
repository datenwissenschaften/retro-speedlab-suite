from retrospeedlab.games.keytooth import cartridge
from retrospeedlab.games.keytooth.boss import BOSS_MAX_HP, DAZED, DRIFT, boss_point
from retrospeedlab.games.keytooth.codes import (
    BAR,
    CLEAR,
    CLEAR_BANNER,
    DEFEAT,
    FANG,
    FLOOR,
    INTRO,
    LOCK,
    PLAY,
    SHATTER,
    SOUTH,
    SPIKES,
    WAX,
)
from retrospeedlab.games.keytooth.foes import living
from retrospeedlab.games.keytooth.harm import hero_point, hurt
from retrospeedlab.games.keytooth.layout import (
    ALTAR_USED,
    BANNER_KIND,
    BOSS_HP,
    BOSS_MODE,
    BOSS_TIMER,
    DEPTH,
    DOORS,
    FLOOR_SPLITS,
    INVULNERABLE,
    KILLS,
    MODE,
    MODE_TIMER,
    RELICS,
    ROOM,
    TEETH,
    WAX_USED,
)
from retrospeedlab.games.keytooth.plans import required_edge
from retrospeedlab.games.keytooth.rooms import enter_room
from retrospeedlab.games.keytooth.stage import floor_plan, opened, tile_at
from retrospeedlab.games.keytooth.tuning import RESPAWN_TEETH
from retrospeedlab.games.shared.ram import triple, word
from tests.games.keytooth.helpers import emptied, full_run, in_room, on_floor, press, put_hero, until

CELLAR, LOCKED_ROOM, BEHIND_LOCK, STAIRS_ROOM, TRAP_ROOM, ALTAR_ROOM, PILLAR_ROOM = 0, 6, 10, 12, 3, 7, 1
CROWN, THRONE = 5, 12
DOOR_TILE = (0, 6)
LOCK_TILE = (7, 12)
BEFORE_LOCK = (7, 11)
STEP_LIMIT = 400


def test_a_locked_door_takes_a_tooth_and_stays_open() -> None:
    ram = emptied(in_room(CELLAR, LOCKED_ROOM, BEFORE_LOCK, 3))
    edge = required_edge(LOCKED_ROOM, SOUTH)
    press(ram, "DOWN", 10)

    assert ram[TEETH] == 2 and ram[DOORS] == 1 and opened(ram, edge)
    until(ram, "DOWN", lambda now: now[ROOM] == BEHIND_LOCK, STEP_LIMIT)
    assert ram[TEETH] == 2


def test_a_blank_key_cannot_turn_a_lock() -> None:
    ram = emptied(in_room(CELLAR, LOCKED_ROOM, BEFORE_LOCK, 0))
    press(ram, "DOWN", 60)

    assert ram[TEETH] == 0 and ram[ROOM] == LOCKED_ROOM
    assert tile_at(ram, floor_plan(ram), *LOCK_TILE) == LOCK


def test_the_wax_mold_opens_one_lock_for_free() -> None:
    ram = emptied(in_room(CELLAR, LOCKED_ROOM, BEFORE_LOCK, 3))
    ram[RELICS] = 1 << WAX
    press(ram, "DOWN", 10)

    assert ram[TEETH] == 3 and ram[WAX_USED] == 1 and ram[DOORS] == 1


def test_a_hit_snaps_a_tooth_and_a_blank_key_shatters() -> None:
    ram = emptied(on_floor(CELLAR, 1))
    x, y = hero_point(ram)
    hurt(ram, x + 8, y)

    assert ram[TEETH] == 0 and ram[INVULNERABLE]
    hurt(ram, x + 8, y)
    assert ram[MODE] == PLAY
    ram[INVULNERABLE] = 0
    hurt(ram, x + 8, y)
    assert ram[MODE] == SHATTER


def test_shattering_restarts_the_floor_with_at_least_three_teeth() -> None:
    ram = emptied(on_floor(2, 0))
    hurt(ram, *hero_point(ram))
    until(ram, "", lambda now: now[MODE] == PLAY, STEP_LIMIT)

    assert ram[DEPTH] == 2 and ram[ROOM] == floor_plan(ram).start and ram[TEETH] == RESPAWN_TEETH


def test_walking_on_spikes_hurts_but_a_dash_flies_over_them() -> None:
    ram = emptied(in_room(CELLAR, TRAP_ROOM, (7, 5), 5))
    press(ram, "", 2)
    press(ram, "DOWN+B", 1)
    press(ram, "DOWN", 12)

    assert ram[TEETH] == 5 and hero_point(ram)[1] // 16 > 6
    walker = emptied(in_room(CELLAR, TRAP_ROOM, (7, 5), 5))
    press(walker, "DOWN", 20)
    assert walker[TEETH] == 4 and tile_at(walker, floor_plan(walker), 7, 6) == SPIKES


def test_a_bite_kills_a_mite_with_a_lunge() -> None:
    ram = in_room(CELLAR, PILLAR_ROOM, (8, 6), 5)
    before = len(living(ram))
    press(ram, "LEFT", 1)
    press(ram, "LEFT+A", 1)
    press(ram, "", 12)

    assert len(living(ram)) == before - 1 and word(ram, KILLS) == 1


def test_a_trap_room_bars_its_doors_until_every_foe_falls() -> None:
    ram = in_room(CELLAR, TRAP_ROOM, (7, 3), 5)
    plan = floor_plan(ram)

    assert tile_at(ram, plan, *DOOR_TILE) == BAR and living(ram)
    emptied(ram)
    press(ram, "", 1)
    assert tile_at(ram, plan, *DOOR_TILE) == FLOOR and ram[BANNER_KIND] == CLEAR_BANNER


def test_the_stairs_clear_the_floor_and_record_the_split() -> None:
    ram = emptied(in_room(CELLAR, STAIRS_ROOM, (7, 6), 5))
    press(ram, "", 1)

    assert ram[MODE] == CLEAR and triple(ram, FLOOR_SPLITS) > 0
    until(ram, "", lambda now: now[MODE] == INTRO, STEP_LIMIT)
    assert ram[DEPTH] == 1 and cartridge.level(bytes(ram)) == 1


def test_an_altar_gives_one_relic_of_two() -> None:
    ram = emptied(in_room(CELLAR, ALTAR_ROOM, (6, 6), 3))
    press(ram, "", 1)

    assert ram[RELICS] == 1 << FANG and ram[ALTAR_USED]
    put_hero(ram, (8, 6))
    press(ram, "", 1)
    assert ram[RELICS] == 1 << FANG and ram[TEETH] == 3


def test_a_relic_you_already_own_grows_two_teeth() -> None:
    ram = emptied(in_room(CELLAR, ALTAR_ROOM, (6, 6), 3))
    ram[RELICS] = 1 << FANG
    press(ram, "", 1)

    assert ram[TEETH] == 5 and ram[RELICS] == 1 << FANG


def test_shattering_hands_back_the_relics_taken_on_the_floor() -> None:
    ram = emptied(in_room(CELLAR, ALTAR_ROOM, (6, 6), 0))
    press(ram, "", 1)
    assert ram[RELICS] == 1 << FANG
    hurt(ram, *hero_point(ram))
    until(ram, "", lambda now: now[MODE] == PLAY, STEP_LIMIT)

    assert ram[RELICS] == 0
    enter_room(ram, floor_plan(ram), ALTAR_ROOM)
    emptied(ram)
    put_hero(ram, (8, 6))
    press(ram, "", 1)
    assert ram[RELICS] == 1 << floor_plan(ram).relics[1]


def bite_the_warden(ram: bytearray, mode: int) -> int:
    ram[BOSS_MODE], ram[BOSS_TIMER] = mode, 60
    x, y = boss_point(ram)
    put_hero(ram, (x // 16, (y - 32) // 16))
    press(ram, "DOWN+A", 1)
    press(ram, "", 8)
    return ram[BOSS_HP]


def test_the_lockwarden_only_takes_bites_with_its_keyhole_open() -> None:
    ram = in_room(CROWN, THRONE, (7, 2), 7)

    assert ram[BOSS_HP] == BOSS_MAX_HP
    assert bite_the_warden(ram, DRIFT) == BOSS_MAX_HP
    press(ram, "", 30)
    assert bite_the_warden(ram, DAZED) < BOSS_MAX_HP


def test_the_full_route_wins_from_power_on_floor_by_floor() -> None:
    frames = full_run()
    won = next(index for index, ram in enumerate(frames) if cartridge.won(ram))
    floors = [ram[DEPTH] for ram in frames[:won]]

    assert frames[won][MODE] == DEFEAT and frames[won][DEPTH] == 5
    assert sorted(set(floors)) == list(range(6)) and floors == sorted(floors)
    assert not any(cartridge.won(ram) for ram in frames[:won])
    assert frames[won][MODE_TIMER] > 0
