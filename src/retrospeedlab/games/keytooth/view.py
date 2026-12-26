import pyxel

from retrospeedlab.games.keytooth import layout as at
from retrospeedlab.games.keytooth import story
from retrospeedlab.games.keytooth.actors import draw_foes, draw_loose, draw_pins, draw_popups, draw_sparks, draw_tine
from retrospeedlab.games.keytooth.bossview import draw_boss, draw_boss_bar
from retrospeedlab.games.keytooth.cast import blit
from retrospeedlab.games.keytooth.codes import CLEAR, EAST, INTRO, NORTH, OVER, SHIFT, TITLE, WEST, WIN
from retrospeedlab.games.keytooth.endless_screens import draw_endless_intro, draw_endless_over
from retrospeedlab.games.keytooth.hud import draw_banner, draw_hud, draw_lesson
from retrospeedlab.games.keytooth.palette import INK, PALETTE
from retrospeedlab.games.keytooth.scenery import draw_room
from retrospeedlab.games.keytooth.screens import draw_clear, draw_intro, draw_title, draw_win
from retrospeedlab.games.keytooth.sheet import install_sheet
from retrospeedlab.games.keytooth.stage import floor_plan, in_endless
from retrospeedlab.games.keytooth.tuning import PLAYFIELD_TOP, ROOM_HEIGHT, ROOM_WIDTH, SHIFT_FRAMES
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory

SHAKE_STEP = 2


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def slide(ram: Memory) -> tuple[int, int]:
    if ram[at.MODE] != SHIFT:
        return 0, 0
    left, edge = ram[at.MODE_TIMER], ram[at.SHIFT_EDGE]
    if edge in (EAST, WEST):
        distance = ROOM_WIDTH * left // SHIFT_FRAMES
        return (distance if edge == EAST else -distance), 0
    distance = ROOM_HEIGHT * left // SHIFT_FRAMES
    return 0, (-distance if edge == NORTH else distance)


def outgoing(ram: Memory, x: int, y: int) -> tuple[int, int]:
    edge = ram[at.SHIFT_EDGE]
    if edge == EAST:
        return x - ROOM_WIDTH, y
    if edge == WEST:
        return x + ROOM_WIDTH, y
    if edge == NORTH:
        return x, y + ROOM_HEIGHT
    return x, y - ROOM_HEIGHT


def draw_world(ram: Memory) -> None:
    plan = floor_plan(ram)
    frame, shaking = ram[at.FRAME], ram[at.SHAKE]
    shake_x = (frame % 2 * 2 - 1) * SHAKE_STEP if shaking else 0
    shake_y = (frame // 2 % 2 * 2 - 1) if shaking else 0
    pyxel.cls(INK)
    pyxel.clip(0, PLAYFIELD_TOP, ROOM_WIDTH, ROOM_HEIGHT)
    x, y = slide(ram)
    if ram[at.MODE] == SHIFT:
        ox, oy = outgoing(ram, x, y)
        pyxel.camera(-ox, -oy)
        draw_room(ram, plan, ram[at.PREVIOUS_ROOM], 0, PLAYFIELD_TOP)
    pyxel.camera(shake_x - x, shake_y - y)
    draw_room(ram, plan, ram[at.ROOM], 0, PLAYFIELD_TOP)
    draw_loose(ram, PLAYFIELD_TOP)
    draw_foes(ram, PLAYFIELD_TOP)
    draw_boss(ram, PLAYFIELD_TOP)
    draw_tine(ram, PLAYFIELD_TOP)
    draw_pins(ram, PLAYFIELD_TOP)
    draw_sparks(ram, PLAYFIELD_TOP)
    draw_popups(ram, PLAYFIELD_TOP)
    pyxel.camera()
    draw_boss_bar(ram, PLAYFIELD_TOP)
    draw_banner(ram)
    draw_lesson(ram)
    pyxel.clip()
    draw_hud(ram)


def draw_screen(ram: Memory, mode: int) -> None:
    if mode == TITLE:
        draw_title(ram)
    elif mode == OVER:
        draw_endless_over(ram)
    elif mode == WIN:
        draw_win(ram)
    elif in_endless(ram):
        draw_endless_intro(ram)
    else:
        draw_intro(ram)


def draw(ram: bytes) -> None:
    mode = ram[at.MODE]
    if mode in story.CUTSCENES:
        draw_cutscene(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER], blit, story.CAPTION_INK)
        return
    if mode in (TITLE, INTRO, WIN, OVER):
        draw_screen(ram, mode)
        return
    draw_world(ram)
    if mode == CLEAR:
        draw_clear(ram)
