import pyxel

from retrospeedlab.games.cinderhook.hazards import STREAM_ON, STREAM_WARNING, drip_drop, stream_box, stream_state
from retrospeedlab.games.cinderhook.palette import BONE, CYAN, FOG, GOLD, NIGHT, ORANGE, SLATE, TEAL, WOOD
from retrospeedlab.games.cinderhook.terrain import HALF, Course
from retrospeedlab.games.cinderhook.tuning import DRIP_FORM, PLAYFIELD_TOP, SCREEN_WIDTH, TILE

MARGIN = 32
HEAT_STEP = 5
VENT_GLOW = 0.12
HEAT_COLORS = (GOLD, WOOD, BONE)


def on_screen(left: int, right: int) -> bool:
    return right >= -MARGIN and left <= SCREEN_WIDTH + MARGIN


def spout(x: int, y: int, width: int) -> None:
    pyxel.rect(x - 1, y - 3, width + 2, 4, SLATE)
    pyxel.line(x - 1, y - 3, x + width, y - 3, FOG)
    pyxel.line(x - 1, y, x + width, y, NIGHT)


def draw_drips(course: Course, clock: int, camera: int) -> None:
    for drip in course.drips:
        x = drip.x * TILE + HALF - camera
        if not on_screen(x, x):
            continue
        top = PLAYFIELD_TOP + (drip.y + 1) * TILE
        spout(x - 2, top, 4)
        moment = (clock + drip.phase) % drip.period
        drop = drip_drop(drip, clock)
        if drop is None and moment < DRIP_FORM:
            pyxel.circ(x, top + 1, moment * 3 // DRIP_FORM, CYAN)
        if drop is None:
            continue
        y = PLAYFIELD_TOP + drop[1]
        pyxel.line(x, y - 6, x, y - 2, TEAL)
        pyxel.circ(x, y, 2, CYAN)
        pyxel.pset(x - 1, y - 1, BONE)


def draw_streams(course: Course, clock: int, camera: int) -> None:
    for stream in course.streams:
        left, top, right, bottom = stream_box(stream)
        left, right = left - camera, right - camera
        if not on_screen(left, right):
            continue
        spout(left - 2, PLAYFIELD_TOP + top, right - left + 4)
        state = stream_state(stream, clock)
        if state == STREAM_WARNING:
            for lane in range(left + 1, right, 3):
                pyxel.pset(lane, PLAYFIELD_TOP + top + 2 + (clock + lane) % 9, CYAN)
        if state != STREAM_ON:
            continue
        pyxel.rect(left, PLAYFIELD_TOP + top + 1, right - left, bottom - top - 1, TEAL)
        for lane in range(left + 1, right - 1, 3):
            for y in range(top + (clock * 4 + lane * 5) % 12, bottom, 12):
                pyxel.line(lane, PLAYFIELD_TOP + y, lane, PLAYFIELD_TOP + min(bottom - 1, y + 5), CYAN)
        pyxel.line(left, PLAYFIELD_TOP + bottom - 1, right - 1, PLAYFIELD_TOP + bottom - 1, BONE)


def heat(left: int, right: int, top: int, bottom: int, clock: int) -> None:
    height = bottom - top
    for lane in range(left + 2, right - 1, HEAT_STEP):
        rise = (clock * 3 + lane * 37) % height
        y = bottom - rise
        sway = (rise // 6 + lane) % 3 - 1
        color = HEAT_COLORS[(lane // HEAT_STEP + rise // 24) % len(HEAT_COLORS)]
        pyxel.line(lane + sway, y, lane + sway, min(bottom, y + 6), color)
        pyxel.pset(lane - sway, max(top, y - 9), ORANGE)


def draw_vents(course: Course, clock: int, camera: int) -> None:
    for vent in course.vents:
        left, right = vent.x * TILE - camera, (vent.x + vent.width) * TILE - camera
        if not on_screen(left, right):
            continue
        top, bottom = PLAYFIELD_TOP + vent.y * TILE, PLAYFIELD_TOP + vent.bottom * TILE
        pyxel.dither(VENT_GLOW)
        pyxel.rect(left, top, right - left, bottom - top, ORANGE)
        pyxel.dither(1.0)
        for edge in (left, right - 1):
            for y in range(top + clock % 4, bottom, 4):
                pyxel.pset(edge, y, ORANGE)
        heat(left, right, top, bottom, clock)
        pyxel.rect(left, bottom - 3, right - left, 3, SLATE)
        for slot in range(left + 1, right - 1, 3):
            pyxel.pset(slot, bottom - 2, NIGHT)
