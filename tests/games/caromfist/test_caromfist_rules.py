from retrospeedlab.games.caromfist.body import FOE_BASES, camera, hero_spot
from retrospeedlab.games.caromfist.boss import hurt_boss
from retrospeedlab.games.caromfist.cargo import load_cargo
from retrospeedlab.games.caromfist.carom import bounce, launch
from retrospeedlab.games.caromfist.codes import (
    BALLAST,
    BOSS_SHOVE,
    BOSS_WALK,
    BOSS_WINDUP,
    CLEAR,
    CRATE,
    DECKHAND,
    DOWN,
    FINALE,
    FLY,
    HURT,
    INTRO,
    NONE,
    PLAY,
    WALK,
    WINDUP,
    WRECKED,
)
from retrospeedlab.games.caromfist.crowd import spawn_foe
from retrospeedlab.games.caromfist.districts import BOSS_LOCK, LAST_DISTRICT
from retrospeedlab.games.caromfist.harm import hurt_hero
from retrospeedlab.games.caromfist.layout import (
    BEST_CAROM,
    BOSS_HP,
    BOSS_STATE,
    BOSS_TIMER,
    BOSS_X,
    BOSS_Y,
    CARGO,
    CAROMS,
    DISTRICT,
    ENGAGED,
    FOE_BOUNCES,
    FOE_COOL,
    FOE_FACING,
    FOE_HOLD,
    FOE_HP,
    FOE_STATE,
    FOE_TIMER,
    FOE_VX,
    FOE_VY,
    FOE_X,
    FOE_Y,
    GO_TIMER,
    HEALTH,
    HERO_X,
    HERO_Y,
    HERO_Z,
    INVULNERABLE,
    KOS,
    LIVES,
    LOCK,
    MODE,
    QUEUE_NEXT,
    SNACK,
)
from retrospeedlab.games.caromfist.stage import current_lock
from retrospeedlab.games.caromfist.tuning import (
    BELT_BOTTOM,
    BELT_TOP,
    BOSS_ENTER_FRAMES,
    BOSS_SHOVE_FRAMES,
    CLEAR_FRAMES,
    DOWN_FRAMES,
    FULL_HEALTH,
    JAB_FRAMES,
    LAUNCH_FRAMES,
    LEFT_WALL,
    LOCK_HEAL,
    LOCK_SPACING,
    MOST_BOUNCES,
    RIGHT_WALL,
    START_LIVES,
    WRECKED_FRAMES,
)
from retrospeedlab.games.shared.ram import set_byte, set_word, signed_byte, word
from tests.games.caromfist.helpers import engaged, playing, press, until_play

FRONT = 16
CALM = 0xFF
SEPARATE = 10
LONG_FLIGHT = 300
WALK_LIMIT = 400
CARGO_LANE, CARGO_DEPTH_ROW = 88, 200


def quiet_lock() -> bytearray:
    ram = engaged()
    ram[QUEUE_NEXT] = len(current_lock(ram).crew)
    for base in FOE_BASES:
        ram[base] = NONE
    return ram


def lone_foe(ram: bytearray, offset: int, health: int) -> int:
    spawn_foe(ram, DECKHAND, False)
    base = next(base for base in FOE_BASES if ram[base] != NONE and ram[base + FOE_STATE] != WALK)
    x, y = hero_spot(ram)
    set_word(ram, base + FOE_X, x + offset)
    ram[base + FOE_Y], ram[base + FOE_STATE], ram[base + FOE_COOL] = y, WALK, CALM
    ram[base + FOE_HP], ram[base + FOE_TIMER] = health, CALM
    return base


def flying(ram: bytearray, x: int, direction: int, health: int) -> int:
    base = lone_foe(ram, 0, health)
    set_word(ram, base + FOE_X, x)
    launch(ram, base, direction, 0, 0)
    return base


def boss_lock() -> bytearray:
    ram = playing()
    ram[LOCK] = BOSS_LOCK
    for _ in range(WALK_LIMIT):
        if ram[ENGAGED]:
            break
        press(ram, "RIGHT", 1)
    press(ram, "", BOSS_ENTER_FRAMES)
    for base in FOE_BASES:
        ram[base] = NONE
    return ram


def test_every_third_punch_launches_the_foe() -> None:
    ram = quiet_lock()
    base = lone_foe(ram, FRONT, 4)
    states: list[int] = []
    for frames in (JAB_FRAMES, JAB_FRAMES, LAUNCH_FRAMES):
        press(ram, "A", 1)
        press(ram, "", frames)
        states.append(ram[base + FOE_STATE])

    assert states == [HURT, HURT, FLY] and ram[base + FOE_HP] == 1


def test_every_bounce_hits_harder() -> None:
    ram = quiet_lock()
    left, right = camera(ram) + LEFT_WALL, camera(ram) + RIGHT_WALL
    base = flying(ram, right - 2, 1, 60)
    press(ram, "", 1)
    first = 60 - ram[base + FOE_HP]
    set_word(ram, base + FOE_X, left + 2)
    set_byte(ram, base + FOE_VX, -6)
    press(ram, "", 1)

    assert ram[base + FOE_BOUNCES] == 2 and first == 2 and 60 - first - ram[base + FOE_HP] == 3


def test_a_flying_foe_launches_the_foe_it_hits() -> None:
    ram = quiet_lock()
    target = lone_foe(ram, FRONT * 3, 40)
    shot = flying(ram, hero_spot(ram)[0] + FRONT * 3 - SEPARATE, 1, 40)
    press(ram, "", 2)

    assert ram[target + FOE_STATE] == FLY and signed_byte(ram, target + FOE_VX) > 0
    assert signed_byte(ram, shot + FOE_VX) < 0 and ram[target + FOE_HP] < 40 and ram[shot + FOE_HP] < 40


def test_a_carom_never_bounces_forever() -> None:
    ram = quiet_lock()
    right = camera(ram) + RIGHT_WALL
    load_cargo(ram, ((BALLAST, RIGHT_WALL - 40, hero_spot(ram)[1]),))
    base = flying(ram, right - 16, 1, CALM)
    for _ in range(LONG_FLIGHT):
        press(ram, "", 1)
        assert ram[base + FOE_BOUNCES] <= MOST_BOUNCES

    assert ram[base + FOE_STATE] != FLY and ram[BEST_CAROM] == MOST_BOUNCES


def test_the_hero_never_walks_past_a_closed_lock_or_off_the_belt() -> None:
    ram = quiet_lock()
    for names, frames in (("RIGHT+UP", WALK_LIMIT), ("LEFT+DOWN", WALK_LIMIT)):
        for _ in range(frames):
            press(ram, names, 1)
            x, y = hero_spot(ram)
            assert camera(ram) + LEFT_WALL <= x <= camera(ram) + RIGHT_WALL and BELT_TOP <= y <= BELT_BOTTOM
    assert camera(ram) == LOCK_SPACING and ram[ENGAGED]
    assert hero_spot(ram) == (camera(ram) + LEFT_WALL, BELT_BOTTOM)


def test_a_flying_foe_bounces_off_the_curbs() -> None:
    ram = quiet_lock()
    base = flying(ram, hero_spot(ram)[0], 1, CALM)
    ram[base + FOE_Y] = BELT_TOP + 1
    set_byte(ram, base + FOE_VY, -2)
    press(ram, "", 2)

    assert ram[base + FOE_Y] >= BELT_TOP and signed_byte(ram, base + FOE_VY) > 0 and ram[base + FOE_BOUNCES] == 1


def test_the_boss_shoves_back_after_three_punches() -> None:
    ram = boss_lock()
    x, y = hero_spot(ram)
    set_word(ram, BOSS_X, x + FRONT + 4)
    ram[BOSS_Y], ram[BOSS_STATE], ram[BOSS_TIMER], ram[HEALTH] = y, BOSS_WALK, CALM, FULL_HEALTH
    health = ram[BOSS_HP]
    for frames in (JAB_FRAMES, JAB_FRAMES):
        press(ram, "A", 1)
        press(ram, "", frames)
    press(ram, "A", 1)
    press(ram, "", 5)

    assert ram[BOSS_STATE] == BOSS_SHOVE and ram[BOSS_HP] == health - 3
    press(ram, "", BOSS_SHOVE_FRAMES)
    assert ram[HEALTH] < FULL_HEALTH and ram[BOSS_STATE] == BOSS_WINDUP
    set_word(ram, BOSS_X, hero_spot(ram)[0] + FRONT + 4)
    ram[BOSS_Y], ram[HERO_Y] = y, y
    press(ram, "A", 1)
    press(ram, "", JAB_FRAMES)
    assert ram[BOSS_STATE] == BOSS_WINDUP and ram[BOSS_HP] == health - 4


def test_a_boss_knocked_out_by_a_punch_stays_down() -> None:
    ram = boss_lock()
    x, y = hero_spot(ram)
    set_word(ram, BOSS_X, x + FRONT + 4)
    ram[BOSS_Y], ram[BOSS_STATE], ram[BOSS_TIMER], ram[BOSS_HP] = y, BOSS_WALK, CALM, 1
    press(ram, "A", 1)
    press(ram, "", JAB_FRAMES)
    assert ram[MODE] == CLEAR
    for _ in range(CLEAR_FRAMES - JAB_FRAMES - 1):
        press(ram, "", 1)
        assert not ram[BOSS_HP] and not ram[ENGAGED]


def test_counters_saturate() -> None:
    ram = quiet_lock()
    base = flying(ram, hero_spot(ram)[0], 1, CALM)
    set_word(ram, CAROMS, 0xFFFF)
    set_word(ram, KOS, 0xFFFF)
    ram[base + FOE_BOUNCES] = MOST_BOUNCES
    bounce(ram, base, True)

    assert word(ram, CAROMS) == 0xFFFF and ram[base + FOE_BOUNCES] == MOST_BOUNCES
    assert ram[BEST_CAROM] == MOST_BOUNCES and word(ram, KOS) == 0xFFFF


def test_a_lost_life_respawns_and_the_last_wrecks_the_district() -> None:
    ram = quiet_lock()
    hurt_hero(ram, FULL_HEALTH, 1, 1)
    assert ram[MODE] == DOWN and ram[LIVES] == START_LIVES - 1
    press(ram, "", DOWN_FRAMES)
    assert ram[MODE] == PLAY and ram[HEALTH] == FULL_HEALTH

    hurt_hero(ram, FULL_HEALTH, 1, 1)
    assert ram[LIVES] == START_LIVES - 1
    ram[LIVES], ram[INVULNERABLE] = 1, 0
    hurt_hero(ram, FULL_HEALTH, 1, 1)
    press(ram, "", DOWN_FRAMES)
    assert ram[MODE] == WRECKED
    press(ram, "", WRECKED_FRAMES)
    assert ram[MODE] == INTRO and ram[LOCK] == 0 and ram[LIVES] == START_LIVES and not ram[ENGAGED]


def test_a_cleared_lock_heals_and_waves_the_hero_on() -> None:
    ram = quiet_lock()
    ram[HEALTH] = 1
    press(ram, "", 1)

    assert ram[LOCK] == 1 and not ram[ENGAGED] and ram[GO_TIMER] and ram[HEALTH] == 1 + LOCK_HEAL
    assert camera(ram) == 0


def test_a_fallen_boss_clears_the_district_and_the_last_wins() -> None:
    ram = boss_lock()
    ram[BOSS_HP] = 1
    hurt_boss(ram, 1, True, 1)
    assert ram[MODE] == CLEAR
    press(ram, "", CLEAR_FRAMES)
    assert ram[MODE] == INTRO and ram[DISTRICT] == 1 and ram[LOCK] == 0

    until_play(ram)
    ram[DISTRICT], ram[LOCK], ram[ENGAGED], ram[BOSS_HP] = LAST_DISTRICT, BOSS_LOCK, 1, 1
    hurt_boss(ram, 1, True, 1)
    assert ram[MODE] == FINALE


def test_a_jump_clears_a_strike() -> None:
    hits: list[bool] = []
    for jumping in (False, True):
        ram = quiet_lock()
        base = lone_foe(ram, FRONT, 4)
        ram[base + FOE_STATE], ram[base + FOE_TIMER], ram[base + FOE_FACING] = WINDUP, 8, 1
        if jumping:
            press(ram, "B", 1)
        press(ram, "", 8)
        hits.append(ram[HEALTH] < FULL_HEALTH)

    assert hits == [True, False]


def test_a_flying_kick_launches() -> None:
    ram = quiet_lock()
    base = lone_foe(ram, FRONT, 4)
    press(ram, "B+A", 1)
    press(ram, "", 2)

    assert ram[base + FOE_STATE] == FLY and ram[HERO_Z] > 0


def test_a_carom_smashes_a_crate_and_its_fish_heals() -> None:
    ram = quiet_lock()
    x, y = hero_spot(ram)
    load_cargo(ram, ((CRATE, x - camera(ram) + FRONT * 4, y),))
    flying(ram, x + FRONT * 2, 1, CALM)
    press(ram, "", 6)
    assert ram[CARGO] == NONE and ram[SNACK]

    ram[HEALTH], ram[HERO_Y] = 1, y
    for _ in range(WALK_LIMIT):
        if not ram[SNACK]:
            break
        press(ram, "RIGHT", 1)
    assert ram[HEALTH] > 1


def test_the_crew_walks_around_cargo() -> None:
    ram = quiet_lock()
    left = camera(ram)
    load_cargo(ram, ((CRATE, CARGO_LANE, CARGO_DEPTH_ROW),))
    set_word(ram, HERO_X, left + CARGO_LANE + FRONT * 5)
    ram[HERO_Y] = BELT_TOP
    base = lone_foe(ram, 0, CALM)
    set_word(ram, base + FOE_X, left + CARGO_LANE - FRONT)
    ram[base + FOE_Y], ram[base + FOE_HOLD] = CARGO_DEPTH_ROW + 6, FRONT
    press(ram, "", WALK_LIMIT // 4)

    assert word(ram, base + FOE_X) > left + CARGO_LANE + FRONT
