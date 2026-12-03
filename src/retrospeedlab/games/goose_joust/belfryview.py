import pyxel

from retrospeedlab.games.goose_joust.arenas import Arena
from retrospeedlab.games.goose_joust.bell import PIVOT_X, PIVOT_Y, bell_center, toll_age, toll_warning
from retrospeedlab.games.goose_joust.draw import faded, glow, solid
from retrospeedlab.games.goose_joust.palette import BARK, BEAK, GOLD, INK, MIST, NIGHT, PLUM, ROSE, STONE, WHITE, WOOD
from retrospeedlab.games.goose_joust.props import beam, plank
from retrospeedlab.games.goose_joust.tuning import ARENA_HEIGHT, ARENA_WIDTH

BRICK_W, BRICK_H = 16, 8
WINDOWS = (34, 222)
WINDOW_TOP, WINDOW_HALF, WINDOW_TALL = 96, 13, 44
WAVE_FRAMES, WAVE_STEP = 36, 4
SHAKE_EVERY = 2


def bricks() -> None:
    pyxel.rect(0, 0, ARENA_WIDTH, ARENA_HEIGHT, STONE)
    for row, y in enumerate(range(0, ARENA_HEIGHT, BRICK_H)):
        pyxel.line(0, y, ARENA_WIDTH, y, NIGHT)
        for x in range(row % 2 * BRICK_W // 2, ARENA_WIDTH, BRICK_W):
            pyxel.line(x, y, x, y + BRICK_H - 1, NIGHT)
            pyxel.line(x + 1, y + 1, x + 4, y + 1, MIST)
    faded(0.5)
    pyxel.rect(0, 0, ARENA_WIDTH, 40, NIGHT)
    pyxel.rect(0, 0, 20, ARENA_HEIGHT, NIGHT)
    pyxel.rect(ARENA_WIDTH - 20, 0, 20, ARENA_HEIGHT, NIGHT)
    solid()


def window(x: int, time: int) -> None:
    pyxel.circ(x, WINDOW_TOP, WINDOW_HALF + 3, INK)
    pyxel.rect(x - WINDOW_HALF - 3, WINDOW_TOP, WINDOW_HALF * 2 + 7, WINDOW_TALL + 3, INK)
    pyxel.circ(x, WINDOW_TOP, WINDOW_HALF, PLUM)
    pyxel.rect(x - WINDOW_HALF, WINDOW_TOP, WINDOW_HALF * 2 + 1, WINDOW_TALL, PLUM)
    faded(0.5)
    pyxel.rect(x - WINDOW_HALF, WINDOW_TOP + WINDOW_TALL // 2, WINDOW_HALF * 2 + 1, WINDOW_TALL // 2, ROSE)
    solid()
    pyxel.circ(x - 4, WINDOW_TOP + 2, 4, WHITE)
    pyxel.line(x, WINDOW_TOP - WINDOW_HALF, x, WINDOW_TOP + WINDOW_TALL, STONE)
    pyxel.line(x - WINDOW_HALF, WINDOW_TOP + 14, x + WINDOW_HALF, WINDOW_TOP + 14, STONE)
    if time // 40 % 7 == 0:
        pyxel.pset(x + 6, WINDOW_TOP + 26 - time // 40 % 3, INK)


def draw_bell(time: int, frame: int) -> None:
    x, y = bell_center(time)
    if toll_warning(time) and frame % SHAKE_EVERY:
        x += 1 if frame % 4 else -1
    pyxel.line(PIVOT_X, PIVOT_Y, x, y - 12, WOOD)
    pyxel.line(PIVOT_X + 1, PIVOT_Y, x + 1, y - 12, BARK)
    if toll_warning(time):
        glow(x, y, 22, GOLD, 0.2 + 0.2 * (frame // 4 % 2))
    pyxel.tri(x - 15, y + 10, x + 15, y + 10, x, y - 14, BEAK)
    pyxel.rect(x - 9, y - 12, 19, 18, BEAK)
    pyxel.circ(x, y - 10, 9, BEAK)
    pyxel.rect(x - 16, y + 9, 33, 4, GOLD)
    pyxel.line(x - 6, y - 14, x - 9, y + 8, GOLD)
    pyxel.line(x - 5, y - 14, x - 8, y + 8, WHITE)
    pyxel.circ(x + (time // 6 % 3 - 1) * 3, y + 13, 3, BARK)


def toll_wave(time: int) -> None:
    age = toll_age(time)
    if age >= WAVE_FRAMES:
        return
    x, y = bell_center(time)
    faded(1.0 - age / WAVE_FRAMES)
    pyxel.circb(x, y, 16 + age * WAVE_STEP, GOLD)
    pyxel.circb(x, y, 12 + age * WAVE_STEP, WHITE)
    solid()


def draw_belfry_back(arena: Arena, time: int, frame: int) -> None:
    bricks()
    for x in WINDOWS:
        window(x, time)
    pyxel.rect(PIVOT_X - 40, 0, 81, PIVOT_Y + 2, BARK)
    pyxel.line(PIVOT_X - 40, PIVOT_Y + 2, PIVOT_X + 40, PIVOT_Y + 2, WOOD)
    for ledge in arena.ledges[1:]:
        beam(ledge)
    plank(arena.ledges[0], 0)
    pyxel.rect(0, arena.ledges[0].top + 5, ARENA_WIDTH, ARENA_HEIGHT, BARK)
    draw_bell(time, frame)


def draw_belfry_front(arena: Arena, time: int, frame: int) -> None:
    toll_wave(time)
    faded(0.25)
    pyxel.line(0, 0, ARENA_WIDTH, 0, MIST)
    solid()
