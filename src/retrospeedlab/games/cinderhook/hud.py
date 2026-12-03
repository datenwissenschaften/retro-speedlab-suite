import pyxel

from retrospeedlab.games.cinderhook import layout as at
from retrospeedlab.games.cinderhook.boss import MAX_HP
from retrospeedlab.games.cinderhook.codes import DYING
from retrospeedlab.games.cinderhook.courses import current_course
from retrospeedlab.games.cinderhook.draw import tile
from retrospeedlab.games.cinderhook.motion import hero_pixel
from retrospeedlab.games.cinderhook.palette import BONE, CYAN, FOG, GOLD, INK, NIGHT, ORANGE, PINK, RED, SLATE
from retrospeedlab.games.cinderhook.pickups import brazier_spot, lit
from retrospeedlab.games.cinderhook.sheet import FONT
from retrospeedlab.games.cinderhook.stages import in_boss_stage
from retrospeedlab.games.cinderhook.themes import THEMES
from retrospeedlab.games.cinderhook.tuning import BANNER_FRAMES, PLAYFIELD_TOP, SCREEN_WIDTH, WICK_MAX
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write, write_shadowed
from retrospeedlab.games.shared.ram import triple, word

ROW_ONE, ROW_TWO = 3, 13
LEFT_EDGE, RIGHT_EDGE = 6, 250
FUSE_LEFT, FUSE_WIDTH = 112, 48
TRACK_Y = PLAYFIELD_TOP - 2
BANNER_TOP = 16
BANNER_HEIGHT = 26
SLIDE = 12
SLIDE_STEP = 22
BOSS_BAR_TOP = 4
PIP_WIDTH = 12
ENDLESS_GAP = 48
LESSON_Y = PLAYFIELD_TOP + 52
LESSONS = ("HOLD X TO HOOK. ARROWS AIM.", "LET GO OF X TO FLING. Z JUMPS.", "THE ROPE BURNS. DON'T HANG ABOUT.")


def right_text(y: int, label: str, value: str) -> None:
    width = text_width(label, 1) + 4 + text_width(value, 1)
    write(FONT, RIGHT_EDGE - width, y, label, SLATE, 1)
    write(FONT, RIGHT_EDGE - text_width(value, 1), y, value, BONE, 1)


def fuse_bar(ram: bytes) -> None:
    fuse = word(ram, at.WICK)
    filled = fuse * FUSE_WIDTH // WICK_MAX
    low = fuse < WICK_MAX // 4
    write(FONT, FUSE_LEFT - 28, ROW_TWO, "FUSE", RED if low else FOG, 1)
    pyxel.rect(FUSE_LEFT, ROW_TWO + 2, FUSE_WIDTH, 3, NIGHT)
    pyxel.rect(FUSE_LEFT, ROW_TWO + 2, filled, 3, RED if low else ORANGE)
    pyxel.line(FUSE_LEFT, ROW_TWO + 2, FUSE_LEFT + filled - 1, ROW_TWO + 2, GOLD)
    spark = ram[at.FRAME] // 2 % 2
    pyxel.circ(FUSE_LEFT + filled, ROW_TWO + 3, 1 + spark, GOLD if spark else BONE)


def track(ram: bytes) -> None:
    course = current_course(ram)
    span = course.goal_x
    pyxel.line(0, TRACK_Y, SCREEN_WIDTH, TRACK_Y, NIGHT)
    for index, brazier in enumerate(course.braziers):
        x = brazier_spot(brazier)[0] * SCREEN_WIDTH // span
        pyxel.rect(x - 1, TRACK_Y - 1, 3, 3, ORANGE if lit(ram, index) else SLATE)
    pyxel.rect(SCREEN_WIDTH - 4, TRACK_Y - 2, 3, 4, GOLD)
    hero = min(SCREEN_WIDTH - 1, hero_pixel(ram)[0] * SCREEN_WIDTH // span)
    pyxel.rect(hero - 1, TRACK_Y - 1, 3, 3, BONE)


def campaign_status(ram: bytes) -> None:
    stage = ram[at.STAGE]
    write(FONT, LEFT_EDGE, ROW_ONE, f"{stage + 1}", GOLD, 1)
    write(FONT, LEFT_EDGE + 10, ROW_ONE, current_course(ram).name, THEMES[stage].edge, 1)
    write(FONT, LEFT_EDGE + 10, ROW_TWO, f"{word(ram, at.DEATHS)}", RED if ram[at.MODE] == DYING else BONE, 1)


def endless_status(ram: bytes) -> None:
    write(FONT, LEFT_EDGE, ROW_ONE, "ENDLESS", GOLD, 1)
    write(FONT, LEFT_EDGE + ENDLESS_GAP, ROW_ONE, f"CLEARED {word(ram, at.ENDLESS_CLEARED)}", BONE, 1)
    write(FONT, LEFT_EDGE + 10, ROW_TWO, f"x{ram[at.LIVES]}", RED if ram[at.MODE] == DYING else GOLD, 1)


def draw_hud(ram: bytes) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, PLAYFIELD_TOP, INK)
    tile("Match icon", LEFT_EDGE, ROW_TWO - 1)
    if ram[at.ENDLESS]:
        endless_status(ram)
    else:
        campaign_status(ram)
    right_text(ROW_ONE, "TIME", stopwatch(triple(ram, at.TIMER)))
    tile("Chain icon", LEFT_EDGE + 36, ROW_TWO - 1)
    chain = ram[at.CHAIN]
    write(FONT, LEFT_EDGE + 46, ROW_TWO, f"x{chain if chain else ram[at.BEST_CHAIN]}", CYAN if chain else SLATE, 1)
    fuse_bar(ram)
    right_text(ROW_TWO, "SPLIT", stopwatch(triple(ram, at.SPLIT)))
    if not in_boss_stage(ram):
        track(ram)


def banner_offset(left: int) -> int:
    shown = BANNER_FRAMES - left
    if shown < SLIDE:
        return (SLIDE - shown) * SLIDE_STEP
    if left < SLIDE:
        return -(SLIDE - left) * SLIDE_STEP
    return 0


def draw_banner(ram: bytes) -> None:
    left = ram[at.BANNER]
    if not left:
        return
    offset = banner_offset(left)
    top = PLAYFIELD_TOP + BANNER_TOP
    theme = THEMES[ram[at.STAGE]]
    pyxel.dither(0.75)
    pyxel.rect(offset, top, SCREEN_WIDTH, BANNER_HEIGHT, INK)
    pyxel.dither(1.0)
    pyxel.line(offset, top, offset + SCREEN_WIDTH, top, theme.edge)
    pyxel.line(offset, top + BANNER_HEIGHT - 1, offset + SCREEN_WIDTH, top + BANNER_HEIGHT - 1, theme.glow)
    name = current_course(ram).name
    if not ram[at.ENDLESS]:
        write_shadowed(FONT, offset + 8, top + 10, f"{ram[at.STAGE] + 1}", (GOLD, NIGHT), 1)
    x = offset + (SCREEN_WIDTH - text_width(name, 2)) // 2 + 6
    write_shadowed(FONT, x, top + 6, name, (BONE, theme.far), 2)


def draw_boss_bar(ram: bytes) -> None:
    if not in_boss_stage(ram):
        return
    top = PLAYFIELD_TOP + BOSS_BAR_TOP
    write_shadowed(FONT, 50, top, "THE DOUSER", (PINK, INK), 1)
    for index in range(MAX_HP):
        x = 120 + index * PIP_WIDTH
        pyxel.rect(x, top, PIP_WIDTH - 2, 7, CYAN if index < ram[at.BOSS_HP] else SLATE)
        pyxel.rectb(x, top, PIP_WIDTH - 2, 7, BONE)


def draw_offscreen_marker(ram: bytes, camera: int) -> None:
    x, y = hero_pixel(ram)
    if y >= 0:
        return
    x -= camera
    pyxel.tri(x - 3, PLAYFIELD_TOP + 7, x + 3, PLAYFIELD_TOP + 7, x, PLAYFIELD_TOP + 2, GOLD)


def draw_lesson(ram: bytes) -> None:
    hooks = word(ram, at.HOOKS)
    if ram[at.ENDLESS] or ram[at.STAGE] or hooks >= len(LESSONS):
        return
    draw_card(FONT, LESSON_Y, LESSONS[hooks], (BONE, INK))
