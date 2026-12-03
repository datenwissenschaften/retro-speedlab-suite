import pyxel

from retrospeedlab.games.cinderhook import layout as at
from retrospeedlab.games.cinderhook.anchors import anchor_point, broken, strain
from retrospeedlab.games.cinderhook.codes import FRAYED, LANTERN, ROPE_FLYING, ROPE_TAUT
from retrospeedlab.games.cinderhook.draw import glow, sprite
from retrospeedlab.games.cinderhook.palette import BARK, BONE, GOLD, ORANGE, PINK, RED, SLATE, TEAL, WOOD
from retrospeedlab.games.cinderhook.pickups import brazier_spot, lit, spool_taken
from retrospeedlab.games.cinderhook.terrain import HALF, Anchor, Course
from retrospeedlab.games.cinderhook.tuning import PLAYFIELD_TOP, SCREEN_WIDTH, TILE
from retrospeedlab.games.shared.ram import word

CHAIN_STEP = 3
VIEW_MARGIN = 24
BRACKET = 7
BRACKET_ARM = 3
LANTERN_DROP = 6
BUNTING_REACH = 140
BUNTING_SAG = 10
FLAG_GAP = 8
FLAG_COLORS = (RED, GOLD, TEAL, PINK)


def visible(x: int) -> bool:
    return -VIEW_MARGIN <= x <= SCREEN_WIDTH + VIEW_MARGIN


def hanger(x: int, y: int, color: int) -> None:
    for dot in range(PLAYFIELD_TOP + (x % CHAIN_STEP), y - 4, CHAIN_STEP):
        pyxel.pset(x, dot, color)


def wire(anchor: Anchor, camera: int) -> None:
    x, y = anchor.x * TILE + HALF - camera, PLAYFIELD_TOP + anchor.y * TILE + HALF - 7
    reach_x, reach_y = anchor.sway_x + 10, anchor.sway_y + (10 if anchor.sway_y else 0)
    pyxel.line(x - reach_x, y - reach_y, x + reach_x, y + reach_y, SLATE)
    for end in (-1, 1):
        pyxel.rect(x + end * reach_x - 1, y + end * reach_y - 1, 3, 3, BARK)


def bracket(x: int, y: int, color: int) -> None:
    for side_x in (-1, 1):
        for side_y in (-1, 1):
            corner = (x + side_x * BRACKET, y + side_y * BRACKET)
            pyxel.line(corner[0], corner[1], corner[0] - side_x * BRACKET_ARM, corner[1], color)
            pyxel.line(corner[0], corner[1], corner[0], corner[1] - side_y * BRACKET_ARM, color)


def draw_anchor(ram: bytes, course: Course, index: int, camera: int, frame: int) -> None:
    anchor = course.anchors[index]
    x, y = anchor_point(anchor, word(ram, at.STAGE_CLOCK))
    x, y = x - camera, y + PLAYFIELD_TOP
    if not visible(x):
        return
    held = ram[at.ROPE] in (ROPE_FLYING, ROPE_TAUT) and ram[at.ANCHOR] == index
    if anchor.kind == LANTERN:
        wire(anchor, camera)
        glow(x, y, 10, ORANGE, 0.25)
        sprite("Lantern", x - 5, y - 6, False)
    elif anchor.kind == FRAYED:
        hanger(x, y, WOOD)
        if broken(ram, course, index):
            pyxel.line(x, y - 6, x + 1, y - 2, BARK)
            return
        jitter = (frame % 2) * 2 - 1 if strain(ram, index) and held else 0
        sprite("Frayed ring", x - 4 + jitter, y - 4, False)
    else:
        hanger(x, y, SLATE)
        paper_lantern(x, y + LANTERN_DROP, index, frame)
        sprite("Ring", x - 4, y - 4, False)
    if held:
        glow(x, y, 7, GOLD, 0.4)
    elif ram[at.TARGET] == index and ram[at.ROPE] != ROPE_TAUT:
        bracket(x, y, GOLD if frame // 4 % 2 else BONE)


def paper_lantern(x: int, y: int, index: int, frame: int) -> None:
    pyxel.line(x, y - 3, x, y - 1, BARK)
    glow(x, y + 3, 5 + frame // 12 % 2, ORANGE, 0.2)
    pyxel.elli(x - 3, y, 7, 7, RED if index % 2 else ORANGE)
    pyxel.line(x - 2, y + 3, x + 2, y + 3, GOLD)
    pyxel.pset(x, y + 7, GOLD)


def bunting(start: tuple[int, int], end: tuple[int, int], index: int) -> None:
    (ax, ay), (bx, by) = start, end
    span = bx - ax
    if span <= 0 or span > BUNTING_REACH:
        return
    previous = start
    for step in range(1, span // FLAG_GAP + 1):
        t = step * FLAG_GAP
        sag = BUNTING_SAG * 4 * t * (span - t) // (span * span)
        point = (ax + t, ay + (by - ay) * t // span + sag)
        pyxel.line(previous[0], previous[1], point[0], point[1], BARK)
        color = FLAG_COLORS[(index + step) % len(FLAG_COLORS)]
        pyxel.tri(point[0] - 2, point[1], point[0] + 2, point[1], point[0], point[1] + 4, color)
        previous = point
    pyxel.line(previous[0], previous[1], bx, by, BARK)


def draw_bunting(ram: bytes, course: Course, indices: range, camera: int) -> None:
    clock = word(ram, at.STAGE_CLOCK)
    points = [anchor_point(course.anchors[index], clock) for index in indices]
    for index, (start, end) in enumerate(zip(points, points[1:])):
        bunting((start[0] - camera, start[1] + PLAYFIELD_TOP), (end[0] - camera, end[1] + PLAYFIELD_TOP), index)


def draw_anchors(ram: bytes, course: Course, camera: int, frame: int) -> None:
    indices = course.nearby(camera + SCREEN_WIDTH // 2, SCREEN_WIDTH)
    draw_bunting(ram, course, indices, camera)
    for index in indices:
        draw_anchor(ram, course, index, camera, frame)


def draw_spools(ram: bytes, course: Course, camera: int, frame: int) -> None:
    for index, spool in enumerate(course.spools):
        x = spool.x * TILE + HALF - camera
        if spool_taken(ram, index) or not visible(x):
            continue
        y = PLAYFIELD_TOP + spool.y * TILE + HALF + (frame // 10 % 2)
        glow(x, y, 9 + frame // 6 % 2, GOLD, 0.3)
        sprite("Spool", x - 5, y - 4, False)


def flame(x: int, y: int, size: int, frame: int) -> None:
    lick = frame // 3 % 3 - 1
    pyxel.circ(x, y, size, RED)
    pyxel.circ(x + lick, y - size // 2, size - 1, ORANGE)
    pyxel.circ(x - lick, y - size + 1, max(1, size - 3), GOLD)
    pyxel.pset(x + lick, y - size * 2 + 1, ORANGE)


def draw_braziers(ram: bytes, course: Course, camera: int, frame: int) -> None:
    for index, brazier in enumerate(course.braziers):
        x, top = brazier_spot(brazier)
        x -= camera
        if not visible(x):
            continue
        y = PLAYFIELD_TOP + top
        if lit(ram, index):
            glow(x, y - 12, 16, ORANGE, 0.25)
            flame(x, y - 11, 4, frame + index)
        else:
            pyxel.pset(x, y - 11 - frame // 12 % 3, SLATE)
        sprite("Brazier", x - 5, y - 10, False)
