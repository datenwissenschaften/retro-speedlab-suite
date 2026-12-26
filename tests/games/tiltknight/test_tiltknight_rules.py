import random
from math import isqrt

from retrospeedlab.games.shared.ram import set_word, word
from retrospeedlab.games.tiltknight import cartridge
from retrospeedlab.games.tiltknight.ball import ball_point, place_ball, read_ball
from retrospeedlab.games.tiltknight.bell import wake_bell
from retrospeedlab.games.tiltknight.codes import BUMPER, DROP, FINALE, GATE, INTRO, LIFT, PLAY, PLUNGE
from retrospeedlab.games.tiltknight.flippers import TOP_ANGLE, UP_STEPS
from retrospeedlab.games.tiltknight.geometry import nearest
from retrospeedlab.games.tiltknight.layout import (
    BELL_FLASH,
    BELL_HP,
    BELL_X,
    BUMPS,
    FLOOR,
    FLOOR_LIT,
    LEFT_ANGLE,
    LIFT_CALLED,
    LIT,
    MODE,
    MODE_TIMER,
    NUDGE_WAIT,
    NUDGES,
    STALL,
    TILT_LOCK,
    TOP_FLOOR,
)
from retrospeedlab.games.tiltknight.stage import campaign_playfield, current_playfield
from retrospeedlab.games.tiltknight.tables import BELFRY_FLOOR, TABLES
from retrospeedlab.games.tiltknight.targets import gate_open
from retrospeedlab.games.tiltknight.transitions import begin_floor
from retrospeedlab.games.tiltknight.tuning import (
    BELL_MAX_HP,
    BELL_PHASE,
    BELL_Y,
    CAR_FRAMES,
    COUNT_LIMIT,
    DROP_FRAMES,
    FIELD_LEFT,
    FIELD_RIGHT,
    FIELD_TOP,
    LEFT_PIVOT,
    MAX_SPEED,
    STALL_FRAMES,
    SUB,
    TILT_LOCK_FRAMES,
)
from tests.games.tiltknight.clearance import open_around_every_shield, open_lift
from tests.games.tiltknight.helpers import booted, press, skip_story, tap

RANDOM_FRAMES = 2400
RANDOM_SEED = 7
PRESS_CHOICES = ("", "", "LEFT", "A", "LEFT+A", "B")
WALL_TOLERANCE = SUB * 3 // 2
CRADLE_FRAMES = 900
CRADLE_REACH = 12
SETTLE_LIMIT = 400


def on_floor(floor: int) -> bytearray:
    ram = booted(False)
    press(ram, "START", 1)
    ram[FLOOR], ram[TOP_FLOOR] = floor, floor
    if floor == BELFRY_FLOOR:
        wake_bell(ram)
    begin_floor(ram)
    ram[MODE], ram[MODE_TIMER] = PLAY, 0
    return ram


def deepest_overlap(ram: bytearray) -> int:
    ball = read_ball(ram)
    opened = gate_open(ram)
    worst = 0
    for shape in current_playfield(ram).table.every_shape():
        solid = shape.solid()
        if opened and solid[0] == GATE:
            continue
        x, y, _ = nearest(ball.x, ball.y, solid)
        worst = max(worst, solid[7] - isqrt((ball.x - x) ** 2 + (ball.y - y) ** 2))
    return worst


def test_the_ball_never_leaves_the_field_or_sinks_into_a_wall() -> None:
    noise = random.Random(RANDOM_SEED)
    for floor in range(len(TABLES)):
        ram = on_floor(floor)
        for _ in range(RANDOM_FRAMES):
            press(ram, noise.choice(PRESS_CHOICES), 1)
            if ram[MODE] != PLAY:
                ram = on_floor(floor)
                continue
            x, y = ball_point(ram)
            assert FIELD_LEFT <= x <= FIELD_RIGHT and FIELD_TOP <= y, (floor, x, y)
            assert deepest_overlap(ram) <= WALL_TOLERANCE, (floor, x, y)


def test_a_ball_at_top_speed_bounces_off_the_walls() -> None:
    for spot, velocity in (((60, 120), (-MAX_SPEED, 0)), ((190, 120), (MAX_SPEED, 0)), ((122, 40), (0, -MAX_SPEED))):
        ram = on_floor(0)
        place_ball(ram, spot, velocity)
        press(ram, "", 6)
        x, y = ball_point(ram)
        assert FIELD_LEFT < x < 200 and FIELD_TOP < y, spot


def test_a_closed_lift_turns_the_ball_away_and_an_open_one_takes_it() -> None:
    table = TABLES[0]
    assert table.ramp is not None
    (x1, y1), (x2, y2) = table.ramp.gate.start, table.ramp.gate.end
    sensor = table.ramp.sensor
    inside = (sensor[0] + sensor[2]) // 2, (sensor[1] + sensor[3]) // 2
    closed = on_floor(0)
    place_ball(closed, inside, (0, 0))
    press(closed, "", 1)
    assert closed[MODE] == PLAY

    opened = on_floor(0)
    opened[LIT] = campaign_playfield(0).full
    place_ball(opened, inside, (0, 0))
    press(opened, "", 1)
    assert opened[MODE] == PLAY and opened[LIFT_CALLED] and read_ball(opened).vx < 0
    press(opened, "", 1)
    assert opened[MODE] == PLAY
    place_ball(opened, inside, (0, 0))
    press(opened, "", 1)
    assert opened[MODE] == PLAY
    press(opened, "", CAR_FRAMES)
    place_ball(opened, inside, (0, 0))
    press(opened, "", 1)
    assert opened[MODE] == LIFT

    mouth = (x1 + x2) // 2, (y1 + y2) // 2 + 10
    blocked = on_floor(0)
    place_ball(blocked, mouth, ((inside[0] - mouth[0]) * 4, (inside[1] - mouth[1]) * 4))
    for _ in range(SETTLE_LIMIT):
        press(blocked, "", 1)
        if blocked[MODE] != PLAY:
            break
        assert ball_point(blocked)[1] > min(y1, y2) - 2
    assert blocked[MODE] != LIFT


def test_a_shield_lights_once() -> None:
    ram = on_floor(0)
    spot = TABLES[0].shapes[2]
    assert spot.kind != BUMPER
    middle = (spot.bounds()[0] + spot.bounds()[2]) // 2, (spot.bounds()[1] + spot.bounds()[3]) // 2 + 6
    for _ in range(2):
        place_ball(ram, middle, (0, -MAX_SPEED // 2))
        press(ram, "", 4)
    assert ram[LIT] == 1


def test_a_drain_drops_one_floor_and_keeps_the_shields() -> None:
    ram = on_floor(2)
    ram[FLOOR_LIT + 1] = 0b101
    ram[LIT] = 0b11
    place_ball(ram, (122, 236), (0, MAX_SPEED // 2))
    press(ram, "", 2)
    assert ram[MODE] == DROP
    press(ram, "", DROP_FRAMES)

    assert ram[MODE] == INTRO and ram[FLOOR] == 1 and ram[TOP_FLOOR] == 2
    assert ram[LIT] == 0b101 and ram[FLOOR_LIT + 2] == 0b11


def test_a_drain_on_the_first_floor_returns_to_the_launcher() -> None:
    ram = on_floor(0)
    place_ball(ram, (122, 236), (0, MAX_SPEED // 2))
    press(ram, "", 2 + DROP_FRAMES)

    assert ram[MODE] == PLUNGE and ram[FLOOR] == 0


def test_quick_nudges_tilt_and_lock_the_flippers() -> None:
    ram = on_floor(0)
    place_ball(ram, (122, 60), (0, 0))
    for _ in range(4):
        tap(ram, "B")
        press(ram, "", ram[NUDGE_WAIT])
    assert ram[TILT_LOCK] and word(ram, NUDGES) == 3
    press(ram, "LEFT", 4)
    assert ram[LEFT_ANGLE] == 0
    press(ram, "", TILT_LOCK_FRAMES)
    assert not ram[TILT_LOCK]
    ram[MODE] = PLAY
    place_ball(ram, (122, 60), (0, 0))
    press(ram, "LEFT", 4)
    assert ram[LEFT_ANGLE] == TOP_ANGLE


def test_a_nudge_waits_for_its_cooldown() -> None:
    ram = on_floor(0)
    place_ball(ram, (122, 60), (0, 0))
    tap(ram, "B")
    tap(ram, "B")
    assert word(ram, NUDGES) == 1


def test_flippers_swing_up_in_two_frames() -> None:
    ram = on_floor(0)
    press(ram, "LEFT", 1)
    assert ram[LEFT_ANGLE] == UP_STEPS
    press(ram, "LEFT", 1)
    assert ram[LEFT_ANGLE] == TOP_ANGLE


def test_a_held_flipper_cradles_the_ball() -> None:
    ram = on_floor(0)
    place_ball(ram, (LEFT_PIVOT + 10, 180), (0, 0))
    press(ram, "LEFT", CRADLE_FRAMES)
    x, _ = ball_point(ram)

    assert ram[MODE] == PLAY and abs(x - LEFT_PIVOT) < CRADLE_REACH and read_ball(ram).speed() < SUB


def test_a_weak_plunge_rolls_back_to_the_launcher() -> None:
    ram = booted(False)
    skip_story(ram)
    press(ram, "DOWN", 2)
    press(ram, "", 1)
    assert ram[MODE] == PLAY
    for _ in range(SETTLE_LIMIT):
        press(ram, "", 1)
        if ram[MODE] == PLUNGE:
            break
    assert ram[MODE] == PLUNGE


def test_a_stalled_ball_is_kicked_free() -> None:
    ram = on_floor(0)
    place_ball(ram, (122, 120), (0, 0))
    ram[STALL] = STALL_FRAMES - 1
    press(ram, "", 1)

    assert read_ball(ram).vy < 0 and not ram[STALL]


def ring(ram: bytearray) -> None:
    place_ball(ram, (ram[BELL_X], BELL_Y + 18), (0, -MAX_SPEED // 2))
    press(ram, "", 3)
    ram[BELL_FLASH] = 0


def test_a_guarded_bell_takes_no_hit_and_its_guard_returns_every_phase() -> None:
    ram = on_floor(BELFRY_FLOOR)
    ring(ram)
    assert ram[BELL_HP] == BELL_MAX_HP
    for _ in range(BELL_PHASE):
        ram[LIT] = campaign_playfield(BELFRY_FLOOR).full
        ring(ram)
    assert ram[BELL_HP] == BELL_MAX_HP - BELL_PHASE and not ram[LIT]


def test_the_bell_takes_one_hit_per_ring_and_falls() -> None:
    ram = on_floor(BELFRY_FLOOR)
    ram[LIT] = campaign_playfield(BELFRY_FLOOR).full
    hp = ram[BELL_HP]
    place_ball(ram, (ram[BELL_X], BELL_Y + 18), (0, -MAX_SPEED // 2))
    press(ram, "", 3)
    assert ram[BELL_HP] == hp - 1 and ram[BELL_FLASH]
    place_ball(ram, (ram[BELL_X], BELL_Y + 18), (0, -MAX_SPEED // 2))
    press(ram, "", 3)
    assert ram[BELL_HP] == hp - 1

    ram[BELL_HP], ram[BELL_FLASH], ram[LIT] = 1, 0, campaign_playfield(BELFRY_FLOOR).full
    place_ball(ram, (ram[BELL_X], BELL_Y + 18), (0, -MAX_SPEED // 2))
    press(ram, "", 3)
    assert ram[MODE] == FINALE and cartridge.won(bytes(ram))


def test_counters_stop_at_their_limit() -> None:
    ram = on_floor(0)
    set_word(ram, BUMPS, COUNT_LIMIT)
    bumper = TABLES[0].shapes[0]
    assert bumper.kind == BUMPER
    left, top, right, _ = bumper.bounds()
    place_ball(ram, ((left + right) // 2, top - 4), (0, MAX_SPEED // 2))
    press(ram, "", 3)

    assert word(ram, BUMPS) == COUNT_LIMIT


def test_every_floor_leaves_room_around_its_shields_and_its_lift() -> None:
    for table in TABLES:
        assert open_around_every_shield(table) and open_lift(table), table.name
