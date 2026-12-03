import math

import pyxel

from retrospeedlab.games.scarabogey.ball import Ball, load_ball
from retrospeedlab.games.scarabogey.codes import AIM, CROWNED, GROUND_SOLID, METER, SUNK
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.layout import FRAME, HEADING, MODE, POWER
from retrospeedlab.games.scarabogey.palette import CLEAR_KEY, CREAM, GOLD, INK, LIME, NIGHT, RED, SAND, STONE
from retrospeedlab.games.scarabogey.sheet import spot
from retrospeedlab.games.scarabogey.trig import UNIT, cosine, sine
from retrospeedlab.games.scarabogey.tuning import HOP_FRAMES, HOP_HEIGHT, HUD_HEIGHT, POWER_MAX
from retrospeedlab.games.shared.ram import Memory, word

GUIDE_DOTS = 12
GUIDE_GAP = 6
METER_HEIGHT = 26
METER_WIDTH = 5
METER_COLORS = ((POWER_MAX // 3, LIME), (POWER_MAX * 2 // 3, GOLD), (POWER_MAX + 1, RED))
RIDER_LIFT = 13
STRIDE = 4


def lift(ball: Ball) -> int:
    if not ball.air:
        return 0
    progress = ball.air / HOP_FRAMES
    return round(math.sin(progress * math.pi) * HOP_HEIGHT)


def screen_point(ball: Ball, left: int, top: int) -> tuple[int, int]:
    return ball.px + left, ball.py - top + HUD_HEIGHT


def draw_guide(ram: Memory, hole: Hole, ball: Ball, left: int, top: int) -> None:
    heading = word(ram, HEADING)
    x, y = screen_point(ball, left, top)
    for dot in range(1, GUIDE_DOTS + 1):
        reach = dot * GUIDE_GAP
        dx, dy = cosine(heading) * reach // UNIT, sine(heading) * reach // UNIT
        if hole.kind_at(ball.px + dx, ball.py + dy) in GROUND_SOLID:
            break
        color = CREAM if (dot + ram[FRAME] // 4) % 3 else GOLD
        pyxel.rect(x + dx, y + dy, 2 if dot % 2 else 1, 2 if dot % 2 else 1, color)


def meter_color(power: int) -> int:
    return next(color for limit, color in METER_COLORS if power < limit)


def draw_meter(ram: Memory, ball: Ball, left: int, top: int) -> None:
    x, y = screen_point(ball, left, top)
    side = -14 if cosine(word(ram, HEADING)) > 0 else 9
    box_x, box_y = x + side, y - METER_HEIGHT // 2
    fill = ram[POWER] * (METER_HEIGHT - 2) // POWER_MAX
    pyxel.rect(box_x - 1, box_y - 1, METER_WIDTH + 2, METER_HEIGHT + 2, INK)
    pyxel.rect(box_x, box_y, METER_WIDTH, METER_HEIGHT, NIGHT)
    pyxel.rect(box_x + 1, box_y + METER_HEIGHT - 1 - fill, METER_WIDTH - 2, fill, meter_color(ram[POWER]))


def draw_rider(ram: Memory, ball: Ball, x: int, y: int) -> None:
    name = "KessaHop" if ball.air else "Kessa"
    if not ball.air and (ball.vx or ball.vy) and ball.odometer // STRIDE % 2:
        name = "KessaStride"
    facing_left = ball.vx < 0 or (not ball.vx and cosine(word(ram, HEADING)) < 0)
    placement = spot(name)
    width = -placement.width if facing_left else placement.width
    pyxel.blt(x - placement.width // 2, y - RIDER_LIFT, 0, placement.x, placement.y, width, placement.height, CLEAR_KEY)


def draw_ball(ram: Memory, hole: Hole, left: int, top: int) -> None:
    ball = load_ball(ram)
    if ram[MODE] in (SUNK, CROWNED):
        return
    if ram[MODE] in (AIM, METER):
        draw_guide(ram, hole, ball, left, top)
    x, y = screen_point(ball, left, top)
    height = lift(ball)
    pyxel.elli(x - 4, y + 1, 9, 3, NIGHT)
    pyxel.circ(x, y - height, 3, CREAM)
    pyxel.pset(x - 1, y - height - 1, SAND if ball.odometer % 2 else STONE)
    draw_rider(ram, ball, x, y - height - 3)
    if ram[MODE] == METER:
        draw_meter(ram, ball, left, top)
