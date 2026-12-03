import re

from retrospeedlab.games.scarabogey import cartridge
from retrospeedlab.games.scarabogey.ball import load_ball, resting
from retrospeedlab.games.scarabogey.codes import (
    AIM,
    BUST,
    CROWNED,
    HEDGE,
    INTRO,
    METER,
    ROLL,
    SAND,
    SOLID,
    SPLASH,
    SUNK,
    TITLE,
    WIN,
)
from retrospeedlab.games.scarabogey.course import GARDENS
from retrospeedlab.games.scarabogey.layout import (
    BALL_X,
    BALL_Y,
    BUSTS,
    CARD,
    HEADING,
    LIE_X,
    LIE_Y,
    MODE,
    POWER,
    SPLASHES,
    SPLIT_SIZE,
    SPLITS,
    STROKES,
    TIMER,
)
from retrospeedlab.games.scarabogey.physics import NOTHING as NO_BLOCK
from retrospeedlab.games.scarabogey.physics import ROLLING, blocker, overlaps, roll
from retrospeedlab.games.scarabogey.shot import shot_speed
from retrospeedlab.games.scarabogey.trig import UNIT_SHIFT, cosine, sine
from retrospeedlab.games.scarabogey.tuning import (
    BUST_OVER_PAR,
    DIRECTIONS,
    HOP_FRAMES,
    POWER_MAX,
    POWER_STEP,
    ROLL_LIMIT,
    SPLASH_FRAMES,
    SUBPIXELS,
    TILE,
)
from retrospeedlab.games.shared.ram import triple, word
from tests.games.scarabogey.helpers import ball_of, full_run, placed, powered_on, press, teed, until

SEMANTIC_VERSION = re.compile(r"\d+\.\d+\.\d+")
MOSSY, ROSE, LILY, HERB, GRAVEL = range(5)
FAST = 900
SLOW = 200
FUZZ_HEADINGS = range(0, DIRECTIONS, 40)
FUZZ_POWERS = (POWER_MAX // 2, POWER_MAX)


def at(column: int, row: int) -> tuple[int, int]:
    return column * TILE * SUBPIXELS + TILE * SUBPIXELS // 2, row * TILE * SUBPIXELS + TILE * SUBPIXELS // 2


def rolled(
    garden: int, hole: int, cell: tuple[int, int], velocity: tuple[int, int], names: str, frames: int
) -> bytearray:
    ram = placed(garden, hole, *at(*cell), *velocity)
    ram[MODE] = ROLL
    press(ram, names, 1)
    press(ram, "", frames - 1)
    return ram


def test_the_cartridge_follows_the_console_contract() -> None:
    assert cartridge.TITLE == "Scarabogey"
    assert SEMANTIC_VERSION.fullmatch(cartridge.VERSION)
    assert cartridge.RAM_SIZE == 2048
    assert powered_on(False)[MODE] == TITLE


def test_start_tees_up_the_first_hole_aimed_at_the_cup() -> None:
    ram = powered_on(False)
    press(ram, "START", 1)
    assert ram[MODE] == INTRO and cartridge.level(bytes(ram)) == 0
    until(ram, AIM)
    hole = GARDENS[0].holes[0]
    assert (triple(ram, BALL_X), triple(ram, BALL_Y)) == hole.centre(hole.tee)
    assert word(ram, HEADING) == 0 and ram[STROKES] == 0


def test_the_pad_turns_the_aim_coarse_and_fine() -> None:
    ram = teed(MOSSY, 0)
    press(ram, "LEFT", 4)
    assert word(ram, HEADING) == DIRECTIONS - 32
    press(ram, "DOWN", 3)
    assert word(ram, HEADING) == DIRECTIONS - 29
    press(ram, "RIGHT+DOWN", 3)
    assert word(ram, HEADING) == DIRECTIONS - 2


def test_the_meter_rises_falls_and_b_cancels_it() -> None:
    ram = teed(MOSSY, 0)
    press(ram, "A", 1)
    assert ram[MODE] == METER and ram[POWER] == 0
    press(ram, "", POWER_MAX // POWER_STEP)
    assert ram[POWER] == POWER_MAX
    press(ram, "", 4)
    assert ram[POWER] == POWER_MAX - 4 * POWER_STEP
    press(ram, "B", 1)
    assert ram[MODE] == AIM and ram[STROKES] == 0


def test_a_second_press_shoots_along_the_aim() -> None:
    ram = teed(MOSSY, 0)
    start = ball_of(ram)
    press(ram, "A", 1)
    press(ram, "", 10)
    press(ram, "A", 1)
    assert ram[MODE] == ROLL and ram[STROKES] == 1
    ball = load_ball(ram)
    assert ball.vx == shot_speed(10 * POWER_STEP) and ball.vy == 0
    press(ram, "", 20)
    assert ball_of(ram)[0] > start[0] and ball_of(ram)[1] == start[1]


def test_walls_bounce_the_ball_back() -> None:
    ram = rolled(MOSSY, 0, (26, 13), (FAST, 0), "", 6)
    ball = load_ball(ram)
    assert ball.vx < 0 and ball.bounces == 1


def test_a_rolling_ball_never_enters_a_wall() -> None:
    for garden in GARDENS:
        for hole in garden.holes:
            x, y = hole.centre(hole.tee)
            for heading in FUZZ_HEADINGS:
                for power in FUZZ_POWERS:
                    ball = resting(x, y)
                    speed = shot_speed(power)
                    ball.vx, ball.vy = cosine(heading) * speed >> UNIT_SHIFT, sine(heading) * speed >> UNIT_SHIFT
                    for _ in range(ROLL_LIMIT):
                        outcome, _ = roll(hole, ball)
                        assert blocker(hole, ball.x, ball.y, SOLID) == NO_BLOCK, (hole.name, heading, power)
                        if outcome != ROLLING:
                            break


def test_a_hedge_stops_a_rolling_ball_but_a_hop_clears_it() -> None:
    hedge_x = 14 * TILE
    stopped = rolled(ROSE, 0, (10, 13), (FAST, 0), "", 40)
    hopped = rolled(ROSE, 0, (10, 13), (FAST, 0), "B", 40)
    assert ball_of(stopped)[0] < hedge_x
    assert ball_of(hopped)[0] > hedge_x + TILE


def test_a_hop_landing_against_a_hedge_boings_instead_of_rolling_through_it() -> None:
    hole = GARDENS[ROSE].holes[0]
    for speed in range(SLOW, FAST, 25):
        ram = rolled(ROSE, 0, (7, 13), (speed, 0), "B", 1)
        for _ in range(HOP_FRAMES * 2):
            press(ram, "", 1)
            ball = load_ball(ram)
            assert ball.air or not overlaps(hole, ball, HEDGE), speed


def test_water_costs_a_stroke_and_returns_the_ball_to_its_lie() -> None:
    ram = rolled(LILY, 0, (13, 13), (FAST, 0), "", 30)
    assert ram[MODE] == SPLASH and ram[STROKES] == 1 and ram[SPLASHES] == 1
    press(ram, "", SPLASH_FRAMES)
    assert ram[MODE] == AIM
    assert (triple(ram, BALL_X), triple(ram, BALL_Y)) == (triple(ram, LIE_X), triple(ram, LIE_Y))


def test_sand_slows_the_ball_more_than_grass() -> None:
    hole = GARDENS[GRAVEL].holes[0]
    assert hole.kind(27, 9) == SAND
    on_sand, on_grass = resting(*at(27, 9)), resting(*at(10, 9))
    on_sand.vx = on_grass.vx = -FAST
    for _ in range(4):
        roll(hole, on_sand)
        roll(hole, on_grass)
    assert FAST - abs(on_sand.vx) > 2 * (FAST - abs(on_grass.vx))


def test_a_slope_pushes_a_resting_ball_downhill() -> None:
    ram = rolled(HERB, 0, (6, 15), (0, 0), "", 30)
    assert ball_of(ram)[1] > 15 * TILE + TILE


def test_a_slow_ball_drops_and_a_fast_one_rattles_over_the_cup() -> None:
    hole = GARDENS[MOSSY].holes[0]
    cup_x, cup_y = hole.centre(hole.cup)
    slow = rolled(MOSSY, 0, (hole.cup[0] - 2, hole.cup[1]), (SLOW + 200, 0), "", 30)
    assert slow[MODE] == SUNK
    fast = placed(MOSSY, 0, cup_x - 6 * SUBPIXELS, cup_y, FAST * 2, 0)
    fast[MODE] = ROLL
    press(fast, "", 4)
    assert fast[MODE] == ROLL and load_ball(fast).vx < FAST * 2


def test_running_out_of_strokes_tees_the_hole_up_again() -> None:
    ram = teed(MOSSY, 0)
    ram[STROKES] = GARDENS[MOSSY].holes[0].par + BUST_OVER_PAR - 1
    press(ram, "LEFT", 64)
    press(ram, "A", 1)
    press(ram, "", 3)
    press(ram, "A", 1)
    until(ram, BUST)
    assert ram[BUSTS] == 1 and not cartridge.won(bytes(ram))
    until(ram, AIM)
    assert ram[STROKES] == 0 and cartridge.level(bytes(ram)) == 0


def test_the_full_run_clears_every_garden_in_order() -> None:
    run = full_run()
    levels = [cartridge.level(ram) for ram in run]
    assert levels == sorted(levels) and levels[-1] == len(GARDENS) - 1
    first_win = next(index for index, ram in enumerate(run) if cartridge.won(ram))
    assert run[first_win][MODE] == CROWNED and run[-1][MODE] == WIN
    assert not any(ram[MODE] == BUST for ram in run)
    assert all(triple(run[-1], SPLITS + index * SPLIT_SIZE) for index in range(len(GARDENS)))
    assert triple(run[-1], TIMER) == triple(run[first_win], TIMER)
    holes = sum(len(garden.holes) for garden in GARDENS)
    assert all(run[-1][CARD + index] for index in range(holes))
