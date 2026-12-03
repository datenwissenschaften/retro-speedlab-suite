import pyxel

from retrospeedlab.games.comet_courier import layout as at
from retrospeedlab.games.comet_courier.actors import sprite
from retrospeedlab.games.comet_courier.boss import MAX_HP
from retrospeedlab.games.comet_courier.palette import BLACK, DUSK, EMBER, GOLD, RED, SLATE, STEEL, WHITE
from retrospeedlab.games.comet_courier.pip import Pip, load_pip
from retrospeedlab.games.comet_courier.sheet import FONT
from retrospeedlab.games.comet_courier.stages import STAGES, Stage
from retrospeedlab.games.comet_courier.tuning import BLAZE_HEAT, HEAT_MAX, MAX_HEALTH, PLAYFIELD_TOP, SCREEN_WIDTH
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write, write_centered, write_shadowed
from retrospeedlab.games.shared.ram import triple, word

ROW_ONE, ROW_TWO = 5, 18
LEFT_EDGE, RIGHT_EDGE = 6, 250
HEAT_X, HEAT_WIDTH, HEAT_HEIGHT = 124, 44, 7
BOSS_BAR_WIDTH = 96
STAGE_CENTER = 131
LESSON_Y = PLAYFIELD_TOP + 26
LESSONS = ((0, 300, "X: JUMP. HOLD IT TO GO HIGHER"), (300, 700, "Z: DASH THE WAY YOU HOLD"))
ENDLESS_LABEL = "ENDLESS"
SHADOW = (WHITE, BLACK)


def labelled(x: int, y: int, label: str, value: str) -> int:
    write(FONT, x, y, label, STEEL, 1)
    after = x + text_width(label, 1) + 4
    write(FONT, after, y, value, WHITE, 1)
    return after + text_width(value, 1)


def right_labelled(y: int, label: str, value: str) -> None:
    width = text_width(label, 1) + 4 + text_width(value, 1)
    labelled(RIGHT_EDGE - width, y, label, value)


def heat_bar(pip: Pip, frame: int) -> None:
    write(FONT, HEAT_X - 28, ROW_TWO, "HEAT", STEEL, 1)
    pyxel.rectb(HEAT_X, ROW_TWO, HEAT_WIDTH, HEAT_HEIGHT, SLATE)
    filled = (HEAT_WIDTH - 2) * pip.heat // HEAT_MAX
    color = (GOLD if frame // 3 % 2 else EMBER) if pip.blazing else RED
    pyxel.rect(HEAT_X + 1, ROW_TWO + 1, filled, HEAT_HEIGHT - 2, color)
    mark = HEAT_X + 1 + (HEAT_WIDTH - 2) * BLAZE_HEAT // HEAT_MAX
    pyxel.line(mark, ROW_TWO - 1, mark, ROW_TWO + HEAT_HEIGHT, WHITE)


def vitals(ram: bytes) -> None:
    for index in range(MAX_HEALTH):
        sprite("Heart" if index < ram[at.HEALTH] else "Empty heart", LEFT_EDGE + index * 9, ROW_TWO - 1, False)
    sprite("Extra life", LEFT_EDGE + 30, ROW_TWO - 1, False)
    write(FONT, LEFT_EDGE + 40, ROW_TWO, f"x{ram[at.LIVES]}", WHITE, 1)
    sprite("Star shard", LEFT_EDGE + 58, ROW_TWO - 1, False)
    write(FONT, LEFT_EDGE + 68, ROW_TWO, f"{ram[at.GEM_COUNT]:02d}", WHITE, 1)


def progress(ram: bytes) -> None:
    if not ram[at.ENDLESS]:
        name = STAGES[ram[at.LEVEL]].name
        write(FONT, STAGE_CENTER - text_width(name, 1) // 2, ROW_ONE, name, GOLD, 1)
        return
    cleared = str(word(ram, at.ENDLESS_CLEARED))
    width = text_width(ENDLESS_LABEL, 1) + 4 + text_width(cleared, 1)
    write(FONT, (SCREEN_WIDTH - width) // 2, ROW_ONE, ENDLESS_LABEL, GOLD, 1)
    write(FONT, (SCREEN_WIDTH + width) // 2 - text_width(cleared, 1), ROW_ONE, cleared, WHITE, 1)


def draw_hud(ram: bytes, pip: Pip, frame: int) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, PLAYFIELD_TOP, BLACK)
    pyxel.line(0, PLAYFIELD_TOP - 1, SCREEN_WIDTH, PLAYFIELD_TOP - 1, DUSK)
    labelled(LEFT_EDGE, ROW_ONE, "SCORE", f"{triple(ram, at.SCORE):07d}")
    progress(ram)
    right_labelled(ROW_ONE, "TIME", stopwatch(triple(ram, at.TIMER)))
    vitals(ram)
    heat_bar(pip, frame)
    right_labelled(ROW_TWO, "SPLIT", stopwatch(triple(ram, at.SPLIT)))


def draw_banners(ram: bytes, stage: Stage, frame: int) -> None:
    top = PLAYFIELD_TOP + 4
    if stage.boss is not None:
        write_shadowed(FONT, 8, top, "IRONMAW", (RED, BLACK), 1)
        pyxel.rectb(56, top, BOSS_BAR_WIDTH + 2, 7, WHITE)
        pyxel.rect(57, top + 1, BOSS_BAR_WIDTH * ram[at.BOSS_HP] // MAX_HP, 5, RED)
        top += 12
    if ram[at.COMBO] >= 2:
        color = GOLD if frame // 4 % 2 else WHITE
        write_centered(FONT, top, f"COMBO x{ram[at.COMBO]}", (color, BLACK), 2)
    draw_lesson(ram)


def draw_lesson(ram: bytes) -> None:
    if ram[at.ENDLESS] or ram[at.LEVEL]:
        return
    x = load_pip(ram).left
    for left, right, text in LESSONS:
        if left <= x < right:
            draw_card(FONT, LESSON_Y, text, (WHITE, BLACK))
