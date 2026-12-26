import pyxel

from retrospeedlab.games.shared.lab import draw_bricks, draw_steam
from retrospeedlab.games.windrung.cast import HERO, LAB_INK, PROP, balloon, blit, notes
from retrospeedlab.games.windrung.palette import GOLD, PALE, SKY, SLATE, WHITE

ROOF_Y = 164
LIFT_OFF, RISE_RATE, HIGHEST = 40, 3, 96
HARP_SINGS = 70
BAND = 40
WINDS = (1, -2, 2, -1, 1)
STREAKS = 7
PATH = ((40, 196), (40, 116), (176, 116), (176, 156), (96, 156), (96, 76), (220, 76))
LEGS = (36, 36, 18, 28, 30, 22)
POSTS = ((198, 112, 72), (76, 152, 118), (238, 72, 156))
SENT_RISE = 24


def sky(top_color: int, bottom_color: int) -> None:
    pyxel.cls(top_color)
    pyxel.rect(0, 90, pyxel.width, 110, bottom_color)


def cloud(x: int, y: int, color: int) -> None:
    pyxel.elli(x - 18, y, 40, 12, color)
    pyxel.elli(x - 8, y - 6, 22, 12, color)


def rise(clock: int) -> None:
    sky(SKY, PALE)
    for index in range(4):
        cloud((index * 83 + clock // 2) % 300 - 20, 30 + index * 37 % 90, WHITE)
    draw_bricks(LAB_INK, 0, ROOF_Y, pyxel.width, 200)
    pyxel.rect(0, ROOF_Y - 3, pyxel.width, 3, SLATE)
    pyxel.rect(200, ROOF_Y - 40, 16, 37, LAB_INK.brick)
    draw_steam(208, ROOF_Y - 44, clock, LAB_INK)
    climb = min(HIGHEST, max(0, clock - LIFT_OFF) * RISE_RATE // 2)
    sway = round(pyxel.sin(clock * 3) * 3)
    x, y = 112 + sway, ROOF_Y - climb
    balloon(x, y, HERO, clock, clock % 50 < 30)
    notes(x + 14, y - 12, clock - HARP_SINGS, 14, 1)


def waypoint(frame: int) -> tuple[int, int]:
    for leg, length in enumerate(LEGS):
        if frame < length:
            (x0, y0), (x1, y1) = PATH[leg], PATH[leg + 1]
            return x0 + (x1 - x0) * frame // length, y0 + (y1 - y0) * frame // length
        frame -= length
    return PATH[-1]


def winds(clock: int) -> None:
    for band, wind in enumerate(WINDS):
        top = band * BAND
        pyxel.rect(0, top, pyxel.width, BAND, (SKY, PALE)[band % 2])
        for index in range(STREAKS):
            x = (index * 47 + band * 31 + clock * wind) % (pyxel.width + 20) - 10
            y = top + 6 + index * 11 % (BAND - 12)
            pyxel.line(x, y, x - 10 * wind, y, WHITE)
        tip = 12 if wind > 0 else 4
        pyxel.tri(tip, top + BAND // 2, 16 - tip, top + BAND // 2 - 5, 16 - tip, top + BAND // 2 + 5, GOLD)
    gull = "Gull right" if clock // 6 % 2 else "Gull flap right"
    blit(gull, (clock * 2) % 300 - 20, 2 * BAND + 26, False, PROP)
    for x, y, reached in POSTS:
        blit("Mailbox", x, y, False, HERO)
        if clock >= reached:
            blit("Flag", x + 9, y - 14, False, HERO)
            if clock - reached < SENT_RISE:
                blit("Letter sent", x, y - 30 - (clock - reached), False, PROP)
    x, y = waypoint(clock)
    balloon(x, y, HERO, clock, clock // 20 % 3 == 0)
