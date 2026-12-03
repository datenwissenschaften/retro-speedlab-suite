import pyxel

from retrospeedlab.games.counterfall import layout as at
from retrospeedlab.games.counterfall.areas import AREAS
from retrospeedlab.games.counterfall.boss import MAX_HP
from retrospeedlab.games.counterfall.codes import DYING
from retrospeedlab.games.counterfall.draw import tile
from retrospeedlab.games.counterfall.palette import BONE, FOG, GOLD, INK, NIGHT, PINK, RED, SLATE, STEEL
from retrospeedlab.games.counterfall.sheet import FONT
from retrospeedlab.games.counterfall.themes import THEMES, Theme
from retrospeedlab.games.counterfall.tuning import BANNER_FRAMES, PLAYFIELD_TOP, ROOM_HEIGHT, SCREEN_WIDTH
from retrospeedlab.games.counterfall.world_map import current_room, in_boss_room, level_rooms
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write, write_shadowed
from retrospeedlab.games.shared.ram import signed_word, triple, word

ROW_ONE, ROW_TWO = 4, 14
LEFT_EDGE, RIGHT_EDGE = 6, 250
PIP_STEP = 6
BANNER_TOP = 10
BANNER_HEIGHT = 26
SLIDE = 12
SLIDE_STEP = 22
BOSS_BAR_TOP = 4
AREA_NAME_GAP = 28
CLEARED_GAP = 48
LESSON_Y = PLAYFIELD_TOP + 48
LESSONS = ("ARROWS RUN. X FLIPS GRAVITY.", "UP OR DOWN FLIPS THAT WAY TOO.")


def right_text(y: int, label: str, value: str) -> None:
    width = text_width(label, 1) + 4 + text_width(value, 1)
    write(FONT, RIGHT_EDGE - width, y, label, STEEL, 1)
    write(FONT, RIGHT_EDGE - text_width(value, 1), y, value, BONE, 1)


def room_pips(ram: bytes, x: int) -> None:
    seen = word(ram, at.ROOMS_SEEN)
    for index in range(len(level_rooms(ram))):
        lit = seen >> index & 1
        tile("Pip full" if lit else "Pip empty", x + index * PIP_STEP, ROW_TWO + 1)
        if index == ram[at.ROOM]:
            pyxel.rectb(x + index * PIP_STEP - 1, ROW_TWO, 7, 7, BONE)


def room_code(ram: bytes) -> str:
    if ram[at.ENDLESS]:
        return f"E{word(ram, at.ENDLESS_CLEARED) + 1}-{ram[at.ROOM] + 1}"
    return f"{ram[at.AREA] + 1}-{ram[at.ROOM] + 1}"


def draw_heading(ram: bytes, theme: Theme) -> None:
    if ram[at.ENDLESS]:
        write(FONT, LEFT_EDGE, ROW_ONE, "ENDLESS", GOLD, 1)
        write(FONT, LEFT_EDGE + CLEARED_GAP, ROW_ONE, f"CLEARED {word(ram, at.ENDLESS_CLEARED)}", theme.edge, 1)
        return
    write(FONT, LEFT_EDGE, ROW_ONE, room_code(ram), GOLD, 1)
    write(FONT, LEFT_EDGE + AREA_NAME_GAP, ROW_ONE, AREAS[ram[at.AREA]].name, theme.edge, 1)


def draw_tally(ram: bytes) -> None:
    if ram[at.ENDLESS]:
        right_text(ROW_TWO, "LIVES", f"{ram[at.ENDLESS_LIVES]}")
        return
    right_text(ROW_TWO, "SPLIT", stopwatch(triple(ram, at.SPLIT)))


def draw_hud(ram: bytes) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, PLAYFIELD_TOP, INK)
    theme = THEMES[ram[at.AREA]]
    pyxel.line(0, PLAYFIELD_TOP - 1, SCREEN_WIDTH, PLAYFIELD_TOP - 1, theme.glow)
    draw_heading(ram, theme)
    right_text(ROW_ONE, "TIME", stopwatch(triple(ram, at.TIMER)))
    tile("Skull", LEFT_EDGE, ROW_TWO)
    write(FONT, LEFT_EDGE + 9, ROW_TWO, f"{word(ram, at.DEATHS)}", RED if ram[at.MODE] == DYING else BONE, 1)
    tile("Flip icon", LEFT_EDGE + 40, ROW_TWO)
    write(FONT, LEFT_EDGE + 49, ROW_TWO, f"{word(ram, at.FLIPS)}", FOG, 1)
    room_pips(ram, LEFT_EDGE + 86)
    draw_tally(ram)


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
    high = signed_word(ram, at.CHECK_Y) < ROOM_HEIGHT // 2
    top = PLAYFIELD_TOP + (ROOM_HEIGHT - BANNER_TOP - BANNER_HEIGHT if high else BANNER_TOP)
    theme = THEMES[ram[at.AREA]]
    pyxel.dither(0.75)
    pyxel.rect(offset, top, SCREEN_WIDTH, BANNER_HEIGHT, INK)
    pyxel.dither(1.0)
    pyxel.line(offset, top, offset + SCREEN_WIDTH, top, theme.edge)
    pyxel.line(offset, top + BANNER_HEIGHT - 1, offset + SCREEN_WIDTH, top + BANNER_HEIGHT - 1, theme.glow)
    name = current_room(ram).name
    write_shadowed(FONT, offset + 10, top + 10, room_code(ram), (GOLD, NIGHT), 1)
    x = offset + (SCREEN_WIDTH - text_width(name, 2)) // 2 + 8
    write_shadowed(FONT, x, top + 6, name, (BONE, SLATE), 2)


def draw_boss_bar(ram: bytes) -> None:
    if not in_boss_room(ram):
        return
    top = PLAYFIELD_TOP + BOSS_BAR_TOP
    write_shadowed(FONT, 70, top, "MAWSPROCKET", (PINK, INK), 1)
    for index in range(MAX_HP):
        color = RED if index < ram[at.BOSS_HP] else SLATE
        pyxel.rect(140 + index * 12, top, 10, 7, color)
        pyxel.rectb(140 + index * 12, top, 10, 7, BONE)


def draw_lesson(ram: bytes) -> None:
    flips = word(ram, at.FLIPS)
    if ram[at.ENDLESS] or ram[at.AREA] or ram[at.ROOM] or flips >= len(LESSONS):
        return
    draw_card(FONT, LESSON_Y, LESSONS[flips], (BONE, INK))
