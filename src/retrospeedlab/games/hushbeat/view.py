import pyxel

from retrospeedlab.games.hushbeat import layout as at
from retrospeedlab.games.hushbeat import story
from retrospeedlab.games.hushbeat.actors import draw_cameras, draw_guards, draw_hero, draw_loot, draw_telegraphs
from retrospeedlab.games.hushbeat.cast import blit
from retrospeedlab.games.hushbeat.codes import CAUGHT, CLEAR, INTRO, OVER, SHIFT, TITLE, WIN
from retrospeedlab.games.hushbeat.endless_screens import draw_endless_intro, draw_endless_over
from retrospeedlab.games.hushbeat.fxview import draw_particles, draw_popups
from retrospeedlab.games.hushbeat.grid import Room
from retrospeedlab.games.hushbeat.hud import draw_banner, draw_hud, draw_lesson
from retrospeedlab.games.hushbeat.lights import draw_lasers, draw_pools, draw_rays
from retrospeedlab.games.hushbeat.overlays import draw_caught, draw_count_in, draw_heist_clear, draw_maestro
from retrospeedlab.games.hushbeat.palette import INK, PALETTE, RED
from retrospeedlab.games.hushbeat.rules import locked_cells
from retrospeedlab.games.hushbeat.scenery import draw_props, draw_scenery
from retrospeedlab.games.hushbeat.screens import draw_intro, draw_title, draw_win
from retrospeedlab.games.hushbeat.sheet import install_sheet
from retrospeedlab.games.hushbeat.stage import current_room, in_boss_room, in_endless, stage_heist
from retrospeedlab.games.hushbeat.themes import THEMES
from retrospeedlab.games.hushbeat.track import draw_track
from retrospeedlab.games.hushbeat.tuning import COLUMNS, PLAYFIELD_HEIGHT, PLAYFIELD_TOP, SCREEN_WIDTH
from retrospeedlab.games.hushbeat.watch import watching
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory, word

SHAKE_STEP = 2
FLASH_ALPHA = 0.08
MAESTRO_CELLS = frozenset({COLUMNS + 7, COLUMNS + 8})
ANGRY_FROM = 3
FLASH_BEAT = 3


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def boss_skips(ram: Memory) -> frozenset[int]:
    return MAESTRO_CELLS if in_boss_room(ram) else frozenset()


def prop_skips(ram: Memory, room: Room) -> frozenset[int]:
    eyes = frozenset(eye.cell for cast in room.casts for eye in cast.eyes)
    return eyes | boss_skips(ram)


def draw_watchers(ram: Memory, room: Room) -> None:
    taken = word(ram, at.ROOM_LOOT).bit_count()
    beat = word(ram, at.ROOM_BEAT)
    now = watching(room, taken, beat)
    soon = watching(room, taken, beat + 1)
    cast = room.casts[min(taken, len(room.casts) - 1)]
    flash = ram[at.BEAT_PHASE] < FLASH_BEAT
    draw_pools(now, flash)
    draw_rays(now, flash)
    draw_lasers(cast, now, soon, ram[at.FRAME])
    draw_cameras(cast, beat, boss_skips(ram))
    draw_telegraphs(ram, cast, beat)
    draw_loot(ram, room)
    draw_guards(ram, cast, beat)


def draw_world(ram: Memory) -> None:
    room = current_room(ram)
    frame = ram[at.FRAME]
    shaking = ram[at.SHAKE]
    pyxel.cls(INK)
    pyxel.clip(0, PLAYFIELD_TOP, SCREEN_WIDTH, PLAYFIELD_HEIGHT)
    pyxel.camera((frame % 2 * 2 - 1) * SHAKE_STEP if shaking else 0, 0)
    unlocked = room.exit not in locked_cells(room, word(ram, at.ROOM_LOOT))
    theme = THEMES[stage_heist(ram)]
    draw_scenery(room, theme, unlocked, frame)
    draw_props(room, theme, prop_skips(ram, room))
    if in_boss_room(ram):
        draw_maestro(ram, word(ram, at.ROOM_LOOT).bit_count() >= ANGRY_FROM)
    draw_watchers(ram, room)
    draw_hero(ram, room)
    draw_particles(ram)
    draw_popups(ram)
    pyxel.camera()
    if ram[at.FLASH]:
        pyxel.dither(FLASH_ALPHA * ram[at.FLASH])
        pyxel.rect(0, PLAYFIELD_TOP, SCREEN_WIDTH, PLAYFIELD_HEIGHT, RED)
        pyxel.dither(1.0)
    draw_banner(ram)
    pyxel.clip()
    draw_hud(ram)
    draw_lesson(ram)


def draw_intro_screen(ram: Memory) -> None:
    if in_endless(ram):
        draw_endless_intro(ram)
        return
    draw_intro(ram)


SCREENS = {TITLE: draw_title, INTRO: draw_intro_screen, WIN: draw_win, OVER: draw_endless_over}


def draw(ram: bytes) -> None:
    mode = ram[at.MODE]
    if mode in story.CUTSCENES:
        draw_cutscene(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER], blit, story.CAPTION_INK)
        return
    if mode in SCREENS:
        SCREENS[mode](ram)
        return
    draw_world(ram)
    draw_track(ram)
    if mode == SHIFT:
        draw_count_in(ram)
    elif mode == CAUGHT:
        draw_caught(ram)
    elif mode == CLEAR:
        draw_heist_clear(ram)
