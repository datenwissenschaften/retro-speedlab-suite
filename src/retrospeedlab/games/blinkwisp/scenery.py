from dataclasses import dataclass

import pyxel

from retrospeedlab.games.blinkwisp.blueprint import Chamber
from retrospeedlab.games.blinkwisp.codes import BACKSLASH, BRAZIER, CRYSTAL, GATE, GRATE, SLASH, TIMBER
from retrospeedlab.games.blinkwisp.draw import glow, recolor, solid_tile, sprite
from retrospeedlab.games.blinkwisp.palette import DEEP, ORANGE, PLUM, ROSE, TEAL
from retrospeedlab.games.blinkwisp.themes import THEMES
from retrospeedlab.games.blinkwisp.tuning import COLUMNS, TILE

FLAME_RISE = 9
FLAME_SPEED = 5
GLINT_EVERY = 48
GLINT_FRAMES = 6
FLIPPED_CRYSTAL = ((TEAL, ROSE), (DEEP, PLUM))
HALO_RADIUS = 22
HALO_ALPHA = 0.18


@dataclass(slots=True, frozen=True)
class RoomState:
    theme: int
    chamber: Chamber
    lit: int
    broken: int
    flipped: int
    gate_open: int


def draw_ground(state: RoomState, left: int, top: int) -> None:
    theme = THEMES[state.theme]
    for cell, look in enumerate(state.chamber.looks):
        stony = look.startswith("Wall") or look.startswith("Pit")
        recolor(theme.stone if stony else theme.floor)
        solid_tile(look, left + cell % COLUMNS * TILE, top + cell // COLUMNS * TILE)
        pyxel.pal()


def draw_brazier(state: RoomState, index: int, x: int, y: int, frame: int) -> None:
    sprite("Brazier", x, y, False)
    if state.lit >> index & 1:
        glow(x + TILE // 2, y + 4, HALO_RADIUS, ORANGE, HALO_ALPHA)
        sprite(f"Flame {(frame // FLAME_SPEED + index) % 3 + 1}", x, y - FLAME_RISE, False)


def draw_crystal(state: RoomState, x: int, y: int, frame: int) -> None:
    recolor(FLIPPED_CRYSTAL if state.flipped else ())
    sprite("Crystal glint" if frame % GLINT_EVERY < GLINT_FRAMES else "Crystal", x, y, False)
    pyxel.pal()


def draw_mirror(state: RoomState, code: int, x: int, y: int) -> None:
    sprite("Mirror", x, y, (code == BACKSLASH) != bool(state.flipped))


def draw_fixture(state: RoomState, cell: int, code: int, x: int, y: int, frame: int) -> None:
    room = state.chamber.room
    if code == GRATE:
        sprite("Grate", x, y, False)
    elif code == BRAZIER:
        draw_brazier(state, room.brazier_index(cell), x, y, frame)
    elif code == GATE and not state.gate_open:
        solid_tile("Gate", x, y)
    elif code in (SLASH, BACKSLASH):
        draw_mirror(state, code, x, y)
    elif code == TIMBER and not state.broken >> room.timber_index(cell) & 1:
        sprite("Timber", x, y, False)
    elif code == CRYSTAL:
        draw_crystal(state, x, y, frame)


def draw_fixtures(state: RoomState, left: int, top: int, frame: int) -> None:
    for cell, code in enumerate(state.chamber.room.tiles):
        if code in (GRATE, BRAZIER, GATE, SLASH, BACKSLASH, TIMBER, CRYSTAL):
            draw_fixture(state, cell, code, left + cell % COLUMNS * TILE, top + cell // COLUMNS * TILE, frame)


def draw_room(state: RoomState, left: int, top: int, frame: int) -> None:
    draw_ground(state, left, top)
    draw_fixtures(state, left, top, frame)
