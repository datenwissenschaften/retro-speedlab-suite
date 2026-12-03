import pyxel

from retrospeedlab.games.saltskid.course import Course
from retrospeedlab.games.saltskid.draw import Paint, Pose, draw_shadow, draw_skiff
from retrospeedlab.games.saltskid.layout import FRAME
from retrospeedlab.games.saltskid.looks import LOOKS, PLAYER, SAIL_COLORS
from retrospeedlab.games.saltskid.palette import GOLD, ORANGE, SALT
from retrospeedlab.games.saltskid.rivals import RivalView, rival_views
from retrospeedlab.games.saltskid.skiff import Skiff
from retrospeedlab.games.saltskid.trig import STEP_SHIFT, TURN
from retrospeedlab.games.saltskid.tuning import HUD_HEIGHT
from retrospeedlab.games.shared.ram import Memory

SLIDE_ANGLE = TURN // 96
SKIFF_SCALE = 1.3
LIFT_DIVISOR = 3
GLOW_RADIUS = 9
BOOST_BLINK = 4


def lift(skiff: Skiff) -> int:
    if not skiff.air or not skiff.air_total:
        return 0
    flown = skiff.air_total - skiff.air
    return 4 * flown * skiff.air // max(1, skiff.air_total * LIFT_DIVISOR)


def draw_glow(x: float, y: float, frame: int) -> None:
    pyxel.dither(0.5)
    pyxel.circ(x, y, GLOW_RADIUS + frame // BOOST_BLINK % 2, ORANGE if frame // BOOST_BLINK % 2 else GOLD)
    pyxel.dither(1.0)


def draw_player(ram: Memory, skiff: Skiff, camera: tuple[int, int]) -> None:
    look = LOOKS[PLAYER]
    height = lift(skiff)
    x, y = skiff.px - camera[0], skiff.py - camera[1] + HUD_HEIGHT
    pose = Pose(x, y - height, skiff.heading, SKIFF_SCALE + height / 24)
    draw_shadow(Pose(x, y, skiff.heading, SKIFF_SCALE), height)
    if skiff.boost:
        draw_glow(pose.x, pose.y, ram[FRAME])
    side = -1 if skiff.slip > 0 else 1
    draw_skiff(pose, Paint(look.hull, look.trim, SAIL_COLORS[min(3, skiff.sail)] if skiff.sail else look.sail, side))


def rival_paint(course: Course, view: RivalView) -> Paint:
    look = LOOKS[course.rivals[view.slot].look]
    return Paint(look.hull, look.trim, SALT if view.boost else look.sail, -1 if view.slide > 0 else 1)


def draw_rival(ram: Memory, course: Course, view: RivalView, camera: tuple[int, int]) -> None:
    x, y = view.x - camera[0], view.y - camera[1] + HUD_HEIGHT
    angle = (view.facing << STEP_SHIFT) + view.slide * SLIDE_ANGLE
    draw_shadow(Pose(x, y, angle, SKIFF_SCALE), 0)
    if view.boost:
        draw_glow(x, y, ram[FRAME])
    draw_skiff(Pose(x, y, angle, SKIFF_SCALE), rival_paint(course, view))


def draw_rivals(ram: Memory, course: Course, camera: tuple[int, int]) -> None:
    for view in rival_views(ram):
        draw_rival(ram, course, view, camera)
