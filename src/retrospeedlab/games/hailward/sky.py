from dataclasses import dataclass

import pyxel

from retrospeedlab.games.hailward.coasts import Coast, Point
from retrospeedlab.games.hailward.palette import AMBER, GULL, INK, LAMP, MIST, SLATE, STORM
from retrospeedlab.games.hailward.tuning import HORIZON, HUD_HEIGHT, SCREEN_WIDTH

BLEND = 6
STRIP = 384


@dataclass(slots=True, frozen=True)
class Bank:
    x: int
    y: int
    width: int
    radius: int


@dataclass(slots=True, frozen=True)
class CloudLayer:
    banks: tuple[Bank, ...]
    body: int
    rim: int
    pace: int
    hanging: bool


LAYERS = (
    CloudLayer((Bank(10, 44, 60, 7), Bank(150, 36, 80, 8), Bank(290, 50, 50, 6)), STORM, SLATE, 6, False),
    CloudLayer((Bank(40, 74, 90, 11), Bank(210, 66, 110, 12)), SLATE, GULL, 3, False),
    CloudLayer((Bank(0, 0, 120, 13), Bank(170, 0, 150, 15), Bank(330, 0, 40, 10)), INK, STORM, 2, True),
)


def draw_bands(coast: Coast) -> None:
    edges = (*coast.sky[1:], (HORIZON, 0))
    for (top, color), (bottom, _) in zip(coast.sky, edges):
        pyxel.rect(0, top, SCREEN_WIDTH, bottom - top, color)
        if bottom < HORIZON:
            pyxel.dither(0.5)
            pyxel.rect(0, bottom - BLEND, SCREEN_WIDTH, BLEND, color)
            pyxel.dither(1.0)


def profile_y(points: tuple[Point, ...], x: int) -> float:
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 <= x <= x1 and x1 > x0:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return HORIZON


def draw_far(coast: Coast) -> None:
    left = int(coast.far[0][0])
    for x in range(left, SCREEN_WIDTH):
        top = profile_y(coast.far, x)
        if top < HORIZON:
            pyxel.line(x, top, x, HORIZON, coast.far_color)
            pyxel.pset(x, top, coast.far_rim)
    for x, y in coast.far_lights:
        pyxel.pset(x, y, AMBER)


def puffs(bank: Bank) -> list[tuple[int, int, int]]:
    count = bank.width // bank.radius + 1
    return [
        (bank.x + index * bank.width // count, bank.y - bank.radius // 2 * (index % 2), bank.radius - index % 3)
        for index in range(count + 1)
    ]


def draw_bank(bank: Bank, layer: CloudLayer, left: int) -> None:
    lift = -2 if layer.hanging else 2
    top = HUD_HEIGHT + bank.y
    for x, y, radius in puffs(bank):
        pyxel.circ(left + x - bank.x, top + y - bank.y - lift, radius, layer.rim)
    for x, y, radius in puffs(bank):
        pyxel.circ(left + x - bank.x, top + y - bank.y, radius, layer.body)
    if layer.hanging:
        pyxel.rect(left - bank.radius, HUD_HEIGHT, bank.width + bank.radius * 2, max(0, top - HUD_HEIGHT), layer.body)
    else:
        pyxel.rect(left, top, bank.width, bank.radius, layer.body)


def draw_layer(layer: CloudLayer, clock: int, wind: int) -> None:
    shift = (clock // layer.pace + clock * wind // (layer.pace * 8)) % STRIP
    for bank in layer.banks:
        left = (bank.x - shift) % STRIP - bank.width // 2
        draw_bank(bank, layer, left)
        if left + bank.width > STRIP - bank.width:
            draw_bank(bank, layer, left - STRIP)


def draw_clouds(clock: int, wind: int) -> None:
    for layer in LAYERS[:2]:
        draw_layer(layer, clock, wind)


def draw_front_clouds(clock: int, wind: int) -> None:
    draw_layer(LAYERS[2], clock, wind)


def draw_rain(count: int, clock: int, wind: int) -> None:
    slant = 2 + wind // 3
    for index in range(count):
        x = (index * 53 + clock * (3 + slant)) % (SCREEN_WIDTH + 40) - 20
        y = HUD_HEIGHT + (index * 97 + clock * 7) % (240 - HUD_HEIGHT)
        pyxel.line(x, y, x - slant, y + 5, MIST if index % 3 else GULL)


def draw_bolt(x: int, frames: int) -> None:
    if not frames:
        return
    y, step = HUD_HEIGHT, 0
    while y < HORIZON + 10:
        nx = x + (step * 37 % 13) - 6
        pyxel.line(x, y, nx, y + 12, LAMP if frames % 4 > 1 else MIST)
        x, y, step = nx, y + 12, step + 1


def flash_sky(frames: int) -> None:
    if frames > 8:
        pyxel.dither(0.35)
        pyxel.rect(0, HUD_HEIGHT, SCREEN_WIDTH, HORIZON - HUD_HEIGHT, MIST)
        pyxel.dither(1.0)


def draw_sky(coast: Coast, clock: int, wind: int) -> None:
    draw_bands(coast)
    draw_far(coast)
    draw_clouds(clock, wind)
