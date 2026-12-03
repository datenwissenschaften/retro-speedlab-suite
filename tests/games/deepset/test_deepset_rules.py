from retrospeedlab.games.deepset import cartridge
from retrospeedlab.games.deepset.body import hero_pixel, place_hero
from retrospeedlab.games.deepset.boss import MAX_HP as BOSS_MAX_HP
from retrospeedlab.games.deepset.boss import SLAG_ROW, SLAG_TOP, TALL
from retrospeedlab.games.deepset.codes import (
    CRUMBLE,
    DYING,
    EMPTY,
    ENCASED,
    EXPOSED,
    GONE,
    HAZARDS,
    LURK,
    MORTAR,
    PLAY,
    PUFF,
    RISE,
    SLAG,
    SPIKES,
    TITLE,
    WIN,
)
from retrospeedlab.games.deepset.depths import DEPTHS
from retrospeedlab.games.deepset.layout import (
    AMMO,
    BOSS_HP,
    BOSS_MODE,
    BOSS_RISE,
    BOSS_TIMER,
    BOSS_X,
    CHECK_X,
    CHECK_Y,
    DEPTH_CLOCK,
    FOE_SIZE,
    FOE_STATE,
    FOE_Y,
    FOES,
    GROUNDED,
    HERO_VY,
    MODE,
    MODE_TIMER,
)
from retrospeedlab.games.deepset.motion import foe_spot
from retrospeedlab.games.deepset.plans import BOSS_DEPTH
from retrospeedlab.games.deepset.terrain import pave, tile_at
from retrospeedlab.games.deepset.tuning import (
    COLUMNS,
    DYING_FRAMES,
    HERO_HEIGHT,
    MAX_AMMO,
    SCREEN_WIDTH,
    TILE,
    WIN_LOCK_FRAMES,
)
from retrospeedlab.games.shared.ram import set_word, signed_word, word
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.deepset.helpers import FULL_RUN, dropped, final_ram, playing_depth, press, replay

DROP = 6
SETTLE = 90
MIDDLE = SCREEN_WIDTH // 2
PERCH = (2 * TILE + 1, SLAG_TOP - 2 * TILE - HERO_HEIGHT)


def open_above(depth: int, column: int, row: int) -> bool:
    return row > DROP and all(DEPTHS[depth].code(column, row - lift) == EMPTY for lift in range(1, DROP + 1))


def first_cell(depth: int, codes: frozenset[int]) -> tuple[int, int]:
    level = DEPTHS[depth]
    for row in range(level.rows):
        for column in range(1, COLUMNS - 1):
            if level.code(column, row) in codes and open_above(depth, column, row):
                return column, row
    raise LookupError(f"Depth {depth} has no open cell of {sorted(codes)}")


def above(depth: int, codes: frozenset[int]) -> tuple[bytearray, int, int]:
    column, row = first_cell(depth, codes)
    return dropped(depth, column * TILE + 1, (row - DROP) * TILE), column, row


def settle(ram: bytearray) -> None:
    for _ in range(SETTLE):
        press(ram, "", 1)
        if ram[MODE] != PLAY:
            return


def test_falling_onto_spikes_kills() -> None:
    ram, _, _ = above(0, frozenset({SPIKES}))
    settle(ram)
    assert ram[MODE] == DYING


def test_mortar_sets_spikes_into_a_ledge_tam_can_stand_on() -> None:
    ram, column, row = above(0, frozenset({SPIKES}))
    press(ram, "A", 1)
    press(ram, "", 12)
    assert tile_at(ram, DEPTHS[0], column, row) == MORTAR
    assert ram[AMMO] == MAX_AMMO - 1
    settle(ram)
    assert ram[MODE] == PLAY and ram[GROUNDED]
    assert ram[AMMO] == MAX_AMMO


def test_mortar_sets_slag_too() -> None:
    ram, column, row = above(1, frozenset({SLAG}))
    press(ram, "A", 1)
    press(ram, "", 12)
    assert tile_at(ram, DEPTHS[1], column, row) == MORTAR


def puff_slot(depth: int) -> int:
    return next(slot for slot, foe in enumerate(DEPTHS[depth].foes) if foe.kind == PUFF)


def foe_state(ram: bytearray, slot: int) -> int:
    return ram[FOES + slot * FOE_SIZE + FOE_STATE]


def over_puff(height: int) -> tuple[bytearray, int]:
    slot = puff_slot(0)
    foe = DEPTHS[0].foes[slot]
    ram = dropped(0, foe.x, foe.y - height)
    x, y = foe_spot(foe, word(ram, DEPTH_CLOCK))
    place_hero(ram, x + 2, y - height)
    return ram, slot


def test_stomping_a_puff_bounces_and_refills_mortar() -> None:
    ram, slot = over_puff(HERO_HEIGHT + 1)
    ram[AMMO] = 0
    set_word(ram, HERO_VY, 48)
    press(ram, "", 3)
    assert foe_state(ram, slot) == GONE
    assert signed_word(ram, HERO_VY) < 0 and ram[AMMO] == MAX_AMMO


def test_mortar_encases_a_foe_into_a_stone_block() -> None:
    ram, slot = over_puff(5 * TILE)
    press(ram, "A", 1)
    press(ram, "", 8)
    assert foe_state(ram, slot) == ENCASED
    settle(ram)
    top = word(ram, FOES + slot * FOE_SIZE + FOE_Y)
    assert ram[GROUNDED] and hero_pixel(ram)[1] + HERO_HEIGHT == top


def test_diving_smashes_cracked_floors() -> None:
    ram, column, row = above(2, frozenset({CRUMBLE}))
    for _ in range(SETTLE // 2):
        press(ram, "B", 1)
    assert tile_at(ram, DEPTHS[2], column, row) == EMPTY
    assert hero_pixel(ram)[1] > row * TILE


def test_cracked_floors_hold_without_a_dive() -> None:
    ram, column, row = above(2, frozenset({CRUMBLE}))
    settle(ram)
    assert ram[GROUNDED] and tile_at(ram, DEPTHS[2], column, row) == CRUMBLE


def test_a_passed_lantern_becomes_the_respawn_point() -> None:
    x, y = DEPTHS[0].lanterns[0]
    ram = dropped(0, x, y + TILE)
    press(ram, "", 1)
    assert (word(ram, CHECK_X), word(ram, CHECK_Y)) != (0, 0)
    spot = (word(ram, CHECK_X), word(ram, CHECK_Y))
    ram[MODE] = DYING
    press(ram, "", DYING_FRAMES + 1)
    assert ram[MODE] == PLAY and hero_pixel(ram)[0] == spot[0]


def test_every_lantern_hangs_over_safe_ground() -> None:
    for depth in DEPTHS:
        for x, y in depth.lanterns:
            column, row = x // TILE, y // TILE + 1
            while depth.code(column, row) == EMPTY:
                row += 1
            assert depth.code(column, row) not in HAZARDS, (depth.name, x, y)


def exposed_queen() -> bytearray:
    ram = playing_depth(BOSS_DEPTH)
    ram[BOSS_MODE], ram[BOSS_RISE], ram[BOSS_X], ram[BOSS_TIMER] = EXPOSED, TALL, MIDDLE, 60
    return ram


def test_stomping_the_crown_wounds_the_gristmother() -> None:
    ram = exposed_queen()
    place_hero(ram, MIDDLE - 3, SLAG_TOP - TALL - HERO_HEIGHT - 4)
    set_word(ram, HERO_VY, 32)
    press(ram, "", 4)
    assert ram[BOSS_HP] < BOSS_MAX_HP and signed_word(ram, HERO_VY) < 0


def test_mortar_wounds_the_gristmother() -> None:
    ram = exposed_queen()
    place_hero(ram, MIDDLE - 3, SLAG_TOP - TALL - 6 * TILE)
    press(ram, "A", 1)
    press(ram, "", 8)
    assert ram[BOSS_HP] == BOSS_MAX_HP - 1


def test_the_gristmother_gnaws_mortar_back_into_slag() -> None:
    ram = playing_depth(BOSS_DEPTH)
    place_hero(ram, *PERCH)
    column = MIDDLE // TILE
    assert pave(ram, DEPTHS[BOSS_DEPTH], column, SLAG_ROW)
    ram[BOSS_MODE], ram[BOSS_TIMER], ram[BOSS_X] = LURK, 1, MIDDLE
    press(ram, "", 2)
    assert ram[BOSS_MODE] == RISE
    assert tile_at(ram, DEPTHS[BOSS_DEPTH], column, SLAG_ROW) == SLAG


def test_the_full_route_beats_the_game() -> None:
    assert final_ram(FULL_RUN)[MODE] == WIN


def test_a_savestate_resumes_the_same_run() -> None:
    inputs = list(route_frames(load_route(FULL_RUN)))
    frames = list(replay(FULL_RUN, False))
    middle = len(inputs) // 2
    resumed = bytearray(frames[middle - 1])
    for buttons in inputs[middle:]:
        cartridge.step(resumed, buttons)
    assert bytes(resumed) == frames[-1]


def test_start_returns_to_the_title_only_after_the_results_show() -> None:
    ram = bytearray(final_ram(FULL_RUN))
    ram[MODE_TIMER] = WIN_LOCK_FRAMES
    press(ram, "START", 1)
    assert ram[MODE] == WIN
    press(ram, "", WIN_LOCK_FRAMES)
    press(ram, "START", 1)
    assert ram[MODE] == TITLE
