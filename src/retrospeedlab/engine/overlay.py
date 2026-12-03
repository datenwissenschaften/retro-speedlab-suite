import pyxel

from retrospeedlab.engine.cartridge import SCREEN_HEIGHT, SCREEN_WIDTH, Cartridge
from retrospeedlab.engine.ghost import Deaths, Ghost

GHOST_RADIUS = 5
GHOST_ALPHA = 0.5
GHOST_FILL, GHOST_EDGE = 7, 6
OPAQUE = 1.0
BUBBLE_RADIUS = 3
BUBBLE_FILL, BUBBLE_EDGE, CROSS = 0, 8, 7
CROSS_ARM = 1
SHOWN_MARGIN = 16
FONT_WIDTH, FONT_HEIGHT = 4, 6
LABEL_FILL, LABEL_INK = 0, 7
HERO_REACH = 12
Point = tuple[str, int, int]


def clamped(value: int, size: int) -> int:
    return min(max(value, BUBBLE_RADIUS), size - 1 - BUBBLE_RADIUS)


def near_screen(x: int, y: int) -> bool:
    return -SHOWN_MARGIN <= x < SCREEN_WIDTH + SHOWN_MARGIN and -SHOWN_MARGIN <= y < SCREEN_HEIGHT + SHOWN_MARGIN


def bubbles(shown: list[Deaths], level: int, area: int, camera: tuple[int, int]) -> list[Point]:
    deaths = [death for deaths in shown if deaths.level == level for death in deaths.spots if death.area == area]
    spots = [(death.name, death.x - camera[0], death.y - camera[1]) for death in deaths]
    return [(name, clamped(x, SCREEN_WIDTH), clamped(y, SCREEN_HEIGHT)) for name, x, y in spots if near_screen(x, y)]


def draw_bubble(x: int, y: int) -> None:
    pyxel.circ(x, y, BUBBLE_RADIUS, BUBBLE_FILL)
    pyxel.circb(x, y, BUBBLE_RADIUS, BUBBLE_EDGE)
    pyxel.line(x - CROSS_ARM, y - CROSS_ARM, x + CROSS_ARM, y + CROSS_ARM, CROSS)
    pyxel.line(x - CROSS_ARM, y + CROSS_ARM, x + CROSS_ARM, y - CROSS_ARM, CROSS)


def close(x: int, y: int, pointer: tuple[int, int], reach: int) -> bool:
    return abs(pointer[0] - x) <= reach and abs(pointer[1] - y) <= reach


def draw_name(name: str, x: int, y: int) -> None:
    width = len(name) * FONT_WIDTH
    left = min(max(x - width // 2, 0), SCREEN_WIDTH - width)
    top = max(y - BUBBLE_RADIUS - FONT_HEIGHT - 1, 0)
    pyxel.rect(left - 1, top - 1, width + 1, FONT_HEIGHT + 1, LABEL_FILL)
    pyxel.text(left, top, name, LABEL_INK)


def draw_ghost(cartridge: Cartridge, ghost: Ghost, level: int, area: int, camera: tuple[int, int]) -> None:
    ram = bytes(ghost.ram)
    spot = cartridge.hero(ram)
    if spot is None or spot[0] != area or cartridge.level(ram) != level:
        return
    x, y = spot[1] - camera[0], spot[2] - camera[1]
    pyxel.dither(GHOST_ALPHA)
    pyxel.circ(x, y, GHOST_RADIUS, GHOST_FILL)
    pyxel.circb(x, y, GHOST_RADIUS, GHOST_EDGE)
    pyxel.dither(OPAQUE)


def draw_overlay(cartridge: Cartridge, ram: bytes, ghost: Ghost | None, deaths: list[Deaths], mouse: bool) -> None:
    spot = cartridge.hero(ram)
    if spot is None or cartridge.endless(ram):
        pyxel.mouse(False)
        return
    level, camera = cartridge.level(ram), cartridge.camera(ram)
    pyxel.camera()
    if ghost is not None:
        draw_ghost(cartridge, ghost, level, spot[0], camera)
    points = bubbles(deaths, level, spot[0], camera)
    for _, x, y in points:
        draw_bubble(x, y)
    named = [(name, x, y) for name, x, y in points if name]
    pyxel.mouse(mouse and bool(named))
    hero = (spot[1] - camera[0], spot[2] - camera[1])
    pointer, reach = ((pyxel.mouse_x, pyxel.mouse_y), BUBBLE_RADIUS) if mouse else (hero, HERO_REACH)
    for name, x, y in named:
        if close(x, y, pointer, reach):
            draw_name(name, x, y)
