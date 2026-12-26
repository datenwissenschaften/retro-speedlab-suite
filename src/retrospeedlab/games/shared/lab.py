from dataclasses import dataclass

import pyxel

from retrospeedlab.games.shared.font import FontSheet, text_width, write

ROOMS = 24
COLUMNS = 6
BRICK_WIDTH, BRICK_HEIGHT = 16, 8
WALL_TOP = 26
FLOOR_Y = 168
FLOOR_BOTTOM = 200
PIPE_Y = 16
WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT = 28, 46, 52, 56
DOOR_X, DOOR_Y, DOOR_WIDTH = 150, 98, 34
PLATE_Y = 84
GEAR_X, GEAR_Y, GEAR_RADIUS = 214, 66, 20
SMALL_GEAR_X, SMALL_GEAR_Y, SMALL_GEAR_RADIUS = 192, 98, 9
RISER_X = 238
GAUGE_Y = 124
VALVE_Y = 146
TEETH = 10
TURN = 2
STEAM_PERIOD = 48
STEAM_PUFFS = 3
STAR_SEED = 0x51
STARS = 14
FRONT_LEFT, FRONT_RIGHT, FRONT_TOP = 14, 242, 60
QUAY_Y, WATER_Y = 178, 186
FRONT_WINDOW_X, FRONT_WINDOW_PITCH, FRONT_WINDOW_WIDTH = 29, 36, 18
FRONT_ROWS_Y = (152, 128, 104, 80)
FRONT_WINDOW_HEIGHT = 16
FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH = 121, 154, 14
GABLE_X, GABLE_TOP = 128, 38
FRONT_GEAR_Y = 51
CHIMNEYS = (44, 196)
CHIMNEY_TOP = 42
MOON_X, MOON_Y = 226, 50
SIGN = "RetroSpeedLab"
SIGN_Y = 64
FLICKER = 12


@dataclass(slots=True, frozen=True)
class LabInk:
    font: FontSheet
    dark: int
    brick: int
    mortar: int
    brass: int
    rust: int
    shine: int
    steam: int
    sky: int
    lamp: int
    wood: int


def draw_bricks(ink: LabInk, left: int, top: int, right: int, bottom: int) -> None:
    pyxel.rect(left, top, right - left, bottom - top, ink.mortar)
    for row, y in enumerate(range(top, bottom, BRICK_HEIGHT)):
        shift = row % 2 * BRICK_WIDTH // 2
        for x in range(left - shift, right, BRICK_WIDTH):
            body_left, body_right = max(left, x), min(right, x + BRICK_WIDTH - 1)
            height = min(BRICK_HEIGHT - 1, bottom - y)
            pyxel.rect(body_left, y, body_right - body_left, height, ink.brick)
            if (x * 7 + y * 3) % 5 == 0:
                pyxel.line(body_left, y, body_right - 1, y, ink.rust)


def draw_gear(x: int, y: int, radius: int, angle: float, ink: LabInk) -> None:
    for tooth in range(TEETH):
        turn = angle + tooth * 360 / TEETH
        pyxel.circ(x + pyxel.cos(turn) * (radius + 1), y + pyxel.sin(turn) * (radius + 1), 3, ink.brass)
    pyxel.circ(x, y, radius, ink.brass)
    pyxel.circb(x, y, radius - 3, ink.rust)
    for spoke in range(3):
        turn = angle + spoke * 120
        pyxel.line(x, y, x + pyxel.cos(turn) * (radius - 4), y + pyxel.sin(turn) * (radius - 4), ink.rust)
    pyxel.circ(x, y, max(2, radius // 4), ink.dark)
    pyxel.pset(x - radius // 2, y - radius // 2, ink.shine)


def draw_steam(x: int, y: int, clock: int, ink: LabInk) -> None:
    for puff in range(STEAM_PUFFS):
        phase = (clock + puff * STEAM_PERIOD // STEAM_PUFFS) % STEAM_PERIOD
        pyxel.dither(1 - phase / STEAM_PERIOD)
        sway = pyxel.sin(phase * 8 + puff * 90) * 3
        pyxel.circ(x + sway, y - phase // 2, 2 + phase // 10, ink.steam)
    pyxel.dither(1.0)


def draw_stars(ink: LabInk, left: int, top: int, width: int, height: int, clock: int) -> None:
    for star in range(STARS):
        roll = (star * 97 + STAR_SEED) * 31
        color = ink.lamp if (clock // 10 + star) % 9 == 0 else ink.steam
        pyxel.pset(left + roll % width, top + roll // 7 % height, color)


def draw_pipe(ink: LabInk, x: int, y: int, width: int, height: int) -> None:
    pyxel.rect(x, y, width, height, ink.brass)
    if width > height:
        pyxel.line(x, y + 1, x + width - 1, y + 1, ink.shine)
        pyxel.line(x, y + height - 1, x + width - 1, y + height - 1, ink.rust)
        return
    pyxel.line(x + 1, y, x + 1, y + height - 1, ink.shine)
    pyxel.line(x + width - 1, y, x + width - 1, y + height - 1, ink.rust)


def window(ink: LabInk, clock: int) -> None:
    pyxel.rect(WINDOW_X - 4, WINDOW_Y - 4, WINDOW_WIDTH + 8, WINDOW_HEIGHT + 8, ink.wood)
    pyxel.rect(WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT, ink.sky)
    draw_stars(ink, WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT // 2, clock)
    pyxel.circ(WINDOW_X + 38, WINDOW_Y + 14, 6, ink.lamp)
    pyxel.circ(WINDOW_X + 41, WINDOW_Y + 12, 5, ink.sky)
    pyxel.rect(WINDOW_X + WINDOW_WIDTH // 2 - 1, WINDOW_Y, 3, WINDOW_HEIGHT, ink.wood)
    pyxel.rect(WINDOW_X, WINDOW_Y + WINDOW_HEIGHT // 2 - 1, WINDOW_WIDTH, 3, ink.wood)
    pyxel.rect(WINDOW_X - 6, WINDOW_Y + WINDOW_HEIGHT + 4, WINDOW_WIDTH + 12, 4, ink.rust)


def door(number: int, ink: LabInk) -> None:
    height = FLOOR_Y - DOOR_Y
    pyxel.rect(DOOR_X - 3, DOOR_Y - 3, DOOR_WIDTH + 6, height + 3, ink.dark)
    pyxel.rect(DOOR_X, DOOR_Y, DOOR_WIDTH, height, ink.wood)
    for plank in range(DOOR_X + 8, DOOR_X + DOOR_WIDTH, 9):
        pyxel.line(plank, DOOR_Y + 2, plank, FLOOR_Y - 2, ink.dark)
    for band in (DOOR_Y + 10, FLOOR_Y - 14):
        draw_pipe(ink, DOOR_X, band, DOOR_WIDTH, 4)
    pyxel.circ(DOOR_X + DOOR_WIDTH - 6, DOOR_Y + height // 2, 2, ink.brass)
    label = f"#{number:02d}"
    width = text_width(label, 1) + 6
    left = DOOR_X + (DOOR_WIDTH - width) // 2
    pyxel.rect(left, PLATE_Y, width, 11, ink.brass)
    pyxel.rectb(left, PLATE_Y, width, 11, ink.rust)
    write(ink.font, left + 3, PLATE_Y + 2, label, ink.dark, 1)


def gauge(ink: LabInk, clock: int) -> None:
    pyxel.circ(RISER_X + 2, GAUGE_Y, 8, ink.brass)
    pyxel.circ(RISER_X + 2, GAUGE_Y, 6, ink.shine)
    swing = 200 + pyxel.sin(clock * 6) * 30 + clock % 7
    pyxel.line(RISER_X + 2, GAUGE_Y, RISER_X + 2 + pyxel.cos(swing) * 5, GAUGE_Y + pyxel.sin(swing) * 5, ink.dark)
    pyxel.pset(RISER_X + 2, GAUGE_Y, ink.rust)


def floor(ink: LabInk) -> None:
    pyxel.rect(0, FLOOR_Y, pyxel.width, FLOOR_BOTTOM - FLOOR_Y, ink.wood)
    pyxel.line(0, FLOOR_Y, pyxel.width, FLOOR_Y, ink.shine)
    for row, y in enumerate(range(FLOOR_Y + 8, FLOOR_BOTTOM, 8)):
        pyxel.line(0, y, pyxel.width, y, ink.dark)
        for x in range(row % 2 * 24, pyxel.width, 48):
            pyxel.line(x, y - 7, x, y - 1, ink.dark)


def draw_lab_room(number: int, ink: LabInk, clock: int) -> None:
    pyxel.cls(ink.dark)
    draw_bricks(ink, 0, WALL_TOP, pyxel.width, FLOOR_Y)
    pyxel.rect(0, 0, pyxel.width, WALL_TOP - 2, ink.dark)
    draw_pipe(ink, 0, PIPE_Y, pyxel.width, 6)
    for flange in range(20, pyxel.width, 60):
        pyxel.rect(flange, PIPE_Y - 2, 4, 10, ink.rust)
    window(ink, clock)
    door(number, ink)
    draw_gear(SMALL_GEAR_X, SMALL_GEAR_Y, SMALL_GEAR_RADIUS, -clock * TURN * 2 + 18, ink)
    draw_gear(GEAR_X, GEAR_Y, GEAR_RADIUS, clock * TURN, ink)
    draw_pipe(ink, RISER_X, PIPE_Y, 5, FLOOR_Y - PIPE_Y)
    gauge(ink, clock)
    pyxel.rect(RISER_X - 5, VALVE_Y, 6, 3, ink.rust)
    draw_steam(RISER_X - 6, VALVE_Y - 2, clock, ink)
    floor(ink)


def front_window(number: int) -> tuple[int, int]:
    row, column = divmod(number - 1, COLUMNS)
    return FRONT_WINDOW_X + column * FRONT_WINDOW_PITCH, FRONT_ROWS_Y[row]


def front_pane(ink: LabInk, number: int, lit: bool, clock: int) -> None:
    x, y = front_window(number)
    pyxel.rect(x - 2, y - 2, FRONT_WINDOW_WIDTH + 4, FRONT_WINDOW_HEIGHT + 4, ink.dark)
    pyxel.rect(x, y, FRONT_WINDOW_WIDTH, FRONT_WINDOW_HEIGHT, ink.lamp if lit else ink.sky)
    if lit:
        pyxel.dither(0.5)
        pyxel.rect(x + 2, y + 2, FRONT_WINDOW_WIDTH - 4, FRONT_WINDOW_HEIGHT - 4, ink.shine)
        pyxel.dither(1.0)
        if clock // FLICKER % 5 == 0:
            pyxel.rect(x + 3, y + 8, 4, 6, ink.brass)
    pyxel.line(x + FRONT_WINDOW_WIDTH // 2, y, x + FRONT_WINDOW_WIDTH // 2, y + FRONT_WINDOW_HEIGHT - 1, ink.dark)
    pyxel.rect(x - 3, y + FRONT_WINDOW_HEIGHT + 2, FRONT_WINDOW_WIDTH + 6, 2, ink.rust)


def roofline(ink: LabInk, clock: int) -> None:
    for x in range(FRONT_LEFT, FRONT_RIGHT, 28):
        pyxel.tri(x, FRONT_TOP, x + 28, FRONT_TOP, x + 28, FRONT_TOP - 14, ink.dark)
        pyxel.line(x, FRONT_TOP, x + 28, FRONT_TOP - 14, ink.rust)
    for chimney in CHIMNEYS:
        pyxel.rect(chimney, CHIMNEY_TOP, 12, FRONT_TOP - CHIMNEY_TOP, ink.brick)
        pyxel.rect(chimney - 2, CHIMNEY_TOP - 3, 16, 4, ink.dark)
        draw_steam(chimney + 6, CHIMNEY_TOP - 6, clock + chimney, ink)
    pyxel.tri(GABLE_X - 34, FRONT_TOP, GABLE_X + 34, FRONT_TOP, GABLE_X, GABLE_TOP, ink.brick)
    pyxel.trib(GABLE_X - 34, FRONT_TOP, GABLE_X + 34, FRONT_TOP, GABLE_X, GABLE_TOP, ink.rust)
    draw_gear(GABLE_X, FRONT_GEAR_Y, 9, clock * TURN, ink)


def harbour(ink: LabInk, lit: int, clock: int) -> None:
    pyxel.rect(0, QUAY_Y, pyxel.width, WATER_Y - QUAY_Y, ink.mortar)
    pyxel.line(0, QUAY_Y, pyxel.width, QUAY_Y, ink.shine)
    pyxel.rect(0, WATER_Y, pyxel.width, pyxel.height - WATER_Y, ink.sky)
    for y in range(WATER_Y + 3, pyxel.height, 5):
        drift = (clock // 3 + y * 5) % 40
        for x in range(-drift, pyxel.width, 40):
            pyxel.line(x, y, x + 12, y, ink.dark)
    if not lit:
        return
    x, _ = front_window(lit)
    for y in range(WATER_Y + 2, pyxel.height, 3):
        wobble = round(pyxel.sin(clock * 6 + y * 25) * 3)
        pyxel.line(x + 3 + wobble, y, x + FRONT_WINDOW_WIDTH - 3 + wobble, y, ink.lamp)


def draw_lab_front(lit: int, ink: LabInk, clock: int) -> None:
    pyxel.cls(ink.sky)
    draw_stars(ink, 0, 0, pyxel.width, FRONT_TOP, clock)
    pyxel.circ(MOON_X, MOON_Y, 9, ink.lamp)
    pyxel.circ(MOON_X + 4, MOON_Y - 2, 8, ink.sky)
    roofline(ink, clock)
    draw_bricks(ink, FRONT_LEFT, FRONT_TOP, FRONT_RIGHT, QUAY_Y)
    sign_width = text_width(SIGN, 1) + 8
    pyxel.rect((pyxel.width - sign_width) // 2, SIGN_Y, sign_width, 11, ink.dark)
    write(ink.font, (pyxel.width - sign_width) // 2 + 4, SIGN_Y + 2, SIGN, ink.brass, 1)
    for number in range(1, ROOMS + 1):
        front_pane(ink, number, number == lit, clock)
    pyxel.rect(FRONT_DOOR_X - 2, FRONT_DOOR_Y - 2, FRONT_DOOR_WIDTH + 4, QUAY_Y - FRONT_DOOR_Y + 2, ink.dark)
    pyxel.rect(FRONT_DOOR_X, FRONT_DOOR_Y, FRONT_DOOR_WIDTH, QUAY_Y - FRONT_DOOR_Y, ink.wood)
    pyxel.pset(FRONT_DOOR_X + FRONT_DOOR_WIDTH - 4, FRONT_DOOR_Y + 12, ink.brass)
    harbour(ink, lit, clock)
