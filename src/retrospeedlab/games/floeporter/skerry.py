import pyxel

from retrospeedlab.games.floeporter.cast import CLOSE, blit
from retrospeedlab.games.floeporter.coldstore import LAB_INK
from retrospeedlab.games.floeporter.draw import sea
from retrospeedlab.games.floeporter.palette import FROST, ICE, INK, NIGHT, PLANK, RED, ROPE, STONE, WAVE, WHITE, WOOD
from retrospeedlab.games.floeporter.screens import sky
from retrospeedlab.games.shared.lab import draw_steam

HOUSE_X, HOUSE_Y = 190, 122
BRIDGE_LEFT, BRIDGE_RIGHT, BRIDGE_Y, BRIDGE_HEIGHT = 44, 176, 150, 8
PIECES = 6
CRACKS, DRIFT = 24, 80
PAN_EVERY = 8
HORIZON, SUN_X = 112, 214
SNOWFLAKES = 40
ROOM_FLOOR = 178


def island(lit: bool, clock: int) -> None:
    pyxel.elli(150, 132, 112, 34, WHITE)
    pyxel.elli(156, 140, 100, 22, FROST)
    pyxel.rect(HOUSE_X, HOUSE_Y, 36, 22, WOOD)
    pyxel.tri(HOUSE_X - 4, HOUSE_Y, HOUSE_X + 40, HOUSE_Y, HOUSE_X + 18, HOUSE_Y - 14, RED)
    pyxel.rect(HOUSE_X + 28, HOUSE_Y - 16, 5, 10, STONE)
    draw_steam(HOUSE_X + 30, HOUSE_Y - 18, clock, LAB_INK)
    glow = ROPE if lit and clock // 20 % 7 else PLANK
    pyxel.rect(HOUSE_X + 6, HOUSE_Y + 6, 8, 7, glow if lit else NIGHT)
    pyxel.rect(HOUSE_X + 22, HOUSE_Y + 8, 7, 14, INK)
    for post in range(HOUSE_X - 30, HOUSE_X, 7):
        pyxel.line(post, HOUSE_Y + 14, post, HOUSE_Y + 20, WOOD)
    pyxel.line(HOUSE_X - 30, HOUSE_Y + 16, HOUSE_X - 2, HOUSE_Y + 16, WOOD)


def lab_shore(clock: int) -> None:
    pyxel.rect(0, 96, 46, 58, STONE)
    pyxel.rect(0, 150, 50, 8, NIGHT)
    for row in range(4):
        for column in range(3):
            lit = (row * 3 + column) % 4 == 1
            pyxel.rect(5 + column * 14, 102 + row * 12, 7, 6, ROPE if lit else NIGHT)
    pyxel.rect(30, 84, 7, 12, STONE)
    draw_steam(33, 82, clock, LAB_INK)


def bridge(spread: int, cracked: int, clock: int) -> None:
    width = (BRIDGE_RIGHT - BRIDGE_LEFT) // PIECES
    for piece in range(PIECES):
        shift = (piece * 2 - PIECES + 1) * spread // 2
        bob = round(pyxel.sin(clock * 5 + piece * 70) * 2) if spread else 0
        left, top = BRIDGE_LEFT + piece * width + shift, BRIDGE_Y + bob
        pyxel.rect(left, top, width - (1 if spread else 0), BRIDGE_HEIGHT, ICE)
        pyxel.line(left, top, left + width - 2, top, WHITE)
        pyxel.line(left, top + BRIDGE_HEIGHT, left + width - 2, top + BRIDGE_HEIGHT, WAVE)
        if piece and piece <= cracked and not spread:
            for step in range(4):
                pyxel.line(left + step % 2 * 2, top + step * 2, left + (step + 1) % 2 * 2, top + step * 2 + 2, NIGHT)


def across(clock: int) -> None:
    sea(clock)
    sky(clock)
    pyxel.camera(clock // PAN_EVERY, 0)
    lab_shore(clock)
    bridge(0, 0, clock)
    island(True, clock)
    pyxel.camera()


def dawn(rise: int) -> None:
    pyxel.clip(0, 0, pyxel.width, HORIZON)
    pyxel.dither(0.5)
    pyxel.circ(SUN_X, HORIZON, rise * 3, PLANK)
    pyxel.dither(1.0)
    pyxel.circ(SUN_X, HORIZON + 2, rise, ROPE)
    pyxel.clip()
    pyxel.line(SUN_X - rise * 4, HORIZON, SUN_X + rise * 4, HORIZON, ROPE)


def breakup(clock: int) -> None:
    sea(clock)
    sky(clock)
    dawn(clock // 30)
    if CRACKS <= clock < DRIFT:
        pyxel.camera(clock % 2 * 2 - 1, 0)
    lab_shore(clock)
    island(True, clock)
    bridge(max(0, clock - DRIFT) // 6, (clock - CRACKS) // 9, clock)
    pyxel.camera()


def snow(clock: int, top: int) -> None:
    for flake in range(SNOWFLAKES):
        x = (flake * 53 + round(pyxel.sin(clock * 3 + flake * 40) * 6)) % pyxel.width
        y = top + (flake * 37 + clock * (1 + flake % 2)) % (pyxel.height - top)
        pyxel.pset(x, y, WHITE if flake % 3 else FROST)


def looking_out(clock: int) -> None:
    pyxel.cls(WOOD)
    for x in range(0, pyxel.width, 18):
        pyxel.line(x, 40, x, 240, PLANK)
    pyxel.rect(48, 50, 160, 104, NIGHT)
    pyxel.clip(48, 50, 160, 104)
    sky(clock // 2)
    pyxel.rect(48, 112, 160, 42, INK)
    for floe in range(4):
        pyxel.elli(56 + floe * 40 + round(pyxel.sin(clock * 2 + floe * 90) * 3), 126 + floe % 2 * 12, 22, 5, STONE)
    snow(clock, 50)
    pyxel.clip()
    pyxel.rect(126, 50, 4, 104, PLANK)
    pyxel.rect(48, 100, 160, 4, PLANK)
    pyxel.rectb(46, 48, 164, 108, INK)
    pyxel.rect(40, 152, 176, 8, PLANK)
    pyxel.rect(0, ROOM_FLOOR, pyxel.width, pyxel.height - ROOM_FLOOR, PLANK)
    for y in range(ROOM_FLOOR + 8, pyxel.height, 8):
        pyxel.line(0, y, pyxel.width, y, WOOD)
    sigh = 1 if clock // 60 % 3 == 2 else 0
    blit("Sami back", 112, ROOM_FLOOR + 2 + sigh, False, CLOSE)
    pyxel.dither(0.3 + 0.2 * pyxel.sin(clock * 2))
    pyxel.circ(112, 126, 10, FROST)
    pyxel.dither(1.0)
    flame = clock // 6 % 2
    pyxel.rect(176, 140, 6, 12, WHITE)
    pyxel.tri(176, 140, 182, 140, 179, 132 - flame, ROPE)
