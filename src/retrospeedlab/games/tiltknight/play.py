from math import isqrt

from retrospeedlab.games.shared.pad import DOWN, LEFT, A
from retrospeedlab.games.tiltknight.ball import Ball, read_ball, write_ball
from retrospeedlab.games.tiltknight.bell import step_bell
from retrospeedlab.games.tiltknight.board import Box, Ramp
from retrospeedlab.games.tiltknight.codes import CALL_BANNER, CHARGE, OPENED, PLAY, PLUNGED
from retrospeedlab.games.tiltknight.effects import banner, signal
from retrospeedlab.games.tiltknight.flippers import swing
from retrospeedlab.games.tiltknight.layout import BELL_HP, LIFT_CALLED, MODE_TIMER, PLUNGER, STALL
from retrospeedlab.games.tiltknight.motion import move_ball
from retrospeedlab.games.tiltknight.nudge import nudge, tilted
from retrospeedlab.games.tiltknight.stage import at_belfry, current_table
from retrospeedlab.games.tiltknight.targets import gate_open
from retrospeedlab.games.tiltknight.transitions import bell_fallen, drained, lifted, seat, switch
from retrospeedlab.games.tiltknight.tuning import (
    BYTE_LIMIT,
    CALL_KICK,
    CAR_FRAMES,
    DRAIN_Y,
    FIELD_MIDDLE,
    LANE_LEFT,
    PLUNGE_BASE,
    PLUNGE_CHARGE,
    PLUNGE_GAIN,
    PLUNGER_X,
    PLUNGER_Y,
    SEAT_Y,
    STALL_FRAMES,
    STALL_KICK,
    STALL_SPEED,
    SUB,
)

FLIPPER_BUTTONS = LEFT | A
CHARGE_EVERY = 8
CALL_CENTER = 8
CALL_OUT = 12
CAR_HERE = 1


def inside(ball: Ball, box: Box) -> bool:
    return box[0] * SUB <= ball.x <= box[2] * SUB and box[1] * SUB <= ball.y <= box[3] * SUB


def unstick(ram: bytearray, ball: Ball, held: int) -> None:
    if ball.speed() >= STALL_SPEED or held & FLIPPER_BUTTONS:
        ram[STALL] = 0
        return
    ram[STALL] = min(BYTE_LIMIT, ram[STALL] + 1)
    if ram[STALL] >= STALL_FRAMES:
        ram[STALL] = 0
        ball.vx, ball.vy = (STALL_KICK if ball.x < FIELD_MIDDLE * SUB else -STALL_KICK) // 2, -STALL_KICK


def call_lift(ram: bytearray, ball: Ball, ramp: Ramp) -> None:
    mouth, back = ramp.gate.middle(), ramp.walls[2].middle()
    dx, dy = mouth[0] - back[0], mouth[1] - back[1]
    length = isqrt(dx * dx + dy * dy)
    spot = mouth[0] + dx * CALL_OUT // length, mouth[1] + dy * CALL_OUT // length
    side = 1 if mouth[0] > FIELD_MIDDLE + CALL_CENTER else -1
    ball.x, ball.y, ball.vx, ball.vy = spot[0] * SUB, spot[1] * SUB, side * CALL_KICK, 0
    write_ball(ram, ball)
    ram[LIFT_CALLED] = CAR_FRAMES
    signal(ram, OPENED)
    banner(ram, CALL_BANNER, 0)


def settle(ram: bytearray, ball: Ball) -> None:
    ramp = current_table(ram).ramp
    if ramp is not None and gate_open(ram) and inside(ball, ramp.sensor):
        if ram[LIFT_CALLED] == CAR_HERE:
            lifted(ram)
        elif not ram[LIFT_CALLED]:
            call_lift(ram, ball, ramp)
    elif ball.x >= LANE_LEFT * SUB and ball.y >= SEAT_Y * SUB and ball.vy >= 0:
        seat(ram, 0)
    elif ball.y >= DRAIN_Y * SUB:
        drained(ram, (ball.x // SUB, DRAIN_Y))


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    ram[LIFT_CALLED] = max(min(CAR_HERE, ram[LIFT_CALLED]), ram[LIFT_CALLED] - 1)
    ball = read_ball(ram)
    swing(ram, ball, held, tilted(ram))
    nudge(ram, ball, pressed)
    move_ball(ram, ball)
    unstick(ram, ball, held)
    write_ball(ram, ball)
    if at_belfry(ram):
        step_bell(ram)
        if not ram[BELL_HP]:
            bell_fallen(ram)
            return
    settle(ram, ball)


def update_plunge(ram: bytearray, held: int, pressed: int) -> None:
    ball = read_ball(ram)
    swing(ram, ball, held, tilted(ram))
    write_ball(ram, ball)
    if held & DOWN:
        ram[PLUNGER] = min(PLUNGE_CHARGE, ram[PLUNGER] + 1)
        if ram[PLUNGER] % CHARGE_EVERY == 0:
            signal(ram, CHARGE)
        return
    if not ram[PLUNGER]:
        return
    speed = PLUNGE_BASE + ram[PLUNGER] * PLUNGE_GAIN
    write_ball(ram, Ball(PLUNGER_X * SUB, PLUNGER_Y * SUB, 0, -speed))
    ram[PLUNGER] = 0
    signal(ram, PLUNGED)
    switch(ram, PLAY, 0)


def update_intro(ram: bytearray, held: int, pressed: int) -> None:
    ball = read_ball(ram)
    swing(ram, ball, held, tilted(ram))
    if not ram[MODE_TIMER]:
        switch(ram, PLAY, 0)
