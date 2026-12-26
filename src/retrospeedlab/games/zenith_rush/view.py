import pyxel

from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.zenith_rush import layout as at
from retrospeedlab.games.zenith_rush import story
from retrospeedlab.games.zenith_rush.actors import (
    draw_bullets,
    draw_parry,
    draw_popups,
    draw_ship,
    draw_shots,
    draw_sparks,
)
from retrospeedlab.games.zenith_rush.backdrop import draw_backdrop
from retrospeedlab.games.zenith_rush.cast import blit
from retrospeedlab.games.zenith_rush.codes import CLEAR, DEFEATED, DYING, GAME_OVER, INTRO, TITLE, WIN
from retrospeedlab.games.zenith_rush.course import current_stage
from retrospeedlab.games.zenith_rush.hostiles import draw_boss, draw_foes, draw_lanes
from retrospeedlab.games.zenith_rush.hud import draw_hud
from retrospeedlab.games.zenith_rush.palette import PALETTE, WHITE
from retrospeedlab.games.zenith_rush.screens import (
    draw_clear,
    draw_defeated,
    draw_game_over,
    draw_intro,
    draw_title,
    draw_win,
)
from retrospeedlab.games.zenith_rush.sheet import install_sheet
from retrospeedlab.games.zenith_rush.themes import THEMES

SHAKE_STEP = 2


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def shake_offset(ram: bytes) -> tuple[int, int]:
    if not ram[at.SHAKE]:
        return 0, 0
    frame = ram[at.FRAME]
    return (frame % 2 * 2 - 1) * SHAKE_STEP, frame // 2 % 2 * 2 - 1


def draw_world(ram: bytes) -> None:
    frame = ram[at.FRAME]
    pyxel.camera(*shake_offset(ram))
    draw_backdrop(THEMES[current_stage(ram).theme], word(ram, at.SCROLL), word(ram, at.SPEED), frame)
    draw_foes(ram, frame, True)
    draw_lanes(ram, frame)
    draw_boss(ram, frame)
    draw_foes(ram, frame, False)
    draw_shots(ram, frame)
    if ram[at.MODE] not in (DYING, DEFEATED):
        draw_ship(ram, frame)
        draw_parry(ram, frame)
    draw_bullets(ram, frame)
    draw_sparks(ram)
    draw_popups(ram, frame)
    pyxel.camera()
    if ram[at.FLASH]:
        pyxel.dither(0.5)
        pyxel.rect(0, 0, 256, 240, WHITE)
        pyxel.dither(1.0)
    draw_hud(ram, frame)


def draw(ram: bytes) -> None:
    mode = ram[at.MODE]
    if mode == TITLE:
        draw_title(ram)
    elif mode in story.CUTSCENES:
        draw_cutscene(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER], blit, story.CAPTION_INK)
    elif mode == WIN:
        draw_win(ram)
    elif mode == GAME_OVER:
        draw_game_over(ram)
    else:
        draw_world(ram)
        if mode == INTRO:
            draw_intro(ram)
        elif mode == CLEAR:
            draw_clear(ram)
        elif mode == DEFEATED:
            draw_defeated(ram)
