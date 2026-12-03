import pyxel

from retrospeedlab.games.fusehop.palette import CLAY, CREAM, ICE, INK, MINT, MOSS, OCHRE, PLANK, RUST, STONE, TIMBER
from retrospeedlab.games.fusehop.tuning import BLAST_REACH, TILE

SHADOW_DEPTH = 3
SHADOW_SHADE = 0.5
ZONE_SHADE = 0.25
GLOW_EVERY = 16
SALT = 37
BRACKET = 4


def strata(x: int, y: int, tile: int, frame: int) -> None:
    pyxel.line(x + 1, y + 5 + tile % 3, x + TILE - 2, y + 5 + tile % 3, OCHRE)
    if tile % 4 == 0:
        pyxel.rect(x + 2, y + TILE - 4, TILE - 4, 2, TIMBER)
        pyxel.line(x + 2, y + TILE - 4, x + TILE - 3, y + TILE - 4, PLANK)


def salt(x: int, y: int, tile: int, frame: int) -> None:
    corner = tile * SALT % 4
    cx, cy = x + 3 + corner % 2 * 9, y + 3 + corner // 2 * 9
    pyxel.tri(cx - 2, cy + 2, cx + 2, cy + 2, cx, cy - 3, ICE)
    pyxel.pset(cx, cy - 1, CREAM)


def cinders(x: int, y: int, tile: int, frame: int) -> None:
    hot = (frame // GLOW_EVERY + tile) % 3 == 0
    crack = tile * SALT % (TILE - 6)
    pyxel.line(x + 3 + crack, y + 2, x + 6 + crack // 2, y + TILE - 3, OCHRE if hot else RUST)


def moss(x: int, y: int, tile: int, frame: int) -> None:
    for tuft in range(0, TILE, 4):
        pyxel.pset(x + tuft + tile % 3, y + 1, MOSS)
    if (frame // GLOW_EVERY + tile) % 5 == 0:
        pyxel.pset(x + 4 + tile % 7, y + 2, MINT)


def pipes(x: int, y: int, tile: int, frame: int) -> None:
    pyxel.rect(x + 1, y + 6, TILE - 2, 4, STONE)
    pyxel.line(x + 1, y + 6, x + TILE - 2, y + 6, CREAM)
    for rivet in (x + 3, x + TILE - 4):
        pyxel.pset(rivet, y + 8, INK)


def veins(x: int, y: int, tile: int, frame: int) -> None:
    start = tile * SALT % (TILE - 4)
    pyxel.line(x + 2 + start, y + 2, x + TILE - 3, y + 2 + start, CLAY)
    if (frame // GLOW_EVERY + tile) % 4 == 0:
        pyxel.pset(x + 2 + start, y + 2, CREAM)


ROCK_DETAILS = (strata, salt, cinders, moss, pipes, veins)


def rock_detail(look: int, x: int, y: int, tile: int, frame: int) -> None:
    ROCK_DETAILS[look % len(ROCK_DETAILS)](x, y, tile, frame)


def wall_shadow(x: int, y: int) -> None:
    pyxel.dither(SHADOW_SHADE)
    pyxel.rect(x, y, TILE, SHADOW_DEPTH, INK)
    pyxel.dither(1.0)


def blast_zone(x: int, y: int, hot: bool) -> None:
    span = (2 * BLAST_REACH + 1) * TILE
    left, top = x - BLAST_REACH * TILE, y - BLAST_REACH * TILE
    color = RUST if hot else OCHRE
    pyxel.dither(ZONE_SHADE)
    pyxel.rect(left, top, span, span, color)
    pyxel.dither(1.0)
    for cx, dx in ((left, 1), (left + span - 1, -1)):
        for cy, dy in ((top, 1), (top + span - 1, -1)):
            pyxel.line(cx, cy, cx + dx * BRACKET, cy, color)
            pyxel.line(cx, cy, cx, cy + dy * BRACKET, color)
