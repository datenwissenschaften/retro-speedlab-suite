from dataclasses import dataclass
from math import isqrt

from retrospeedlab.games.scarabogey.layout import (
    AIR,
    BALL_X,
    BALL_Y,
    BOUNCES,
    HOPPED,
    ODOMETER,
    ROLL_TIMER,
    VELOCITY_X,
    VELOCITY_Y,
)
from retrospeedlab.games.scarabogey.tuning import SUBPIXEL_SHIFT
from retrospeedlab.games.shared.ram import Memory, set_triple, set_word, signed_word, triple, word

BYTE = 0xFF
WORD = 0xFFFF


@dataclass(slots=True)
class Ball:
    x: int
    y: int
    vx: int
    vy: int
    air: int
    hopped: int
    timer: int
    bounces: int
    odometer: int

    @property
    def px(self) -> int:
        return self.x >> SUBPIXEL_SHIFT

    @property
    def py(self) -> int:
        return self.y >> SUBPIXEL_SHIFT

    def speed(self) -> int:
        return isqrt(self.vx * self.vx + self.vy * self.vy)


def load_ball(ram: Memory) -> Ball:
    return Ball(
        x=triple(ram, BALL_X),
        y=triple(ram, BALL_Y),
        vx=signed_word(ram, VELOCITY_X),
        vy=signed_word(ram, VELOCITY_Y),
        air=ram[AIR],
        hopped=ram[HOPPED],
        timer=word(ram, ROLL_TIMER),
        bounces=ram[BOUNCES],
        odometer=ram[ODOMETER],
    )


def store_ball(ram: bytearray, ball: Ball) -> None:
    set_triple(ram, BALL_X, ball.x)
    set_triple(ram, BALL_Y, ball.y)
    set_word(ram, VELOCITY_X, ball.vx)
    set_word(ram, VELOCITY_Y, ball.vy)
    ram[AIR], ram[HOPPED] = min(BYTE, ball.air), min(1, ball.hopped)
    set_word(ram, ROLL_TIMER, min(WORD, ball.timer))
    ram[BOUNCES], ram[ODOMETER] = min(BYTE, ball.bounces), ball.odometer & BYTE


def resting(x: int, y: int) -> Ball:
    return Ball(x=x, y=y, vx=0, vy=0, air=0, hopped=0, timer=0, bounces=0, odometer=0)
