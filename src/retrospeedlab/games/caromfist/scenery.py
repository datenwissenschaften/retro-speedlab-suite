import pyxel

from retrospeedlab.games.caromfist.palette import BRASS, FOAM, INK, NIGHT, SEA, THEMES, Theme
from retrospeedlab.games.caromfist.skylines import SKYLINES, bollards
from retrospeedlab.games.caromfist.tuning import BELT_TOP, SCREEN_HEIGHT, SCREEN_WIDTH, WALL

HAZE_TOP, HAZE_HEIGHT = 56, 24
CRANE_EVERY, CRANE_TOP = 160, 34
CURB_TOP = BELT_TOP - 22
DOCK_TOP = BELT_TOP - 12
DOCK_BOTTOM = 228
PLANK_EVERY, BOARD_EVERY = 72, 8
WAVE_EVERY, WAVE_SPEED = 12, 8
POST_WIDTH, STRIPE = 6, 6


def scroll(street: int, rate: int, period: int) -> int:
    return street // rate % period


def cranes(street: int, theme: Theme) -> None:
    shift = scroll(street, 4, CRANE_EVERY)
    for x in range(-shift, SCREEN_WIDTH + CRANE_EVERY, CRANE_EVERY):
        pyxel.rect(x + 20, CRANE_TOP, 4, HAZE_TOP + HAZE_HEIGHT - CRANE_TOP, theme.trim)
        pyxel.line(x, CRANE_TOP, x + 70, CRANE_TOP, theme.trim)
        pyxel.line(x + 22, CRANE_TOP - 8, x + 60, CRANE_TOP, theme.trim)
        pyxel.line(x + 60, CRANE_TOP, x + 60, CRANE_TOP + 18, theme.trim)


def dock(street: int, theme: Theme) -> None:
    pyxel.rect(0, CURB_TOP, SCREEN_WIDTH, DOCK_TOP - CURB_TOP, theme.trim)
    pyxel.rect(0, DOCK_TOP, SCREEN_WIDTH, DOCK_BOTTOM - DOCK_TOP, theme.dock)
    for y in range(DOCK_TOP, DOCK_BOTTOM, BOARD_EVERY):
        pyxel.line(0, y, SCREEN_WIDTH - 1, y, theme.seam)
    shift = scroll(street, 1, PLANK_EVERY)
    for row, y in enumerate(range(DOCK_TOP, DOCK_BOTTOM, BOARD_EVERY)):
        offset = row * PLANK_EVERY * 3 // 7 % PLANK_EVERY
        for x in range(-shift + offset - PLANK_EVERY, SCREEN_WIDTH, PLANK_EVERY):
            pyxel.line(x, y, x, y + BOARD_EVERY - 1, theme.seam)
            pyxel.pset(x + 3, y + BOARD_EVERY // 2, theme.trim)
            pyxel.pset(x - 3, y + BOARD_EVERY // 2, theme.trim)


def water(street: int, frame: int) -> None:
    pyxel.rect(0, DOCK_BOTTOM, SCREEN_WIDTH, SCREEN_HEIGHT - DOCK_BOTTOM, SEA)
    pyxel.line(0, DOCK_BOTTOM, SCREEN_WIDTH - 1, DOCK_BOTTOM, NIGHT)
    shift = (scroll(street, 1, WAVE_EVERY) + frame // WAVE_SPEED) % WAVE_EVERY
    for x in range(-shift, SCREEN_WIDTH, WAVE_EVERY):
        pyxel.line(x, DOCK_BOTTOM + 5, x + 4, DOCK_BOTTOM + 5, FOAM)
        pyxel.line(x + 6, DOCK_BOTTOM + 9, x + 9, DOCK_BOTTOM + 9, FOAM)


def street_scene(street: int, frame: int, look: int) -> None:
    theme = THEMES[look]
    pyxel.cls(theme.sky)
    pyxel.rect(0, HAZE_TOP, SCREEN_WIDTH, HAZE_HEIGHT, theme.haze)
    cranes(street, theme)
    SKYLINES[look](street, frame, theme)
    dock(street, theme)
    bollards(street)
    water(street, frame)


def barrier(x: int) -> None:
    for y in range(CURB_TOP, DOCK_BOTTOM, STRIPE):
        pyxel.rect(x - POST_WIDTH // 2, y, POST_WIDTH, STRIPE // 2, BRASS)
        pyxel.rect(x - POST_WIDTH // 2, y + STRIPE // 2, POST_WIDTH, STRIPE // 2, INK)


def gates() -> None:
    barrier(WALL - POST_WIDTH // 2)
    barrier(SCREEN_WIDTH - WALL + POST_WIDTH // 2)
