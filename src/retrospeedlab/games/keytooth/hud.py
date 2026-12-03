import pyxel

from retrospeedlab.games.keytooth import layout as at
from retrospeedlab.games.keytooth.codes import (
    CLEAR_BANNER,
    EAST,
    FLOOR_BANNER,
    LOCK_BANNER,
    LOCKED,
    PLAY,
    RELIC_BANNER,
    SOUTH,
)
from retrospeedlab.games.keytooth.draw import faded, solid, sprite
from retrospeedlab.games.keytooth.endless_run import floors_cleared
from retrospeedlab.games.keytooth.palette import BONE, DUSK, GOLD, INK, MIST, RED, STONE
from retrospeedlab.games.keytooth.plans import FloorPlan, edge_of
from retrospeedlab.games.keytooth.sheet import FONT, RELIC_ICONS
from retrospeedlab.games.keytooth.stage import floor_plan, in_endless, opened
from retrospeedlab.games.keytooth.themes import THEMES
from retrospeedlab.games.keytooth.tuning import (
    BANNER_FRAMES,
    GRID,
    GRIND_FRAMES,
    MAX_TEETH,
    PLAYFIELD_TOP,
    ROOM_HEIGHT,
    SCREEN_WIDTH,
)
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write, write_shadowed
from retrospeedlab.games.shared.ram import Memory, triple, word

ROW_ONE, ROW_TWO = 4, 18
LEFT_EDGE, TIME_EDGE = 6, 206
MAP_LEFT, MAP_TOP = 214, 2
CELL_WIDTH, CELL_HEIGHT, CELL_GAP = 8, 5, 2
TOOTH_STEP = 9
GRIND_WIDTH = 8
RELIC_LEFT = LEFT_EDGE + MAX_TEETH * TOOTH_STEP + 6
RELIC_STEP = 10
BANNER_HEIGHT = 30
SLIDE = 10
SLIDE_STEP = 26
LESSON_MARGIN = 12
RELIC_TEXT = (
    ("IRON FANG", "YOUR BITE HITS TWICE AS HARD"),
    ("SPRING COIL", "YOUR DASH COMES BACK TWICE AS FAST"),
    ("WAX MOLD", "ONE LOCK PER FLOOR OPENS FOR FREE"),
    ("GILT PLATE", "SHRUG OFF THE FIRST HIT IN EVERY ROOM"),
    ("SPARE TEETH", "YOU HAD IT ALREADY: TWO TEETH GROW BACK"),
)


def right_text(y: int, label: str, value: str, color: int) -> None:
    width = text_width(label, 1) + 4 + text_width(value, 1)
    write(FONT, TIME_EDGE - width, y, label, STONE, 1)
    write(FONT, TIME_EDGE - text_width(value, 1), y, value, color, 1)


def draw_heading(ram: Memory, plan: FloorPlan) -> None:
    accent = THEMES[plan.theme].accent
    if in_endless(ram):
        write(FONT, LEFT_EDGE, ROW_ONE, "ENDLESS", GOLD, 1)
        write(FONT, LEFT_EDGE + 50, ROW_ONE, f"FLOOR {floors_cleared(ram) + 1}", accent, 1)
        return
    write(FONT, LEFT_EDGE, ROW_ONE, f"{ram[at.DEPTH] + 1}", GOLD, 1)
    write(FONT, LEFT_EDGE + 10, ROW_ONE, plan.name, accent, 1)


def draw_teeth_row(ram: Memory) -> None:
    for index in range(MAX_TEETH):
        sprite("Tooth" if index < ram[at.TEETH] else "Socket", LEFT_EDGE + index * TOOTH_STEP, ROW_TWO - 1, False)
    if not ram[at.TEETH]:
        pyxel.rect(LEFT_EDGE, ROW_TWO + 8, GRIND_WIDTH * word(ram, at.GRIND) // GRIND_FRAMES + 1, 2, GOLD)
    for relic in range(len(RELIC_ICONS) - 1):
        if ram[at.RELICS] >> relic & 1:
            sprite(RELIC_ICONS[relic], RELIC_LEFT + relic * RELIC_STEP, ROW_TWO - 1, False)


def cell_box(index: int) -> tuple[int, int]:
    row, column = divmod(index, GRID)
    return MAP_LEFT + column * (CELL_WIDTH + CELL_GAP), MAP_TOP + row * (CELL_HEIGHT + CELL_GAP)


def draw_link(ram: Memory, plan: FloorPlan, index: int, direction: int) -> None:
    edge = edge_of(index, direction)
    if edge is None or not plan.doors[edge]:
        return
    x, y = cell_box(index)
    color = RED if plan.doors[edge] == LOCKED and not opened(ram, edge) else MIST
    if direction == EAST:
        pyxel.rect(x + CELL_WIDTH, y + CELL_HEIGHT // 2, CELL_GAP, 1, color)
    else:
        pyxel.rect(x + CELL_WIDTH // 2 - 1, y + CELL_HEIGHT, 2, CELL_GAP, color)


def draw_map(ram: Memory, plan: FloorPlan) -> None:
    visited, here, goal = word(ram, at.VISITED), ram[at.ROOM], plan.exit_room()
    for index, room in enumerate(plan.rooms):
        if room is None:
            continue
        x, y = cell_box(index)
        if index == here:
            pyxel.rect(x, y, CELL_WIDTH, CELL_HEIGHT, GOLD if ram[at.FRAME] // 16 % 2 else BONE)
        elif visited >> index & 1:
            pyxel.rect(x, y, CELL_WIDTH, CELL_HEIGHT, STONE)
        else:
            pyxel.rectb(x, y, CELL_WIDTH, CELL_HEIGHT, DUSK)
        if index == goal and index != here:
            pyxel.rect(x + 3, y + 1, 2, 3, RED if room.boss else GOLD)
        draw_link(ram, plan, index, EAST)
        draw_link(ram, plan, index, SOUTH)


def draw_hud(ram: Memory) -> None:
    plan = floor_plan(ram)
    pyxel.rect(0, 0, SCREEN_WIDTH, PLAYFIELD_TOP, INK)
    pyxel.line(0, PLAYFIELD_TOP - 1, SCREEN_WIDTH, PLAYFIELD_TOP - 1, THEMES[plan.theme].accent)
    draw_heading(ram, plan)
    right_text(ROW_ONE, "TIME", stopwatch(triple(ram, at.TIMER)), BONE)
    draw_teeth_row(ram)
    if in_endless(ram):
        right_text(ROW_TWO, "FOES", f"{word(ram, at.KILLS)}", MIST)
    else:
        right_text(ROW_TWO, "SPLIT", stopwatch(triple(ram, at.SPLIT)), MIST)
    draw_map(ram, plan)


def banner_offset(left: int) -> int:
    shown = BANNER_FRAMES - left
    if shown < SLIDE:
        return (SLIDE - shown) * SLIDE_STEP
    if left < SLIDE:
        return -(SLIDE - left) * SLIDE_STEP
    return 0


def banner_text(ram: Memory, plan: FloorPlan) -> tuple[str, str]:
    kind = ram[at.BANNER_KIND]
    if kind == FLOOR_BANNER:
        tag = f"ENDLESS FLOOR {floors_cleared(ram) + 1}" if in_endless(ram) else f"FLOOR {ram[at.DEPTH] + 1}"
        return tag, plan.name
    if kind == RELIC_BANNER:
        name, text = RELIC_TEXT[min(ram[at.BANNER_VALUE], len(RELIC_TEXT) - 1)]
        return text, name
    if kind == CLEAR_BANNER:
        return "THE ROOM FALLS SILENT", "BARS LIFTED"
    if kind == LOCK_BANNER:
        return "WAIT, AND A NEW TOOTH GRINDS IN", "NO TEETH LEFT"
    return "", ""


def draw_banner(ram: Memory) -> None:
    left = ram[at.BANNER]
    if not left:
        return
    plan = floor_plan(ram)
    offset = banner_offset(left)
    hero_low = word(ram, at.HERO_Y) // 16 > ROOM_HEIGHT // 2
    top = PLAYFIELD_TOP + (8 if hero_low else ROOM_HEIGHT - BANNER_HEIGHT - 8)
    small, big = banner_text(ram, plan)
    accent = THEMES[plan.theme].accent
    faded(0.75)
    pyxel.rect(offset, top, SCREEN_WIDTH, BANNER_HEIGHT, INK)
    solid()
    pyxel.line(offset, top, offset + SCREEN_WIDTH, top, accent)
    pyxel.line(offset, top + BANNER_HEIGHT - 1, offset + SCREEN_WIDTH, top + BANNER_HEIGHT - 1, accent)
    write_shadowed(FONT, offset + (SCREEN_WIDTH - text_width(small, 1)) // 2, top + 4, small, (MIST, INK), 1)
    write_shadowed(FONT, offset + (SCREEN_WIDTH - text_width(big, 2)) // 2, top + 13, big, (GOLD, INK), 2)


def lesson(ram: Memory) -> str:
    if not word(ram, at.KILLS):
        return "X: BITE   Z: DASH"
    return "" if ram[at.DOORS] else "A LOCKED DOOR COSTS ONE TOOTH"


def draw_lesson(ram: Memory) -> None:
    if ram[at.MODE] != PLAY or in_endless(ram) or ram[at.DEPTH] or ram[at.BANNER]:
        return
    text = lesson(ram)
    if not text:
        return
    hero_low = word(ram, at.HERO_Y) // 16 > ROOM_HEIGHT // 2
    draw_card(FONT, PLAYFIELD_TOP + (LESSON_MARGIN if hero_low else ROOM_HEIGHT - 2 * LESSON_MARGIN), text, (BONE, INK))
