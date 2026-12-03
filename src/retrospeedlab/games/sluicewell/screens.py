import pyxel

from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text
from retrospeedlab.games.sluicewell import layout as at
from retrospeedlab.games.sluicewell.draw import big_text, block, centered, label, masonry
from retrospeedlab.games.sluicewell.locks import LOCKS
from retrospeedlab.games.sluicewell.palette import BRICK, CLEAR_KEY, DEEP, FOAM, INK, MIST, SAND, SPRAY, STEEL, TIMBER
from retrospeedlab.games.sluicewell.sheet import FONT, spot
from retrospeedlab.games.sluicewell.tuning import CELL, SCREEN_WIDTH

NUMBER = 10
HOOK = "STONE SINKS. WATER RISES. BARGE WAITS."
TITLE_INK = TitleInk(FOAM, INK, SAND)
CENTER = SCREEN_WIDTH // 2
SCENE_LEFT, SCENE_TOP, SCENE_COLUMNS, SCENE_ROWS = 80, 96, 6, 7
KEEPER_SCALE = 2
KEEPER_GAP = 22
KEEPER_SWAY = 24
PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT = 20, 4, 216, 180
SCENE_STACK = ((0, 6, 4), (1, 6, 2), (2, 6, 3), (4, 6, 6), (5, 6, 1), (0, 5, 4), (5, 5, 1), (4, 5, 6))
SCENE_WATER = 26
DROP_CYCLE = 96
DROP_COLUMN, DROP_KIND = 3, 1
DROP_ROWS = (0, 1, 2, 3, 4, 5, 6, 6)
BLINK = 16
SPLIT_TOP, SPLIT_GAP = 92, 10
SPLIT_NAME_X, SPLIT_TIME_X = 64, 150


def scene_cell(column: int, row: int) -> tuple[int, int]:
    return SCENE_LEFT + column * CELL, SCENE_TOP + row * CELL


def draw_scene(frame: int) -> None:
    width, height = SCENE_COLUMNS * CELL, SCENE_ROWS * CELL
    surface = SCENE_TOP + height - SCENE_WATER
    pyxel.rect(SCENE_LEFT - 4, SCENE_TOP - 4, width + 8, height + 8, STEEL)
    pyxel.rect(SCENE_LEFT, SCENE_TOP, width, height, INK)
    pyxel.rect(SCENE_LEFT, surface, width, SCENE_WATER, DEEP)
    for column, row, cell in SCENE_STACK:
        block(cell, *scene_cell(column, row))
    phase = frame * len(DROP_ROWS) // DROP_CYCLE % len(DROP_ROWS)
    block(DROP_KIND, *scene_cell(DROP_COLUMN, DROP_ROWS[phase]))
    pyxel.line(SCENE_LEFT, surface, SCENE_LEFT + width - 1, surface, SPRAY)
    draw_keeper(SCENE_LEFT + width + KEEPER_GAP, SCENE_TOP + height + 4, frame)


def draw_keeper(x: int, floor: int, frame: int) -> None:
    placement = spot("Keeper")
    lean = -1 if frame // KEEPER_SWAY % 2 else 1
    top = floor - placement.height * KEEPER_SCALE
    pyxel.line(x - 6, floor - 1, x - 6 + lean * 4, top - 10, TIMBER)
    pyxel.blt(
        x + placement.width // 2,
        top + placement.height // 2 + (frame // KEEPER_SWAY % 2),
        placement.bank,
        placement.x,
        placement.y,
        placement.width,
        placement.height,
        CLEAR_KEY,
        scale=KEEPER_SCALE,
    )


def draw_title(ram: Memory) -> None:
    masonry()
    big_text(CENTER, LOGO_Y, "LOCKKEEPER", (SPRAY, DEEP), 2)
    big_text(CENTER, LOGO_Y + 20, "WREN", (SPRAY, DEEP), 2)
    draw_scene(ram[at.FRAME])
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[at.UNLOCKED]), ram[at.FRAME], TITLE_INK)


def panel() -> None:
    pyxel.rect(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT, INK)
    pyxel.rectb(PANEL_LEFT, PANEL_TOP, PANEL_WIDTH, PANEL_HEIGHT, STEEL)


def draw_splits(ram: Memory) -> None:
    for index, lock in enumerate(LOCKS):
        y = SPLIT_TOP + index * SPLIT_GAP
        label(SPLIT_NAME_X, y, lock.name, MIST, 1)
        label(SPLIT_TIME_X, y, stopwatch(triple(ram, at.LOCK_SPLITS + index * at.SPLIT_SIZE)), FOAM, 1)


def draw_win(ram: Memory) -> None:
    masonry()
    panel()
    write_centered(FONT, 10, "BARGE THROUGH", (SPRAY, DEEP), 2)
    centered(CENTER, 32, "SIX LOCKS DOWN. KETTLE ON, WREN.", SAND, 1)
    big_text(CENTER, 50, stopwatch(triple(ram, at.TIMER)), (FOAM, INK), 3)
    draw_splits(ram)
    stats = f"ROWS {word(ram, at.TOTAL_ROWS)}  STONES {word(ram, at.TOTAL_STONES)}  SLUICES {word(ram, at.SLUICES)}"
    centered(CENTER, 156, stats, STEEL, 1)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        centered(CENTER, 168, "ENTER: TITLE", SAND, 1)


def draw_over(ram: Memory) -> None:
    masonry()
    panel()
    write_centered(FONT, 30, "THE LOCK JAMMED", (BRICK, INK), 2)
    centered(CENTER, 50, "THE BARGE TURNS BACK", MIST, 1)
    centered(CENTER, 64, "LOCKS CLEARED", MIST, 1)
    big_text(CENTER, 78, str(word(ram, at.CLEARED)), (SAND, INK), 3)
    centered(CENTER, 116, f"ROWS {word(ram, at.TOTAL_ROWS)}  SLUICES {word(ram, at.SLUICES)}", STEEL, 1)
    centered(CENTER, 128, f"TIME {stopwatch(triple(ram, at.TIMER))}", FOAM, 1)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK % 2:
        centered(CENTER, 152, "ENTER: TITLE", SAND, 1)
