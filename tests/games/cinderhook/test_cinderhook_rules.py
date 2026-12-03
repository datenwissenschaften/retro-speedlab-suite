from retrospeedlab.games.cinderhook import cartridge
from retrospeedlab.games.cinderhook.anchors import broken
from retrospeedlab.games.cinderhook.boss import HIT_SPEED, MAX_HP, boss_center
from retrospeedlab.games.cinderhook.checkpoints import place_hero
from retrospeedlab.games.cinderhook.codes import DYING, PLAY, ROPE_IDLE, ROPE_TAUT, ROPE_WHIFF, WIN
from retrospeedlab.games.cinderhook.layout import (
    BOSS_HP,
    CHECK_X,
    DEATHS,
    GROUNDED,
    MODE,
    ROPE,
    ROPE_LENGTH,
    SPOOLS,
    STAGE_CLOCK,
    WICK,
)
from retrospeedlab.games.cinderhook.motion import hero_pixel, set_velocity, velocity
from retrospeedlab.games.cinderhook.stages import BOSS_STAGE, ENCORE_STARTS, OPENINGS, STAGES
from retrospeedlab.games.cinderhook.terrain import mirrored, top_row
from retrospeedlab.games.cinderhook.tuning import DYING_FRAMES, MIN_ROPE, TILE, WICK_MAX
from retrospeedlab.games.shared.ram import set_word, word
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.cinderhook.helpers import FULL_RUN, final_ram, playing, press, replay, staged

FIRST_RING_RUN = 102
JUMP_FRAMES = 10
SETTLE = 40
LANTERN_STAGE, GUTTER_STAGE, BELLOWS_STAGE, BELFRY_STAGE = 1, 2, 3, 4


def swinging() -> bytearray:
    ram = playing()
    press(ram, "RIGHT", FIRST_RING_RUN)
    press(ram, "RIGHT+B", JUMP_FRAMES)
    press(ram, "RIGHT+A", 8)
    assert ram[ROPE] == ROPE_TAUT
    return ram


def speed(ram: bytearray) -> float:
    vx, vy = velocity(ram)
    return (vx * vx + vy * vy) ** 0.5


def test_a_hook_needs_an_anchor_in_reach() -> None:
    ram = playing()
    press(ram, "A", 1)
    assert ram[ROPE] == ROPE_WHIFF
    press(ram, "", SETTLE)
    assert ram[ROPE] == ROPE_IDLE


def test_hanging_burns_the_fuse_and_shortens_the_rope() -> None:
    ram = swinging()
    length, fuse = word(ram, ROPE_LENGTH), word(ram, WICK)
    press(ram, "A", 20)
    assert word(ram, ROPE_LENGTH) < length
    assert word(ram, WICK) < fuse


def test_letting_go_keeps_the_swing_momentum() -> None:
    ram = swinging()
    press(ram, "A+RIGHT", 24)
    before = velocity(ram)[0]
    press(ram, "RIGHT", 1)
    assert ram[ROPE] == ROPE_IDLE and velocity(ram)[0] >= before > 0


def test_the_burn_reaches_the_hook_and_snaps_the_rope() -> None:
    ram = swinging()
    set_word(ram, ROPE_LENGTH, MIN_ROPE + 1)
    press(ram, "A", 1)
    assert ram[ROPE] == ROPE_IDLE


def test_landing_winds_the_fuse_back_up() -> None:
    ram = playing()
    set_word(ram, WICK, 0)
    press(ram, "", SETTLE * 2)
    assert ram[GROUNDED] and word(ram, WICK) == WICK_MAX


def test_falling_into_a_pit_respawns_at_the_last_brazier() -> None:
    ram = playing()
    place_hero(ram, word(ram, CHECK_X) + 34 * TILE, 40)
    for _ in range(SETTLE * 4):
        press(ram, "", 1)
        if ram[MODE] == DYING:
            break
    assert ram[MODE] == DYING and word(ram, DEATHS) == 1
    press(ram, "", DYING_FRAMES + 1)
    assert ram[MODE] == PLAY and hero_pixel(ram)[0] == word(ram, CHECK_X)


def test_a_spool_winds_the_fuse_full() -> None:
    ram = staged(LANTERN_STAGE)
    spool = STAGES[LANTERN_STAGE].spools[0]
    set_word(ram, WICK, 0)
    place_hero(ram, spool.x * TILE + 4, spool.y * TILE + 4)
    set_word(ram, WICK, 0)
    press(ram, "", 1)
    assert ram[SPOOLS] & 1 and word(ram, WICK) == WICK_MAX


def test_water_snuffs_the_flame() -> None:
    ram = staged(GUTTER_STAGE)
    stream = STAGES[GUTTER_STAGE].streams[0]
    set_word(ram, STAGE_CLOCK, stream.period - stream.phase)
    place_hero(ram, stream.x * TILE + TILE, stream.y * TILE + 3 * TILE)
    press(ram, "", 1)
    assert ram[MODE] == DYING


def test_a_vent_lifts_flick() -> None:
    ram = staged(BELLOWS_STAGE)
    vent = STAGES[BELLOWS_STAGE].vents[0]
    place_hero(ram, vent.x * TILE + vent.width * TILE // 2, (vent.bottom - 4) * TILE)
    press(ram, "", 12)
    assert velocity(ram)[1] < 0


def test_a_frayed_hook_tears_under_a_long_hang() -> None:
    ram = staged(BELFRY_STAGE)
    anchor = STAGES[BELFRY_STAGE].anchors[0]
    place_hero(ram, anchor.x * TILE - 4 * TILE, anchor.y * TILE + 6 * TILE)
    press(ram, "A", 80)
    assert broken(ram, STAGES[BELFRY_STAGE], 0) and ram[ROPE] != ROPE_TAUT


def douser_ready() -> bytearray:
    ram = staged(BOSS_STAGE)
    x, y = boss_center(ram)
    place_hero(ram, x - 30, y)
    return ram


def test_a_fast_fling_smashes_the_douser() -> None:
    ram = douser_ready()
    set_velocity(ram, HIT_SPEED + 16, 0)
    press(ram, "", 6)
    assert ram[BOSS_HP] == MAX_HP - 1


def test_a_slow_touch_only_bounces_off_the_douser() -> None:
    ram = douser_ready()
    x, y = boss_center(ram)
    place_hero(ram, x - 24, y)
    set_velocity(ram, HIT_SPEED // 2, 0)
    press(ram, "", 3)
    assert ram[BOSS_HP] == MAX_HP and velocity(ram)[0] < 0


def test_the_full_route_beats_the_game() -> None:
    assert final_ram(FULL_RUN)[MODE] == WIN


def test_a_savestate_resumes_the_same_run() -> None:
    inputs = list(route_frames(load_route(FULL_RUN)))
    frames = list(replay(FULL_RUN))
    middle = len(inputs) // 2
    resumed = bytearray(frames[middle - 1])
    for buttons in inputs[middle:]:
        cartridge.step(resumed, buttons)
    assert bytes(resumed) == frames[-1] == final_ram(FULL_RUN)


def test_every_rooftop_stage_runs_on_through_its_own_roofs_mirrored() -> None:
    for opening, start, stage in zip(OPENINGS, ENCORE_STARTS, STAGES, strict=False):
        encore = stage.pieces[len(opening.pieces) - 1 :]
        assert [mirrored(piece) for piece in encore] == list(opening.pieces[start:])
        assert stage.columns > opening.columns
        seam = sum(piece.width for piece in opening.pieces[:-1])
        source = sum(piece.width for piece in opening.pieces[:start])
        assert top_row(stage.tiles, seam) == top_row(opening.tiles, source)
