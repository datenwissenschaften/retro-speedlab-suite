import pyxel

from retrospeedlab.games.blinkwisp import layout as at
from retrospeedlab.games.blinkwisp import story
from retrospeedlab.games.blinkwisp.actors import draw_moths, draw_nell, draw_popups, draw_sparks, draw_wisp
from retrospeedlab.games.blinkwisp.areas import BOSS_AREA
from retrospeedlab.games.blinkwisp.bossview import draw_boss, draw_boss_bar
from retrospeedlab.games.blinkwisp.cast import blit
from retrospeedlab.games.blinkwisp.codes import CLEAR, EAST, INTRO, NORTH, OVER, SHIFT, TITLE, WEST, WIN
from retrospeedlab.games.blinkwisp.endless_run import endless
from retrospeedlab.games.blinkwisp.endless_screens import draw_endless_clear, draw_endless_intro, draw_endless_over
from retrospeedlab.games.blinkwisp.grid import chamber_in
from retrospeedlab.games.blinkwisp.hud import draw_hud, draw_lesson
from retrospeedlab.games.blinkwisp.palette import INK, PALETTE
from retrospeedlab.games.blinkwisp.scenery import RoomState, draw_room
from retrospeedlab.games.blinkwisp.screens import draw_clear, draw_intro, draw_title, draw_win
from retrospeedlab.games.blinkwisp.sheet import install_sheet
from retrospeedlab.games.blinkwisp.tuning import PLAYFIELD_TOP, ROOM_HEIGHT, ROOM_WIDTH, SHIFT_FRAMES
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import word

SHAKE_STEP = 2
SCREENS = frozenset({TITLE, INTRO, WIN, OVER})


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def current_state(ram: bytes) -> RoomState:
    return RoomState(
        ram[at.AREA],
        chamber_in(ram, ram[at.ROOM]),
        word(ram, at.LIT),
        word(ram, at.BROKEN),
        ram[at.FLIPPED],
        ram[at.GATE_OPEN],
    )


def previous_state(ram: bytes) -> RoomState:
    return RoomState(
        ram[at.AREA],
        chamber_in(ram, ram[at.PREVIOUS_ROOM]),
        word(ram, at.OLD_LIT),
        word(ram, at.OLD_BROKEN),
        ram[at.OLD_FLIPPED],
        ram[at.OLD_GATE_OPEN],
    )


def slide(ram: bytes) -> tuple[int, int]:
    if ram[at.MODE] != SHIFT:
        return 0, 0
    left = ram[at.MODE_TIMER]
    edge = ram[at.SHIFT_EDGE]
    if edge in (EAST, WEST):
        distance = ROOM_WIDTH * left // SHIFT_FRAMES
        return (distance if edge == EAST else -distance), 0
    distance = ROOM_HEIGHT * left // SHIFT_FRAMES
    return 0, (-distance if edge == NORTH else distance)


def outgoing_offset(ram: bytes, x: int, y: int) -> tuple[int, int]:
    edge = ram[at.SHIFT_EDGE]
    if edge == EAST:
        return x - ROOM_WIDTH, y
    if edge == WEST:
        return x + ROOM_WIDTH, y
    if edge == NORTH:
        return x, y + ROOM_HEIGHT
    return x, y - ROOM_HEIGHT


def draw_world(ram: bytes) -> None:
    frame = ram[at.FRAME]
    shake = ram[at.SHAKE]
    shake_x = (frame % 2 * 2 - 1) * SHAKE_STEP if shake else 0
    shake_y = (frame // 2 % 2 * 2 - 1) if shake else 0
    pyxel.cls(INK)
    pyxel.clip(0, PLAYFIELD_TOP, ROOM_WIDTH, ROOM_HEIGHT)
    x, y = slide(ram)
    if ram[at.MODE] == SHIFT:
        ox, oy = outgoing_offset(ram, x, y)
        pyxel.camera(-ox, -oy)
        draw_room(previous_state(ram), 0, PLAYFIELD_TOP, frame)
    pyxel.camera(shake_x - x, shake_y - y)
    draw_room(current_state(ram), 0, PLAYFIELD_TOP, frame)
    draw_moths(ram, PLAYFIELD_TOP, frame)
    draw_nell(ram, PLAYFIELD_TOP, frame)
    if ram[at.AREA] == BOSS_AREA:
        draw_boss(ram, PLAYFIELD_TOP, frame)
    draw_wisp(ram, PLAYFIELD_TOP, frame)
    draw_sparks(ram, PLAYFIELD_TOP)
    draw_popups(ram, PLAYFIELD_TOP)
    pyxel.camera()
    pyxel.clip()
    if ram[at.AREA] == BOSS_AREA:
        draw_boss_bar(ram, PLAYFIELD_TOP)
    draw_hud(ram, frame)
    draw_lesson(ram)


def draw_screen(ram: bytes, mode: int) -> None:
    if mode == TITLE:
        draw_title(ram)
    elif mode == OVER:
        draw_endless_over(ram)
    elif mode == WIN:
        draw_win(ram)
    elif endless(ram):
        draw_endless_intro(ram)
    else:
        draw_intro(ram)


def draw(ram: bytes) -> None:
    mode = ram[at.MODE]
    if mode in story.CUTSCENES:
        draw_cutscene(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER], blit, story.CAPTION_INK)
        return
    if mode in SCREENS:
        draw_screen(ram, mode)
        return
    draw_world(ram)
    if mode == CLEAR:
        (draw_endless_clear if endless(ram) else draw_clear)(ram)
