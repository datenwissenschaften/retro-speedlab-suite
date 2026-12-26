import pyxel

from retrospeedlab.games.goose_joust import story
from retrospeedlab.games.goose_joust.actorsview import draw_eggs, draw_hero, draw_rivals
from retrospeedlab.games.goose_joust.cast import blit
from retrospeedlab.games.goose_joust.codes import CLEAR, CROWN, INTRO, KEEP, OVER, TITLE, WIN
from retrospeedlab.games.goose_joust.endless_screens import draw_endless_intro, draw_endless_over
from retrospeedlab.games.goose_joust.fxview import draw_particles, draw_popups
from retrospeedlab.games.goose_joust.hud import draw_banner, draw_hud, draw_lesson
from retrospeedlab.games.goose_joust.layout import FRAME, MODE, MODE_TIMER, SHAKE, SHOT
from retrospeedlab.games.goose_joust.looks import LOOKS
from retrospeedlab.games.goose_joust.palette import INK, PALETTE
from retrospeedlab.games.goose_joust.pieces import clock
from retrospeedlab.games.goose_joust.queenview import draw_queen
from retrospeedlab.games.goose_joust.scenery import draw_back, draw_front
from retrospeedlab.games.goose_joust.screens import draw_clear, draw_crown, draw_intro, draw_win
from retrospeedlab.games.goose_joust.sheet import install_sheet
from retrospeedlab.games.goose_joust.stage import current_arena, in_endless
from retrospeedlab.games.goose_joust.title import draw_title
from retrospeedlab.games.goose_joust.tuning import ARENA_HEIGHT, ARENA_TOP, ARENA_WIDTH
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory

SHAKE_STEP = 2


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def draw_world(ram: Memory) -> None:
    arena = current_arena(ram)
    frame, time = ram[FRAME], clock(ram)
    shake_x = (frame % 2 * 2 - 1) * SHAKE_STEP if ram[SHAKE] else 0
    shake_y = (frame // 2 % 2 * 2 - 1) if ram[SHAKE] else 0
    pyxel.cls(INK)
    pyxel.clip(0, ARENA_TOP, ARENA_WIDTH, ARENA_HEIGHT)
    pyxel.camera(shake_x, shake_y - ARENA_TOP)
    draw_back(arena, time, frame)
    draw_eggs(ram)
    draw_rivals(ram, LOOKS[arena.piece].halo)
    if arena.piece == KEEP:
        draw_queen(ram, ram[MODE], ram[MODE_TIMER])
    draw_hero(ram, LOOKS[arena.piece].halo)
    draw_front(ram, arena, time, frame)
    draw_particles(ram)
    draw_popups(ram)
    pyxel.camera()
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
    mode = ram[MODE]
    if mode in story.CUTSCENES:
        draw_cutscene(story.CUTSCENES[mode], ram[SHOT], ram[MODE_TIMER], blit, story.CAPTION_INK)
        return
    if mode in (TITLE, INTRO, WIN, OVER):
        draw_screen(ram, mode)
        return
    draw_world(ram)
    if mode == CLEAR:
        draw_clear(ram)
    elif mode == CROWN:
        draw_crown(ram)
