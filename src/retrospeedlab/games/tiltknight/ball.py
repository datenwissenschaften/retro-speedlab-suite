from dataclasses import dataclass
from math import isqrt

from retrospeedlab.games.shared.ram import Memory, set_word, signed_word, word
from retrospeedlab.games.tiltknight.geometry import Point, outward
from retrospeedlab.games.tiltknight.layout import BALL_VX, BALL_VY, BALL_X, BALL_Y
from retrospeedlab.games.tiltknight.tuning import BOUNCE_SCALE, MAX_SPEED, SUB, UNIT


@dataclass(slots=True)
class Ball:
    x: int
    y: int
    vx: int
    vy: int

    def push(self, spot: Point, reach: int) -> Point | None:
        normal = outward(self.x, self.y, spot, reach)
        if normal is None:
            return None
        self.x, self.y = spot[0] + normal[0] * reach // UNIT, spot[1] + normal[1] * reach // UNIT
        return normal

    def normal_speed(self, normal: Point) -> int:
        return (self.vx * normal[0] + self.vy * normal[1]) // UNIT

    def add(self, normal: Point, change: int) -> None:
        self.vx += change * normal[0] // UNIT
        self.vy += change * normal[1] // UNIT

    def rebound(self, normal: Point, bounce: int) -> int:
        speed = self.normal_speed(normal)
        if speed >= 0:
            return 0
        self.add(normal, -speed - speed * bounce // BOUNCE_SCALE)
        return -speed

    def launch(self, normal: Point, speed: int) -> None:
        current = self.normal_speed(normal)
        if current < speed:
            self.add(normal, speed - current)

    def cap(self) -> None:
        squared = self.vx * self.vx + self.vy * self.vy
        if squared > MAX_SPEED * MAX_SPEED:
            speed = isqrt(squared)
            self.vx, self.vy = self.vx * MAX_SPEED // speed, self.vy * MAX_SPEED // speed

    def speed(self) -> int:
        return max(abs(self.vx), abs(self.vy))


def read_ball(ram: Memory) -> Ball:
    return Ball(word(ram, BALL_X), word(ram, BALL_Y), signed_word(ram, BALL_VX), signed_word(ram, BALL_VY))


def write_ball(ram: bytearray, ball: Ball) -> None:
    set_word(ram, BALL_X, ball.x)
    set_word(ram, BALL_Y, ball.y)
    set_word(ram, BALL_VX, ball.vx)
    set_word(ram, BALL_VY, ball.vy)


def place_ball(ram: bytearray, spot: Point, velocity: Point) -> None:
    write_ball(ram, Ball(spot[0] * SUB, spot[1] * SUB, velocity[0], velocity[1]))


def ball_point(ram: Memory) -> Point:
    return word(ram, BALL_X) // SUB, word(ram, BALL_Y) // SUB
