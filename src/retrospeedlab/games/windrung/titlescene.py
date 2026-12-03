import pyxel

from retrospeedlab.games.windrung.draw import big_sprite, sprite
from retrospeedlab.games.windrung.palette import EARTH, GOLD, GRASS, LEAF, PALE, SKY, WHITE
from retrospeedlab.games.windrung.sheet import spot
from retrospeedlab.games.windrung.tuning import SCREEN_WIDTH

TOP, BAND = 88, 22
BANDS = 4
WINDS = (2, -1, 1, -2)
GROUND = TOP + BANDS * BAND
LOOP = 600
ROUTE = ((24, 160), (24, 104), (196, 104), (196, 142), (128, 142), (128, 160))
LEGS = (60, 140, 50, 90, 40)
MAILBOX_X = 120
STREAKS = 6
STREAK_STEP = 47
SCALE = 2


def draw_bands(clock: int) -> None:
    for band, wind in enumerate(WINDS):
        top = TOP + band * BAND
        pyxel.rect(0, top, SCREEN_WIDTH, BAND, (SKY, PALE)[band % 2])
        for index in range(STREAKS):
            x = (index * STREAK_STEP + band * 31 + clock * wind) % SCREEN_WIDTH
            y = top + 5 + index * 7 % (BAND - 8)
            pyxel.line(x, y, x - 6 * (1 if wind > 0 else -1), y, WHITE)


def draw_ground() -> None:
    pyxel.rect(0, GROUND, SCREEN_WIDTH, 6, GRASS)
    pyxel.rect(0, GROUND + 6, SCREEN_WIDTH, 10, EARTH)
    for x in range(0, SCREEN_WIDTH, 12):
        pyxel.pset(x + 3, GROUND + 1, LEAF)


def balloon_spot(clock: int) -> tuple[int, int]:
    frame = clock % LOOP
    for leg, length in enumerate(LEGS):
        if frame < length:
            (x0, y0), (x1, y1) = ROUTE[leg], ROUTE[leg + 1]
            return x0 + (x1 - x0) * frame // length, y0 + (y1 - y0) * frame // length
        frame -= length
    return ROUTE[-1]


def scaled(name: str, corner: tuple[int, int], pivot: tuple[int, int]) -> None:
    placement = spot(name)
    half_width, half_height = placement.width // 2, placement.height // 2
    center_x = pivot[0] + SCALE * (corner[0] + half_width - pivot[0])
    center_y = pivot[1] + SCALE * (corner[1] + half_height - pivot[1])
    big_sprite(name, center_x - half_width, center_y - half_height, SCALE)


def draw_scene(clock: int) -> None:
    draw_bands(clock)
    draw_ground()
    sprite("Mailbox", MAILBOX_X + 3, GROUND - 14)
    sprite("Flag", MAILBOX_X + 12, GROUND - 14 + clock // 8 % 2)
    x, y = balloon_spot(clock)
    pivot = (x + 1, y - 3)
    scaled("Balloon", (x - 9, y - 16), pivot)
    if clock % LOOP < LEGS[0] and clock // 3 % 2:
        scaled("Flame tall", (x - 2, y - 1), pivot)
    if clock % LOOP >= sum(LEGS) and clock // 8 % 2:
        pyxel.rectb(MAILBOX_X, GROUND - 18, 16, 18, GOLD)
