from retrospeedlab.games.shared.ram import set_word, word
from retrospeedlab.games.tiltknight.ball import Ball
from retrospeedlab.games.tiltknight.bell import touch_bell
from retrospeedlab.games.tiltknight.board import Cells, cell_at
from retrospeedlab.games.tiltknight.codes import BUMP, BUMPER, GATE, KICK, KNOCK, POST, SLING, TARGET
from retrospeedlab.games.tiltknight.effects import signal
from retrospeedlab.games.tiltknight.flippers import rest_on_flippers
from retrospeedlab.games.tiltknight.geometry import Point, Solid, nearest
from retrospeedlab.games.tiltknight.layout import BUMPER_FLASH, BUMPER_SLOTS, BUMPS, TIER
from retrospeedlab.games.tiltknight.stage import at_belfry, current_playfield
from retrospeedlab.games.tiltknight.targets import gate_open, light
from retrospeedlab.games.tiltknight.tuning import (
    BUMPER_KICKS,
    COUNT_LIMIT,
    DRAG_SHIFT,
    FLASH_FRAMES,
    FLIPPER_Y,
    GRAVITIES,
    POST_BOUNCE,
    SLING_KICK,
    SLING_TRIGGER,
    SUB,
    WALL_BOUNCE,
)

MIN_SUBSTEPS = 3
KNOCK_SPEED = 3 * SUB
FLIPPER_ZONE = (FLIPPER_Y - 24) * SUB


def drag(value: int) -> int:
    return value - (value >> DRAG_SHIFT if value >= 0 else -(-value >> DRAG_SHIFT))


def strike(ram: bytearray, ball: Ball, solid: Solid, normal: Point) -> None:
    kind = solid[0]
    if kind == BUMPER:
        ball.launch(normal, BUMPER_KICKS[ram[TIER]])
        ram[BUMPER_FLASH + solid[1] % BUMPER_SLOTS] = FLASH_FRAMES
        set_word(ram, BUMPS, min(COUNT_LIMIT, word(ram, BUMPS) + 1))
        signal(ram, BUMP)
        return
    impact = ball.rebound(normal, POST_BOUNCE if kind == POST else WALL_BOUNCE)
    if kind == TARGET:
        light(ram, solid[1], (ball.x // SUB, ball.y // SUB))
    elif kind == SLING and impact >= SLING_TRIGGER:
        ball.launch(normal, SLING_KICK)
        signal(ram, KICK)
    elif impact >= KNOCK_SPEED:
        signal(ram, KNOCK)


def collide(ram: bytearray, ball: Ball, cells: Cells, opened: bool, belfry: bool) -> None:
    for solid in cells[cell_at(ball.x, ball.y)]:
        if opened and solid[0] == GATE:
            continue
        x, y, _ = nearest(ball.x, ball.y, solid)
        normal = ball.push((x, y), solid[7])
        if normal is not None:
            strike(ram, ball, solid, normal)
            ball.cap()
    if ball.y > FLIPPER_ZONE:
        rest_on_flippers(ram, ball)
    if belfry:
        touch_bell(ram, ball)


def move_ball(ram: bytearray, ball: Ball) -> None:
    cells, opened, belfry = current_playfield(ram).cells, gate_open(ram), at_belfry(ram)
    ball.vx, ball.vy = drag(ball.vx), drag(ball.vy + GRAVITIES[ram[TIER]])
    ball.cap()
    steps = max(MIN_SUBSTEPS, (ball.speed() + SUB - 1) // SUB)
    for step in range(steps):
        ball.x += ball.vx * (step + 1) // steps - ball.vx * step // steps
        ball.y += ball.vy * (step + 1) // steps - ball.vy * step // steps
        collide(ram, ball, cells, opened, belfry)
