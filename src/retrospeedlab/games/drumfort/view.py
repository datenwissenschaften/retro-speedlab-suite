import pyxel

from retrospeedlab.games.drumfort import layout as at
from retrospeedlab.games.drumfort import story
from retrospeedlab.games.drumfort.assault import stage_of
from retrospeedlab.games.drumfort.backdrop import draw_field, draw_gate, draw_weather
from retrospeedlab.games.drumfort.cast import DEFENDERS
from retrospeedlab.games.drumfort.codes import CLEAR, DEFEATED, GAME_OVER, INTRO, PLAY, TITLE, WIN
from retrospeedlab.games.drumfort.drum import post
from retrospeedlab.games.drumfort.drumview import NAMES, draw_cursor, draw_drum
from retrospeedlab.games.drumfort.effectsview import draw_flyers, draw_popups, draw_shots, draw_sparks, draw_zaps
from retrospeedlab.games.drumfort.grid import LANES, lane_foot
from retrospeedlab.games.drumfort.hud import draw_hud
from retrospeedlab.games.drumfort.palette import CREAM, PALETTE
from retrospeedlab.games.drumfort.roster import foe_front, live_foes
from retrospeedlab.games.drumfort.rustview import draw_foes
from retrospeedlab.games.drumfort.screens import (
    draw_clear,
    draw_defeated,
    draw_game_over,
    draw_intro,
    draw_title,
    draw_win,
)
from retrospeedlab.games.drumfort.sheet import install_sheet
from retrospeedlab.games.drumfort.sprites import blit_foot, blit_foot_white
from retrospeedlab.games.drumfort.stagehand import blit
from retrospeedlab.games.drumfort.themes import THEMES
from retrospeedlab.games.drumfort.tuning import FALL_FRAMES
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import word

SHAKE_STEP = 2
DANGER_X = 76
GEAR_TICK = 3


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def shake_offset(ram: bytes) -> tuple[int, int]:
    if not ram[at.SHAKE]:
        return 0, 0
    frame = ram[at.FRAME]
    return (frame % 2 * 2 - 1) * SHAKE_STEP, frame // 2 % 2 * 2 - 1


def danger(ram: bytes) -> tuple[bool, ...]:
    close = {ram[base + at.FOE_LANE] for base in live_foes(ram) if foe_front(ram, base) < DANGER_X}
    return tuple(lane in close for lane in range(LANES))


def draw_cursor_ghost(ram: bytes, frame: int) -> None:
    kind = stage_of(ram).cards[ram[at.CARD]]
    free = not ram[post(ram, ram[at.CURSOR_LANE], ram[at.CURSOR_COLUMN]) + at.DEFENDER_KIND]
    affordable = word(ram, at.COGS) >= DEFENDERS[kind].cost
    draw_cursor(ram, frame, f"{NAMES[kind]} 1" if free and affordable else "", affordable and free)


def draw_falling_boss(ram: bytes, frame: int) -> None:
    x, foot = ram[at.BOSS_X] + frame % 3 - 1, lane_foot(ram[at.BOSS_LANE])
    if frame % 6 < 3:
        blit_foot_white("Ferrox 2", x, foot)
        return
    blit_foot("Ferrox 2", x, foot)


def draw_world(ram: bytes) -> None:
    frame = ram[at.FRAME]
    theme = THEMES[stage_of(ram).theme]
    pyxel.camera(*shake_offset(ram))
    draw_field(theme)
    draw_gate(danger(ram), frame, ram[at.CRANK] // GEAR_TICK % 2 + 1)
    draw_drum(ram, theme, frame)
    draw_foes(ram, frame)
    if ram[at.MODE] == DEFEATED and ram[at.MODE_TIMER] > FALL_FRAMES:
        draw_falling_boss(ram, frame)
    draw_shots(ram)
    draw_zaps(ram)
    draw_sparks(ram)
    draw_weather(theme, frame)
    if ram[at.MODE] == PLAY:
        draw_cursor_ghost(ram, frame)
    draw_popups(ram, frame)
    draw_flyers(ram)
    pyxel.camera()
    if ram[at.FLASH]:
        pyxel.dither(0.5)
        pyxel.rect(0, 0, 256, 240, CREAM)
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
