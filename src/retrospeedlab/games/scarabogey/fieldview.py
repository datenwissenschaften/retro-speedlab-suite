import pyxel

from retrospeedlab.games.scarabogey.camera import animated_tiles
from retrospeedlab.games.scarabogey.codes import SLOPE_DOWN, SLOPE_LEFT, SLOPE_RIGHT, SLOPE_UP, WATER
from retrospeedlab.games.scarabogey.ground import ground_image, scatter
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.palette import CREAM, GOLD, INK, NIGHT, RED, SKY
from retrospeedlab.games.scarabogey.themes import THEMES
from retrospeedlab.games.scarabogey.tuning import HUD_HEIGHT, SCREEN_WIDTH, TILE, VIEW_HEIGHT

CHEVRONS = {
    SLOPE_UP: ((-2, 1), (0, -1), (2, 1)),
    SLOPE_DOWN: ((-2, -1), (0, 1), (2, -1)),
    SLOPE_LEFT: ((1, -2), (-1, 0), (1, 2)),
    SLOPE_RIGHT: ((-1, -2), (1, 0), (-1, 2)),
}
DRIFT = {SLOPE_UP: (0, -1), SLOPE_DOWN: (0, 1), SLOPE_LEFT: (-1, 0), SLOPE_RIGHT: (1, 0)}
SLOPE_SPEED = 6
SLOPE_SWEEP = 4
RIPPLE_SPEED = 10
POLE = 14
PENNANT = 7


def draw_ground(hole: Hole, left: int, top: int) -> None:
    pyxel.blt(left, HUD_HEIGHT, ground_image(hole), 0, top, SCREEN_WIDTH, VIEW_HEIGHT)


def draw_chevron(kind: int, x: int, y: int, color: int) -> None:
    first, middle, last = CHEVRONS[kind]
    pyxel.line(x + first[0], y + first[1], x + middle[0], y + middle[1], color)
    pyxel.line(x + middle[0], y + middle[1], x + last[0], y + last[1], color)


def draw_motion(hole: Hole, frame: int, left: int, top: int) -> None:
    arrow = THEMES[hole.theme].arrow
    for column, row, kind in animated_tiles(hole):
        y = row * TILE - top + HUD_HEIGHT
        if y < HUD_HEIGHT - TILE or y > HUD_HEIGHT + VIEW_HEIGHT:
            continue
        x = column * TILE + left
        if kind == WATER:
            if scatter(column, row, 30) < 90:
                shift = (frame // RIPPLE_SPEED + column) % 5
                pyxel.line(x + shift, y + 5, x + shift + 2, y + 5, SKY)
            continue
        phase = (frame // SLOPE_SPEED + column + row) % SLOPE_SWEEP - SLOPE_SWEEP // 2
        dx, dy = DRIFT[kind]
        draw_chevron(kind, x + TILE // 2 + dx * phase, y + TILE // 2 + dy * phase, arrow)


def draw_flag(hole: Hole, frame: int, left: int, top: int) -> None:
    x = hole.cup[0] * TILE + TILE // 2 + left
    y = hole.cup[1] * TILE + TILE // 2 - top + HUD_HEIGHT
    wave = frame // 10 % 2
    pyxel.line(x + 1, y - 1, x + 1, y - POLE, CREAM)
    pyxel.tri(x + 2, y - POLE, x + 2, y - POLE + 6, x + 2 + PENNANT + wave, y - POLE + 3 - wave, RED)
    pyxel.pset(x + 1, y - POLE - 1, GOLD)


def draw_offscreen_flag(hole: Hole, frame: int, top: int) -> None:
    y = hole.cup[1] * TILE - top
    if 0 <= y < VIEW_HEIGHT:
        return
    x = hole.cup[0] * TILE + TILE // 2
    edge = HUD_HEIGHT + 3 if y < 0 else HUD_HEIGHT + VIEW_HEIGHT - 4
    tip = -3 if y < 0 else 3
    color = GOLD if frame // 15 % 2 else CREAM
    pyxel.tri(x - 4, edge, x + 4, edge, x, edge + tip, color)
    pyxel.rectb(x - 5, edge - 2 if y < 0 else edge - 1, 11, 4, NIGHT)
    pyxel.pset(x, edge, INK)
