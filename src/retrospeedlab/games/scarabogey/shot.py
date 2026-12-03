from retrospeedlab.games.scarabogey.ball import load_ball, resting, store_ball
from retrospeedlab.games.scarabogey.codes import AIM, CHARGE, DUST, METER, PUTT, ROLL
from retrospeedlab.games.scarabogey.effects import burst, clear_trail, signal
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.layout import (
    BALL_X,
    BALL_Y,
    HEADING,
    LIE_X,
    LIE_Y,
    MODE,
    POWER,
    RISING,
    STROKES,
    TOTAL_STROKES,
)
from retrospeedlab.games.scarabogey.trig import UNIT_SHIFT, cosine, sine, toward
from retrospeedlab.games.scarabogey.tuning import (
    COARSE_TURN,
    DIRECTIONS,
    FINE_TURN,
    POWER_MAX,
    POWER_STEP,
    SPEED_BASE,
    SPEED_PER_POWER,
    SUBPIXEL_SHIFT,
)
from retrospeedlab.games.shared.pad import DOWN, LEFT, RIGHT, UP, A, B
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

TURNS = ((LEFT, -COARSE_TURN), (RIGHT, COARSE_TURN), (UP, -FINE_TURN), (DOWN, FINE_TURN))
DUST_PUFFS = 4
WORD = 0xFFFF


def face_cup(ram: bytearray, hole: Hole) -> None:
    cup_x, cup_y = hole.centre(hole.cup)
    set_word(ram, HEADING, toward(cup_x - triple(ram, BALL_X), cup_y - triple(ram, BALL_Y)))


def place(ram: bytearray, x: int, y: int) -> None:
    store_ball(ram, resting(x, y))
    set_triple(ram, LIE_X, x)
    set_triple(ram, LIE_Y, y)


def turn_aim(ram: bytearray, held: int) -> None:
    turn = sum(step for button, step in TURNS if held & button)
    set_word(ram, HEADING, (word(ram, HEADING) + turn) % DIRECTIONS)


def start_meter(ram: bytearray) -> None:
    ram[POWER], ram[RISING], ram[MODE] = 0, 1, METER
    signal(ram, CHARGE)


def pump(ram: bytearray) -> None:
    if ram[RISING]:
        ram[POWER] = min(POWER_MAX, ram[POWER] + POWER_STEP)
        ram[RISING] = int(ram[POWER] < POWER_MAX)
        return
    ram[POWER] = max(0, ram[POWER] - POWER_STEP)
    ram[RISING] = int(ram[POWER] == 0)


def shot_speed(power: int) -> int:
    return SPEED_BASE + power * SPEED_PER_POWER


def launch(ram: bytearray) -> None:
    ball = load_ball(ram)
    set_triple(ram, LIE_X, ball.x)
    set_triple(ram, LIE_Y, ball.y)
    speed, aim = shot_speed(ram[POWER]), word(ram, HEADING)
    ball = resting(ball.x, ball.y)
    ball.vx, ball.vy = cosine(aim) * speed >> UNIT_SHIFT, sine(aim) * speed >> UNIT_SHIFT
    store_ball(ram, ball)
    ram[STROKES] = min(0xFF, ram[STROKES] + 1)
    set_word(ram, TOTAL_STROKES, min(WORD, word(ram, TOTAL_STROKES) + 1))
    clear_trail(ram)
    burst(ram, ball.x >> SUBPIXEL_SHIFT, ball.y >> SUBPIXEL_SHIFT, DUST, DUST_PUFFS)
    signal(ram, PUTT)
    ram[MODE] = ROLL


def aiming(ram: bytearray, held: int, pressed: int) -> None:
    turn_aim(ram, held)
    if pressed & A:
        start_meter(ram)


def metering(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & B:
        ram[MODE] = AIM
    elif pressed & A:
        launch(ram)
    else:
        pump(ram)
