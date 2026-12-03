import pyxel

from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple
from retrospeedlab.games.sluicewell import layout as at
from retrospeedlab.games.sluicewell.codes import CLEAR, FINALE
from retrospeedlab.games.sluicewell.draw import centered, label, mini_block, sprite
from retrospeedlab.games.sluicewell.locks import LOCKS
from retrospeedlab.games.sluicewell.palette import DEEP, FOAM, INK, MIST, RIVER, SAND, SLATE, SPRAY, STEEL, TIMBER
from retrospeedlab.games.sluicewell.stage import cleared, current_lock, in_endless
from retrospeedlab.games.sluicewell.stones import stone_cells
from retrospeedlab.games.sluicewell.tuning import MAX_WATER, QUEUE_LENGTH
from retrospeedlab.games.sluicewell.water import water_rows

LEFT_CENTER, RIGHT_CENTER = 32, 224
CHAMBER_LEFT, CHAMBER_TOP, CHAMBER_WIDTH, CHAMBER_HEIGHT = 10, 40, 44, 140
CHAMBER_FLOOR = 24
CHAMBER_BOTTOM = CHAMBER_TOP + CHAMBER_HEIGHT
WALL, COURSE, TICK = 4, 6, 4
GATE_LEAF, GATE_HEIGHT = 6, 8
BARGE_WIDTH, BARGE_DRAFT = 28, 7
NEXT_SIZES = (8, 6)
NEXT_TOPS = (22, 50)
GAUGE_LEFT, GAUGE_WIDTH, GAUGE_HEIGHT = 200, 48, 6


def chamber_fill(ram: Memory) -> float:
    if ram[at.MODE] in (CLEAR, FINALE):
        return 1.0
    quota = current_lock(ram).quota
    return min(1.0, ram[at.ROWS_CLEARED] / quota)


def chamber_level(fill: float) -> int:
    return CHAMBER_BOTTOM - CHAMBER_FLOOR - round((CHAMBER_HEIGHT - CHAMBER_FLOOR) * fill)


def draw_walls() -> None:
    for side in (CHAMBER_LEFT - WALL, CHAMBER_LEFT + CHAMBER_WIDTH):
        pyxel.rect(side, CHAMBER_TOP, WALL, CHAMBER_HEIGHT, STEEL)
        for y in range(CHAMBER_TOP, CHAMBER_BOTTOM, COURSE):
            pyxel.line(side, y, side + WALL - 1, y, SLATE)
    pyxel.rect(CHAMBER_LEFT - WALL, CHAMBER_BOTTOM, CHAMBER_WIDTH + 2 * WALL, WALL, STEEL)


def draw_ticks(ram: Memory, level: int) -> None:
    quota = current_lock(ram).quota
    right = CHAMBER_LEFT + CHAMBER_WIDTH - 1
    for row in range(1, quota + 1):
        y = chamber_level(row / quota)
        pyxel.line(right - TICK, y, right, y, SPRAY if y >= level else STEEL)


def draw_gate(opened: bool) -> None:
    if opened:
        pyxel.rect(CHAMBER_LEFT, CHAMBER_TOP, GATE_LEAF, GATE_HEIGHT, TIMBER)
        pyxel.rect(CHAMBER_LEFT + CHAMBER_WIDTH - GATE_LEAF, CHAMBER_TOP, GATE_LEAF, GATE_HEIGHT, TIMBER)
        return
    middle = CHAMBER_TOP + GATE_HEIGHT // 2
    pyxel.rect(CHAMBER_LEFT, CHAMBER_TOP, CHAMBER_WIDTH, GATE_HEIGHT, TIMBER)
    pyxel.line(CHAMBER_LEFT, middle, CHAMBER_LEFT + CHAMBER_WIDTH - 1, middle, INK)
    pyxel.line(LEFT_CENTER, CHAMBER_TOP, LEFT_CENTER, CHAMBER_TOP + GATE_HEIGHT - 1, INK)


def draw_chamber(ram: Memory) -> None:
    pyxel.rect(CHAMBER_LEFT, CHAMBER_TOP, CHAMBER_WIDTH, CHAMBER_HEIGHT, INK)
    level = chamber_level(chamber_fill(ram))
    pyxel.rect(CHAMBER_LEFT, level, CHAMBER_WIDTH, CHAMBER_BOTTOM - level, DEEP)
    pyxel.line(CHAMBER_LEFT, level, CHAMBER_LEFT + CHAMBER_WIDTH - 1, level, SPRAY)
    draw_ticks(ram, level)
    draw_walls()
    draw_gate(ram[at.MODE] == FINALE)
    sprite("Barge", LEFT_CENTER - BARGE_WIDTH // 2, level - BARGE_DRAFT)


def draw_lock_title(ram: Memory) -> None:
    if in_endless(ram):
        centered(LEFT_CENTER, 10, f"ENDLESS {cleared(ram) + 1}", SPRAY, 1)
    else:
        centered(LEFT_CENTER, 10, f"LOCK {min(ram[at.LOCK], len(LOCKS) - 1) + 1}/{len(LOCKS)}", SAND, 1)
    centered(LEFT_CENTER, 22, current_lock(ram).name, MIST, 1)


def draw_left(ram: Memory) -> None:
    draw_lock_title(ram)
    draw_chamber(ram)
    centered(LEFT_CENTER, 188, "ROWS", MIST, 1)
    quota = current_lock(ram).quota
    centered(LEFT_CENTER, 200, f"{min(ram[at.ROWS_CLEARED], quota)}/{quota}", FOAM, 2)


def draw_next_stone(kind: int, top: int, size: int) -> None:
    cells = stone_cells(kind, 0)
    width = (max(x for x, _ in cells) + 1) * size
    first = min(y for _, y in cells)
    for x, y in cells:
        mini_block(kind + 1, RIGHT_CENTER - width // 2 + x * size, top + (y - first) * size, size)


def draw_water_gauge(ram: Memory) -> None:
    label(GAUGE_LEFT, 104, "WATER", MIST, 1)
    pyxel.rect(GAUGE_LEFT, 114, GAUGE_WIDTH, GAUGE_HEIGHT, INK)
    pyxel.rect(GAUGE_LEFT, 114, -(-GAUGE_WIDTH * ram[at.WATER] // MAX_WATER), GAUGE_HEIGHT, RIVER)
    pyxel.rectb(GAUGE_LEFT - 1, 113, GAUGE_WIDTH + 2, GAUGE_HEIGHT + 2, STEEL)
    rows = water_rows(ram)
    label(GAUGE_LEFT, 124, f"{rows} ROW" if rows == 1 else f"{rows} ROWS", SPRAY, 1)


def draw_right(ram: Memory) -> None:
    centered(RIGHT_CENTER, 10, "NEXT", MIST, 1)
    for index in range(QUEUE_LENGTH):
        draw_next_stone(ram[at.QUEUE + index], NEXT_TOPS[index], NEXT_SIZES[index])
    centered(RIGHT_CENTER, 76, "TIME", MIST, 1)
    centered(RIGHT_CENTER, 86, stopwatch(triple(ram, at.TIMER)), FOAM, 1)
    draw_water_gauge(ram)
    if in_endless(ram):
        centered(RIGHT_CENTER, 196, "LOCKS", MIST, 1)
        centered(RIGHT_CENTER, 206, str(cleared(ram)), SPRAY, 2)
