import pyxel

from retrospeedlab.games.hailward.cast import HERO, LAB_INK, STRIDE, act, pose
from retrospeedlab.games.hailward.draw import glow
from retrospeedlab.games.hailward.palette import AMBER, EMBER, FOAM, INK, LAMP, MIST, NIGHT, RUST, STORM, TIMBER
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import FLOOR_Y, draw_lab_room

ROOM = 15
LENS = (112, 136)
LENS_RADIUS = 16
RINGS = (6, 11, 15)
SHINE_SPOTS = ((104, 130), (118, 126), (110, 144), (120, 138))
POLISH_SPOT, BACK_SPOT = (92, FLOOR_Y), (66, FLOOR_Y)
STEPS_BACK, LOOKS, STEPS_IN = 80, 104, 136
POLISH_MOVES = (
    pose(("Maud polish", "Maud"), POLISH_SPOT, (0, STEPS_BACK), HERO),
    Move(("Maud",), STRIDE, POLISH_SPOT, BACK_SPOT, STEPS_BACK, LOOKS, 4, False, HERO),
    pose(("Maud",), BACK_SPOT, (LOOKS, STEPS_IN), HERO),
    Move(("Maud",), STRIDE, BACK_SPOT, POLISH_SPOT, STEPS_IN, STEPS_IN + 16, 4, False, HERO),
    pose(("Maud polish", "Maud"), POLISH_SPOT, (STEPS_IN + 16, 255), HERO),
)
TOWER_FLOOR = 176
WICK_LENS = (150, 118)
STRIKE, CATCHES = 40, 76
MATCH = (WICK_LENS[0] - 26, WICK_LENS[1] + 16)
OATH = CATCHES + 40
WICK_MOVES = (
    pose(("Maud polish",), (106, TOWER_FLOOR), (0, CATCHES + 20), HERO),
    pose(("Maud",), (106, TOWER_FLOOR), (CATCHES + 20, OATH), HERO),
    pose(("Maud wave",), (106, TOWER_FLOOR), (OATH, 255), HERO),
)


def lens(x: int, y: int, radius: int, floor: int, lit: bool, clock: int) -> None:
    pyxel.rect(x - 8, y + radius, 17, floor - y - radius, AMBER)
    pyxel.rect(x - 10, y + radius, 21, 3, RUST)
    pyxel.line(x - 7, y + radius + 3, x - 7, floor - 1, LAMP)
    if lit:
        glow(x, y, radius * 3, LAMP, 0.25)
    pyxel.circ(x, y, radius, LAMP if lit else MIST)
    for ring in RINGS:
        pyxel.circb(x, y, ring * radius // LENS_RADIUS, AMBER if lit else FOAM)
    pyxel.circb(x, y, radius, RUST)
    pyxel.circ(x, y, 3, FOAM if lit and clock // 6 % 2 else LAMP)


def sparkle(x: int, y: int, clock: int) -> None:
    size = 3 - abs(clock % 16 - 8) // 3
    pyxel.line(x - size, y, x + size, y, FOAM)
    pyxel.line(x, y - size, x, y + size, LAMP)


def polish(clock: int) -> None:
    draw_lab_room(ROOM, LAB_INK, clock)
    lens(*LENS, LENS_RADIUS, FLOOR_Y, False, clock)
    sparkle(*SHINE_SPOTS[clock // 16 % len(SHINE_SPOTS)], clock)
    for move in POLISH_MOVES:
        act(move, clock)


def panes(clock: int) -> None:
    pyxel.cls(INK)
    for left in range(8, pyxel.width, 60):
        pyxel.rect(left, 30, 52, TOWER_FLOOR - 50, NIGHT)
        for drop in range(6):
            x = left + (drop * 17 + clock * 2) % 50
            y = 32 + (drop * 29 + clock * 5) % (TOWER_FLOOR - 60)
            pyxel.line(x, y, x - 1, y + 4, STORM)
    for left in range(4, pyxel.width, 60):
        pyxel.rect(left, 26, 4, TOWER_FLOOR - 26, TIMBER)
    pyxel.rect(0, TOWER_FLOOR - 24, pyxel.width, 6, TIMBER)
    pyxel.rect(0, TOWER_FLOOR, pyxel.width, 200 - TOWER_FLOOR, RUST)
    pyxel.line(0, TOWER_FLOOR, pyxel.width, TOWER_FLOOR, AMBER)


def rays(x: int, y: int, clock: int) -> None:
    pyxel.dither(0.4)
    for side in (0, 180):
        turn = clock * 2 + side
        reach = 150
        tip = (x + pyxel.cos(turn) * reach, y + pyxel.sin(turn) * reach * 0.35)
        pyxel.tri(x, y - 4, x, y + 4, *tip, LAMP)
    pyxel.dither(1.0)


def wick(clock: int) -> None:
    panes(clock)
    lit = clock >= CATCHES
    if lit:
        rays(*WICK_LENS, clock)
    lens(*WICK_LENS, 24, TOWER_FLOOR, lit, clock)
    if STRIKE <= clock < CATCHES + 10:
        flame = 2 + clock // 3 % 2
        pyxel.circ(*MATCH, flame, EMBER)
        pyxel.circ(MATCH[0], MATCH[1] - 1, flame - 1, LAMP)
    for move in WICK_MOVES:
        act(move, clock)
    if lit:
        glow(WICK_LENS[0], WICK_LENS[1], 10 + clock // 5 % 3, FOAM, 0.4)
