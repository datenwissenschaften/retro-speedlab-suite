import pyxel

from retrospeedlab.games.embercairn import layout as at
from retrospeedlab.games.embercairn import story
from retrospeedlab.games.embercairn.actors import draw_embers, draw_foes, draw_popups, draw_sparks, draw_wick
from retrospeedlab.games.embercairn.arena import (
    draw_cairn,
    draw_cold,
    draw_flames,
    draw_ground,
    draw_hearth,
    draw_scenery,
)
from retrospeedlab.games.embercairn.bossview import draw_boss, draw_boss_bar
from retrospeedlab.games.embercairn.cast import blit
from retrospeedlab.games.embercairn.codes import CLEAR, INTRO, OVER, PICK, TITLE, WIN
from retrospeedlab.games.embercairn.endless_screens import draw_endless_intro, draw_endless_over
from retrospeedlab.games.embercairn.hud import draw_banner, draw_hud, draw_lesson
from retrospeedlab.games.embercairn.palette import INK, PALETTE
from retrospeedlab.games.embercairn.pickview import draw_pick
from retrospeedlab.games.embercairn.screens import draw_clear, draw_intro, draw_title, draw_win
from retrospeedlab.games.embercairn.sheet import install_sheet
from retrospeedlab.games.embercairn.stage import in_endless, night_plan
from retrospeedlab.games.embercairn.tuning import ARENA_HEIGHT, ARENA_WIDTH, PLAYFIELD_TOP
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory

SHAKE_STEP = 2


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def draw_world(ram: Memory) -> None:
    plan = night_plan(ram)
    frame, shaking = ram[at.FRAME], ram[at.SHAKE]
    shake_x = (frame % 2 * 2 - 1) * SHAKE_STEP if shaking else 0
    shake_y = (frame // 2 % 2 * 2 - 1) if shaking else 0
    pyxel.cls(INK)
    pyxel.clip(0, PLAYFIELD_TOP, ARENA_WIDTH, ARENA_HEIGHT)
    pyxel.camera(shake_x, shake_y)
    draw_ground(plan.theme, PLAYFIELD_TOP)
    draw_cold(ram, PLAYFIELD_TOP)
    draw_scenery(plan, PLAYFIELD_TOP)
    draw_hearth(plan, frame, PLAYFIELD_TOP)
    draw_cairn(ram, frame, PLAYFIELD_TOP)
    draw_embers(ram, PLAYFIELD_TOP)
    draw_foes(ram, PLAYFIELD_TOP)
    draw_boss(ram, plan, PLAYFIELD_TOP)
    draw_wick(ram, PLAYFIELD_TOP)
    draw_flames(ram, frame, PLAYFIELD_TOP)
    draw_sparks(ram, PLAYFIELD_TOP)
    draw_popups(ram, PLAYFIELD_TOP)
    pyxel.camera()
    draw_boss_bar(ram, plan, PLAYFIELD_TOP)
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
    if mode == PICK:
        draw_pick(ram)
    elif mode == CLEAR:
        draw_clear(ram)
