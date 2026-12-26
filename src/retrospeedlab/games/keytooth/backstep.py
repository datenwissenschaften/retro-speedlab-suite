import pyxel

from retrospeedlab.games.keytooth.cast import HERO, LAB_INK, blit
from retrospeedlab.games.keytooth.flourish import snow
from retrospeedlab.games.keytooth.palette import BONE, BRASS, DUSK, GOLD, INK, MIST, NIGHT, ORANGE, PLUM, RUST, STONE
from retrospeedlab.games.shared.lab import draw_bricks, draw_stars

EAVE_Y, GROUND_Y = 44, 160
DOOR_X, DOOR_Y, DOOR_WIDTH, DOOR_BOTTOM = 136, 84, 36, 150
KEYHOLE = (166, 116)
WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT = 40, 78, 64, 40
STEP_X, STEP_WIDTH = 108, 80
SMUDGE_SPOT = (138, DOOR_BOTTOM + 1)
KITTENS = ((56, ORANGE), (72, MIST), (88, BONE))
SHUT, CRACK, WIDE = 0, 6, DOOR_WIDTH


def tinted_kitten(name: str, x: int, y: int, coat: int) -> None:
    pyxel.pal(MIST, coat)
    blit(name, x, y, False, HERO)
    pyxel.pal()


def window(clock: int, lit: bool, kittens: bool) -> None:
    pyxel.rect(WINDOW_X - 3, WINDOW_Y - 3, WINDOW_WIDTH + 6, WINDOW_HEIGHT + 6, INK)
    pyxel.rect(WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT, RUST if lit else NIGHT)
    lamp_x = WINDOW_X + WINDOW_WIDTH * 3 // 4
    pyxel.line(lamp_x, WINDOW_Y, lamp_x, WINDOW_Y + 8, INK)
    pyxel.tri(lamp_x - 6, WINDOW_Y + 14, lamp_x + 6, WINDOW_Y + 14, lamp_x, WINDOW_Y + 7, BRASS)
    pyxel.circ(lamp_x, WINDOW_Y + 15, 2, GOLD if lit else DUSK)
    if kittens:
        for index, (x, coat) in enumerate(KITTENS):
            name = "Kitten hop" if (clock // 10 + index * 3) % 7 == 0 else "Kitten"
            tinted_kitten(name, x, WINDOW_Y + WINDOW_HEIGHT - 2, coat)
    pyxel.rect(WINDOW_X + WINDOW_WIDTH // 2 - 1, WINDOW_Y, 2, WINDOW_HEIGHT, INK)
    pyxel.rect(WINDOW_X - 6, WINDOW_Y + WINDOW_HEIGHT + 2, WINDOW_WIDTH + 12, 4, STONE)
    pyxel.rect(WINDOW_X - 6, WINDOW_Y + WINDOW_HEIGHT + 1, WINDOW_WIDTH + 12, 2, BONE)


def door(opening: int) -> None:
    height = DOOR_BOTTOM - DOOR_Y
    pyxel.rect(DOOR_X - 3, DOOR_Y - 3, DOOR_WIDTH + 6, height + 3, INK)
    pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, height, PLUM)
    for plank in range(DOOR_X + 9, DOOR_X + DOOR_WIDTH, 9):
        pyxel.line(plank, DOOR_Y + 2, plank, DOOR_BOTTOM - 2, INK)
    pyxel.rect(DOOR_X, DOOR_Y + 10, DOOR_WIDTH, 3, BRASS)
    pyxel.rect(DOOR_X, DOOR_BOTTOM - 14, DOOR_WIDTH, 3, BRASS)
    pyxel.rect(KEYHOLE[0] - 3, KEYHOLE[1] - 5, 7, 11, BRASS)
    pyxel.circ(KEYHOLE[0], KEYHOLE[1] - 1, 1, INK)
    pyxel.line(KEYHOLE[0], KEYHOLE[1], KEYHOLE[0], KEYHOLE[1] + 3, INK)
    if opening:
        pyxel.rect(DOOR_X + DOOR_WIDTH - opening, DOOR_Y, opening, height, GOLD)
        pyxel.dither(0.5)
        pyxel.rect(DOOR_X + DOOR_WIDTH - opening, DOOR_Y, opening, height, ORANGE)
        pyxel.dither(1.0)


def light_spill(opening: int) -> None:
    if not opening:
        return
    right, left = DOOR_X + DOOR_WIDTH, DOOR_X + DOOR_WIDTH - opening
    pyxel.dither(0.35)
    pyxel.tri(left, DOOR_BOTTOM, right, DOOR_BOTTOM, left - opening * 2, GROUND_Y + 30, GOLD)
    pyxel.tri(right, DOOR_BOTTOM, left - opening * 2, GROUND_Y + 30, right + opening, GROUND_Y + 30, GOLD)
    pyxel.dither(1.0)


def ground(drift: int) -> None:
    pyxel.rect(0, GROUND_Y, pyxel.width, pyxel.height - GROUND_Y, BONE)
    for x in range(0, pyxel.width, 24):
        pyxel.line(x, GROUND_Y + 6 + x % 5, x + 10, GROUND_Y + 6 + x % 5, MIST)
    pyxel.rect(STEP_X, DOOR_BOTTOM, STEP_WIDTH, GROUND_Y - DOOR_BOTTOM + 2, STONE)
    pyxel.line(STEP_X, DOOR_BOTTOM, STEP_X + STEP_WIDTH - 1, DOOR_BOTTOM, MIST)
    pyxel.rect(STEP_X - 4, GROUND_Y - drift, 20, drift + 1, BONE)
    pyxel.rect(STEP_X + STEP_WIDTH - 14, GROUND_Y - drift, 18, drift + 1, BONE)


def draw_back_step(clock: int, lit: bool, kittens: bool, opening: int, drift: int) -> None:
    pyxel.cls(NIGHT)
    draw_stars(LAB_INK, 0, 0, pyxel.width, EAVE_Y, clock)
    draw_bricks(LAB_INK, 0, EAVE_Y, pyxel.width, GROUND_Y)
    pyxel.rect(0, EAVE_Y - 4, pyxel.width, 5, INK)
    pyxel.rect(0, EAVE_Y - 6, pyxel.width, 3, BONE)
    window(clock, lit, kittens)
    door(opening)
    ground(drift)
    light_spill(opening)


def snowfall(clock: int) -> None:
    snow(clock, 0, GROUND_Y + 30, BONE)
