from retrospeedlab.games.scarabogey.ball import Ball, load_ball, store_ball
from retrospeedlab.games.scarabogey.codes import (
    ACE,
    AIM,
    BANK_POPUP,
    BOING,
    BUST,
    BUST_BANNER,
    DUST,
    HOLE_BANNER,
    HOP,
    HOP_POPUP,
    LAND,
    LEAF,
    PENALTY_POPUP,
    RESULT_BANNER,
    SINK,
    SPARK,
    SPLASH,
    SPLASH_BANNER,
    SPLOSH,
    SPRAY,
    SUNK,
    TOCK,
)
from retrospeedlab.games.scarabogey.effects import (
    banner,
    burst,
    clear_trail,
    flash,
    mark,
    particle,
    popup,
    shake,
    signal,
)
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.layout import (
    BUSTS,
    HOLE_STATE,
    HOLE_STATE_END,
    HOPS,
    LIE_X,
    LIE_Y,
    MODE,
    MODE_TIMER,
    SPLASHES,
    STROKES,
    TOTAL_PAR,
    TOTAL_STROKES,
)
from retrospeedlab.games.scarabogey.physics import DROWNED, SANK, STOPPED, roll
from retrospeedlab.games.scarabogey.shot import face_cup, place
from retrospeedlab.games.scarabogey.tuning import (
    BUST_FRAMES,
    BUST_OVER_PAR,
    HOP_FRAMES,
    SHAKE_FRAMES,
    SPLASH_FRAMES,
    SUNK_FRAMES,
    TRAIL_EVERY,
)
from retrospeedlab.games.shared.pad import B
from retrospeedlab.games.shared.ram import set_word, triple, word

SPLASH_DROPS = 8
SINK_SPARKS = 10
LEAVES = 5
BYTE = 0xFF
WORD = 0xFFFF


def tee_up(ram: bytearray, hole: Hole) -> None:
    ram[HOLE_STATE:HOLE_STATE_END] = bytes(HOLE_STATE_END - HOLE_STATE)
    place(ram, *hole.centre(hole.tee))
    face_cup(ram, hole)
    clear_trail(ram)
    ram[STROKES], ram[MODE] = 0, AIM
    banner(ram, HOLE_BANNER)


def hop(ram: bytearray, ball: Ball) -> None:
    ball.air, ball.hopped = HOP_FRAMES, 1
    ram[HOPS] = min(BYTE, ram[HOPS] + 1)
    signal(ram, HOP)
    burst(ram, ball.px, ball.py, DUST, 3)
    popup(ram, HOP_POPUP, ball.px, ball.py)


def feedback(ram: bytearray, ball: Ball, events: int) -> None:
    signal(ram, events)
    if events & TOCK:
        particle(ram, ball.px, ball.py, SPARK)
        shake(ram, SHAKE_FRAMES // 4)
    if events & BOING:
        burst(ram, ball.px, ball.py, LEAF, LEAVES)
    if events & LAND:
        burst(ram, ball.px, ball.py, DUST, 2)
    if ball.timer % TRAIL_EVERY == 0:
        mark(ram, ball.px, ball.py, ball.air)


def over_limit(ram: bytearray, hole: Hole) -> bool:
    return ram[STROKES] >= hole.par + BUST_OVER_PAR


def bust(ram: bytearray) -> None:
    ram[BUSTS] = min(BYTE, ram[BUSTS] + 1)
    ram[MODE], ram[MODE_TIMER] = BUST, BUST_FRAMES
    banner(ram, BUST_BANNER)


def next_lie(ram: bytearray, hole: Hole) -> None:
    if over_limit(ram, hole):
        bust(ram)
        return
    face_cup(ram, hole)
    ram[MODE] = AIM


def sink(ram: bytearray, hole: Hole, ball: Ball) -> None:
    set_word(ram, TOTAL_PAR, min(WORD, word(ram, TOTAL_PAR) + hole.par))
    burst(ram, ball.px, ball.py, SPARK, SINK_SPARKS)
    signal(ram, ACE if ram[STROKES] == 1 else SINK)
    if ram[STROKES] == 1:
        flash(ram)
        shake(ram, SHAKE_FRAMES)
    if ball.bounces:
        popup(ram, BANK_POPUP, ball.px, ball.py)
    banner(ram, RESULT_BANNER)
    ram[MODE], ram[MODE_TIMER] = SUNK, SUNK_FRAMES


def splash(ram: bytearray, ball: Ball) -> None:
    ram[STROKES] = min(BYTE, ram[STROKES] + 1)
    set_word(ram, TOTAL_STROKES, min(WORD, word(ram, TOTAL_STROKES) + 1))
    ram[SPLASHES] = min(BYTE, ram[SPLASHES] + 1)
    burst(ram, ball.px, ball.py, SPRAY, SPLASH_DROPS)
    popup(ram, PENALTY_POPUP, ball.px, ball.py)
    signal(ram, SPLOSH)
    banner(ram, SPLASH_BANNER)
    ram[MODE], ram[MODE_TIMER] = SPLASH, SPLASH_FRAMES


def rolling(ram: bytearray, hole: Hole, pressed: int) -> None:
    ball = load_ball(ram)
    if pressed & B and not ball.air and not ball.hopped and ball.speed():
        hop(ram, ball)
    outcome, events = roll(hole, ball)
    store_ball(ram, ball)
    feedback(ram, ball, events)
    if outcome == SANK:
        sink(ram, hole, ball)
    elif outcome == DROWNED:
        splash(ram, ball)
    elif outcome == STOPPED:
        next_lie(ram, hole)


def back_to_lie(ram: bytearray, hole: Hole) -> None:
    place(ram, triple(ram, LIE_X), triple(ram, LIE_Y))
    next_lie(ram, hole)
