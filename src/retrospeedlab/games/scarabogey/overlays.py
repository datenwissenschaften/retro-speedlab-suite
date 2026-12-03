import math

import pyxel

from retrospeedlab.games.scarabogey.camera import camera_top
from retrospeedlab.games.scarabogey.codes import BUST_BANNER, HOLE_BANNER, RESULT_BANNER, SPLASH_BANNER
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.hud import hole_place
from retrospeedlab.games.scarabogey.layout import BALL_Y, BANNER, BANNER_TIMER, ENDLESS, FRAME, MODE_TIMER, STROKES
from retrospeedlab.games.scarabogey.palette import CREAM, GOLD, INK, LIME, NIGHT, RED, SKY, TEAL
from retrospeedlab.games.scarabogey.sheet import FONT
from retrospeedlab.games.scarabogey.tuning import (
    BANNER_FRAMES,
    CROWNED_FRAMES,
    HUD_HEIGHT,
    SCREEN_WIDTH,
    SUBPIXEL_SHIFT,
)
from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import Memory, triple

BANNER_HIGH = 22
BANNER_LOW = 204
SPLIT_Y = 128
LINE_GAP = 9
RESULTS = {-3: ("ALBATROSS!", GOLD), -2: ("EAGLE!", GOLD), -1: ("BIRDIE!", LIME), 0: ("PAR", SKY)}
BOGEYS = {1: ("SCARABOGEY!", CREAM), 2: ("DOUBLE BOGEY", RED)}
CONFETTI = (GOLD, RED, SKY, LIME, CREAM, TEAL)
CONFETTI_PIECES = 48


def result(strokes: int, par: int) -> tuple[str, int]:
    if strokes == 1:
        return "HOLE IN ONE!", GOLD
    difference = max(-3, strokes - par)
    if difference in RESULTS:
        return RESULTS[difference]
    if difference in BOGEYS:
        return BOGEYS[difference]
    return "TRIPLE BOGEY", RED


Line = tuple[str, int, int]


def banner_lines(ram: Memory, hole: Hole) -> tuple[Line, ...]:
    kind = ram[BANNER]
    if kind == HOLE_BANNER:
        return (hole.name, CREAM, 2), (f"{hole_place(ram)}   PAR {hole.par}", GOLD, 1)
    if kind == RESULT_BANNER:
        return (*result(ram[STROKES], hole.par), 2), (f"{ram[STROKES]} STROKES" if ram[STROKES] > 1 else "", CREAM, 1)
    if kind == SPLASH_BANNER:
        return ("SPLOSH!", SKY, 2), ("+1 STROKE", RED, 1)
    if kind == BUST_BANNER:
        return ("OUT OF STROKES", RED, 2), ("RUN OVER" if ram[ENDLESS] else "TEE UP AGAIN", CREAM, 1)
    return ()


def draw_banner(ram: Memory, hole: Hole) -> None:
    lines = banner_lines(ram, hole)
    if not ram[BANNER_TIMER] or not lines:
        return
    if ram[BANNER_TIMER] < BANNER_FRAMES // 5 and ram[FRAME] % 2:
        return
    height = 6 + sum(LINE_GAP * scale for _, _, scale in lines)
    ball_y = (triple(ram, BALL_Y) >> SUBPIXEL_SHIFT) - camera_top(ram, hole) + HUD_HEIGHT
    top = BANNER_LOW if ball_y < SPLIT_Y else BANNER_HIGH
    pyxel.rect(0, top - 4, SCREEN_WIDTH, height, NIGHT)
    pyxel.line(0, top - 4, SCREEN_WIDTH, top - 4, GOLD)
    pyxel.line(0, top + height - 5, SCREEN_WIDTH, top + height - 5, GOLD)
    y = top
    for text, color, scale in lines:
        write_centered(FONT, y, text, (color, INK), scale)
        y += LINE_GAP * scale


def draw_confetti(frame: int, elapsed: int) -> None:
    for piece in range(CONFETTI_PIECES):
        x = (piece * 53 + math.sin(piece + elapsed / 9) * 8) % SCREEN_WIDTH
        y = 16 + (piece * 37 + elapsed * (1 + piece % 3)) % 224
        pyxel.rect(x, y, 2, 2 + (frame // 6 + piece) % 2, CONFETTI[piece % len(CONFETTI)])


def draw_crowned(ram: Memory) -> None:
    draw_confetti(ram[FRAME], CROWNED_FRAMES - ram[MODE_TIMER])
    pyxel.rect(0, 70, SCREEN_WIDTH, 44, NIGHT)
    pyxel.line(0, 70, SCREEN_WIDTH, 70, GOLD)
    pyxel.line(0, 113, SCREEN_WIDTH, 113, GOLD)
    write_centered(FONT, 76, "GOLDEN CUP!", (GOLD, INK), 2)
    write_centered(FONT, 96, "TOP OF THE HEAP. LITERALLY.", (CREAM, INK), 1)
