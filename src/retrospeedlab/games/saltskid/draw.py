import math
from dataclasses import dataclass

import pyxel

from retrospeedlab.games.saltskid.palette import CLEAR_KEY, GOLD, NIGHT, SLATE
from retrospeedlab.games.saltskid.sheet import FONT, spot
from retrospeedlab.games.saltskid.trig import TURN
from retrospeedlab.games.shared.font import GLYPH_HEIGHT, GLYPH_WIDTH, cell, glyph_index

Corner = tuple[float, float]
HULL: tuple[Corner, ...] = ((9, 0), (2, -3), (-6, -2), (-6, 2), (2, 3))
OUTLINE: tuple[Corner, ...] = ((11, 0), (2, -4.5), (-7.5, -3.5), (-7.5, 3.5), (2, 4.5))
PLANK = ((-3, -7), (-3, 7))
BLADES = (((-1, -7), (-6, -7)), ((-1, 7), (-6, 7)))
SAIL: tuple[Corner, ...] = ((2, 0), (-9, 6), (-3, 1))
SAIL_EDGE: tuple[Corner, ...] = ((3.5, 0), (-10.5, 7.5), (-3, 0))
MAST = (1, 0)


@dataclass(slots=True, frozen=True)
class Pose:
    x: float
    y: float
    angle: int
    scale: float

    def at(self, corner: Corner) -> Corner:
        radians = self.angle * 2 * math.pi / TURN
        forward, right = corner[0] * self.scale, corner[1] * self.scale
        return (
            self.x + forward * math.cos(radians) - right * math.sin(radians),
            self.y + forward * math.sin(radians) + right * math.cos(radians),
        )


@dataclass(slots=True, frozen=True)
class Paint:
    hull: int
    trim: int
    sail: int
    side: int


def polygon(pose: Pose, corners: tuple[Corner, ...], color: int) -> None:
    points = [pose.at(corner) for corner in corners]
    for index in range(1, len(points) - 1):
        first, second, third = points[0], points[index], points[index + 1]
        pyxel.tri(first[0], first[1], second[0], second[1], third[0], third[1], color)


def segment(pose: Pose, start: Corner, end: Corner, color: int) -> None:
    first, second = pose.at(start), pose.at(end)
    pyxel.line(first[0], first[1], second[0], second[1], color)


def sided(corners: tuple[Corner, ...], side: int) -> tuple[Corner, ...]:
    return tuple((forward, right * side) for forward, right in corners)


def draw_shadow(pose: Pose, lift: int) -> None:
    polygon(Pose(pose.x + 1 + lift // 2, pose.y + 2 + lift, pose.angle, pose.scale), OUTLINE, NIGHT)


def draw_skiff(pose: Pose, paint: Paint) -> None:
    segment(pose, PLANK[0], PLANK[1], NIGHT)
    for start, end in BLADES:
        segment(pose, start, end, SLATE)
    polygon(pose, OUTLINE, NIGHT)
    polygon(pose, HULL, paint.hull)
    segment(pose, (-5, 0), (6, 0), paint.trim)
    polygon(pose, sided(SAIL_EDGE, paint.side), NIGHT)
    polygon(pose, sided(SAIL, paint.side), paint.sail)
    mast = pose.at(MAST)
    pyxel.pset(mast[0], mast[1], GOLD)


def sprite(name: str, x: int, y: int) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY)


def sprite_turned(name: str, x: int, y: int, degrees: float) -> None:
    placement = spot(name)
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY, degrees)


def scaled_sprite(name: str, center: tuple[int, int], scale: float) -> None:
    placement = spot(name)
    left, top = center[0] - placement.width // 2, center[1] - placement.height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY, 0, scale
    )


def big_glyph(character: str, x: int, y: int, color: int, scale: int) -> None:
    u, v = cell(FONT, glyph_index(character), 1)
    offset = (scale - 1) * GLYPH_WIDTH // 2, (scale - 1) * GLYPH_HEIGHT // 2
    pyxel.pal(1, color)
    pyxel.blt(x + offset[0], y + offset[1], FONT.bank, u, v, GLYPH_WIDTH, GLYPH_HEIGHT, 0, 0, scale)
    pyxel.pal()
