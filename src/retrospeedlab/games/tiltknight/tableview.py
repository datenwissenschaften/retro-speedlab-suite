import pyxel

from retrospeedlab.games.shared.ram import Memory
from retrospeedlab.games.tiltknight import layout as at
from retrospeedlab.games.tiltknight.board import ARC, Ramp, Table
from retrospeedlab.games.tiltknight.codes import GATE, POST, SLING, TARGET
from retrospeedlab.games.tiltknight.draw import sprite, thick
from retrospeedlab.games.tiltknight.floorview import draw_floor_look
from retrospeedlab.games.tiltknight.geometry import Circle, Segment
from retrospeedlab.games.tiltknight.palette import (
    FLOOR_TINTS,
    GOLD,
    GREEN,
    INK,
    MINT,
    MIST,
    NIGHT,
    ORANGE,
    RED,
    SLATE,
    STONE,
    WHITE,
)
from retrospeedlab.games.tiltknight.stage import cleared, current_table, floor_index, in_endless
from retrospeedlab.games.tiltknight.targets import gate_open, next_shield
from retrospeedlab.games.tiltknight.tuning import (
    CAR_FRAMES,
    FIELD_LEFT,
    FIELD_RIGHT,
    FIELD_TOP,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)

PANEL_BRICK = 12
BLINK = 8
CHEVRONS = 3
CHEVRON_GAP = 9
CHEVRON_HALF = 4
SLING_FOOT = 12
SHIELD_HALF = 3
CAR_HALF = 4
CAR_DEPTH = 10
CORNER = (FIELD_RIGHT, FIELD_TOP)


def floor_look(ram: Memory) -> int:
    return cleared(ram) % (len(FLOOR_TINTS) - 1) if in_endless(ram) else floor_index(ram)


def draw_walls_outside() -> None:
    pyxel.cls(INK)
    for y in range(0, SCREEN_HEIGHT, PANEL_BRICK):
        offset = PANEL_BRICK if y // PANEL_BRICK % 2 else 0
        pyxel.line(0, y, SCREEN_WIDTH, y, NIGHT)
        for x in range(offset, SCREEN_WIDTH, PANEL_BRICK * 2):
            pyxel.line(x, y, x, y + PANEL_BRICK - 1, NIGHT)


def draw_backdrop(ram: Memory) -> None:
    look = floor_look(ram)
    draw_floor_look(look, *FLOOR_TINTS[look], ram[at.FRAME])
    pyxel.tri(FIELD_LEFT, FIELD_TOP, 62, FIELD_TOP, FIELD_LEFT, 42, INK)
    for start, end in zip(ARC, ARC[1:]):
        pyxel.tri(*start, *end, *CORNER, INK)


def draw_ramp(ram: Memory, ramp: Ramp) -> None:
    (mx1, my1), (mx2, my2) = ramp.gate.start, ramp.gate.end
    (bx1, by1), (bx2, by2) = ramp.walls[2].start, ramp.walls[2].end
    pyxel.tri(mx1, my1, mx2, my2, bx1, by1, SLATE)
    pyxel.tri(mx2, my2, bx1, by1, bx2, by2, SLATE)
    if not gate_open(ram):
        thick(ramp.gate.start, ramp.gate.end, STONE)
        pyxel.line(mx1, my1, mx2, my2, RED)
        return
    if ram[at.LIFT_CALLED]:
        drop = (CAR_FRAMES - ram[at.LIFT_CALLED]) * CAR_DEPTH // CAR_FRAMES
        pyxel.rect((bx1 + bx2) // 2 - CAR_HALF, min(by1, by2) - CAR_DEPTH + drop, CAR_HALF * 2, CAR_HALF, GOLD)
    lit = ram[at.FRAME] // BLINK % CHEVRONS
    for index in range(CHEVRONS):
        t = index * CHEVRON_GAP + CHEVRON_GAP
        mid_x = (mx1 + mx2) // 2 + ((bx1 + bx2) // 2 - (mx1 + mx2) // 2) * t // (CHEVRON_GAP * (CHEVRONS + 1))
        mid_y = (my1 + my2) // 2 + ((by1 + by2) // 2 - (my1 + my2) // 2) * t // (CHEVRON_GAP * (CHEVRONS + 1))
        color = MINT if index == lit else GREEN
        dx, dy = (bx1 + bx2 - mx1 - mx2) // 2, (by1 + by2 - my1 - my2) // 2
        length = max(1, abs(dx) + abs(dy))
        tip = mid_x + dx * CHEVRON_HALF // length, mid_y + dy * CHEVRON_HALF // length
        side = -dy * CHEVRON_HALF // length, dx * CHEVRON_HALF // length
        pyxel.line(mid_x + side[0], mid_y + side[1], tip[0], tip[1], color)
        pyxel.line(mid_x - side[0], mid_y - side[1], tip[0], tip[1], color)


def draw_circle(ram: Memory, shape: Circle) -> None:
    x, y = shape.center
    if shape.kind == POST:
        pyxel.circ(x, y, shape.radius, STONE)
        pyxel.circb(x, y, shape.radius, MIST)
        return
    flash = ram[at.BUMPER_FLASH + shape.index % at.BUMPER_SLOTS]
    pyxel.circ(x, y, shape.radius, GOLD if flash else ORANGE)
    pyxel.circb(x, y, shape.radius, WHITE if flash else GOLD)
    pyxel.circ(x, y, shape.radius // 2, WHITE if flash else RED)


def draw_segment(ram: Memory, shape: Segment) -> None:
    if shape.kind == TARGET:
        flash = ram[at.TARGET_FLASH + shape.index % at.TARGET_SLOTS]
        lit = ram[at.LIT] >> shape.index & 1
        aimed = shape.index == next_shield(ram[at.LIT]) and ram[at.FRAME] // BLINK % 2
        color = WHITE if flash or aimed else GOLD if lit else RED if shape.index == next_shield(ram[at.LIT]) else STONE
        thick(shape.start, shape.end, color)
        middle = shape.middle()
        name = "Lit shield" if lit else "Red shield" if shape.index == next_shield(ram[at.LIT]) else "Dark shield"
        sprite(name, middle[0] - SHIELD_HALF, middle[1] - SHIELD_HALF)
        return
    if shape.kind == SLING:
        thick(shape.start, shape.end, WHITE)
        return
    thick(shape.start, shape.end, MIST)


def draw_slings(table: Table) -> None:
    for shape in table.every_shape():
        if isinstance(shape, Segment) and shape.kind == SLING:
            top, bottom = shape.start, shape.end
            pyxel.tri(top[0], top[1], bottom[0], bottom[1], top[0], bottom[1] - SLING_FOOT, RED)


def draw_table(ram: Memory) -> None:
    table = current_table(ram)
    draw_walls_outside()
    draw_backdrop(ram)
    if table.ramp is not None:
        draw_ramp(ram, table.ramp)
    draw_slings(table)
    for shape in table.every_shape():
        if isinstance(shape, Circle):
            draw_circle(ram, shape)
        elif shape.kind != GATE:
            draw_segment(ram, shape)
