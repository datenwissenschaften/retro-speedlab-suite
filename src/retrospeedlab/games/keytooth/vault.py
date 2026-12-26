import pyxel

from retrospeedlab.games.keytooth.draw import glow, recolor, solid_tile, tinted
from retrospeedlab.games.keytooth.grounds import draw_floor, torch
from retrospeedlab.games.keytooth.palette import BONE, CLEAR_KEY, GOLD, INK, MIST, ORANGE, RED, STONE
from retrospeedlab.games.keytooth.sheet import spot
from retrospeedlab.games.keytooth.themes import THEMES
from retrospeedlab.games.keytooth.tuning import TILE

VAULT_LOOK = 5
WALL_TOP, WALL_ROWS = 40, 3
FLOOR_TOP = WALL_TOP + WALL_ROWS * TILE
SAFE_X, SAFE_Y, SAFE_SCALE = 128, 70, 4
RING_ON_DOOR = (SAFE_X, SAFE_Y - 30)
TORCHES = (40, 216)
WARDEN_SCALE = 2


def vault_room(clock: int) -> None:
    pyxel.cls(INK)
    draw_floor(VAULT_LOOK, 0, 0, FLOOR_TOP, clock)
    theme = THEMES[VAULT_LOOK]
    for y in range(FLOOR_TOP - TILE, -TILE, -TILE):
        for column in range(pyxel.width // TILE):
            recolor(theme.wall)
            solid_tile("Wall", column * TILE, y)
            pyxel.pal()
    pyxel.rect(0, FLOOR_TOP, pyxel.width, 2, INK)
    for x in TORCHES:
        glow(x, WALL_TOP + 22, 12, ORANGE, 0.2)
        torch(x, WALL_TOP + 24, theme.accent, clock)


def safe(opened: int, clock: int) -> None:
    placement = spot("Safe")
    size = TILE * SAFE_SCALE
    left, top = SAFE_X - size // 2, SAFE_Y - size // 2
    if not opened:
        pyxel.blt(
            SAFE_X - TILE // 2,
            SAFE_Y - TILE // 2,
            placement.bank,
            placement.x,
            placement.y,
            TILE,
            TILE,
            scale=SAFE_SCALE,
        )
        return
    glow(SAFE_X, SAFE_Y, 34 + clock % 4, GOLD, 0.3)
    pyxel.rect(left, top, size, size - 4, INK)
    pyxel.rect(left + 4, top + 4, size - 8, size - 12, GOLD)
    pyxel.dither(0.5)
    pyxel.rect(left + 10, top + 10, size - 20, size - 24, BONE)
    pyxel.dither(1.0)
    slab = max(8, size - opened * 2)
    pyxel.rect(left - slab // 3, top, slab, size - 4, STONE)
    pyxel.rectb(left - slab // 3, top, slab, size - 4, INK)
    pyxel.line(left - slab // 3 + 2, top + 2, left - slab // 3 + 2, top + size - 8, MIST)


def warden(x: int, y: int, clock: int, beaten: int) -> None:
    placement = spot("Lockwarden")
    size = placement.width
    if beaten:
        pyxel.dither(max(0.0, 1 - beaten / 70))
        tinted(GOLD if clock % 4 < 2 else STONE)
    else:
        glow(x, y + 6, 18 + clock // 6 % 3, RED, 0.25)
    left, top = x - size // 2, y - size // 2
    pyxel.blt(left, top, placement.bank, placement.x, placement.y, size, size, CLEAR_KEY, scale=WARDEN_SCALE)
    pyxel.pal()
    pyxel.dither(1.0)
