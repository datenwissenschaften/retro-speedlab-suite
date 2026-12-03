import math

import pyxel

from retrospeedlab.games.quilt_night.codes import LOG_CABIN, PATTERNS
from retrospeedlab.games.quilt_night.draw import big_text, centered, centered_sprite, label, right_aligned
from retrospeedlab.games.quilt_night.fabric import (
    CLOTH_BANK,
    CLOTH_SPOT,
    CLOTH_TILE,
    MOSAIC_TOP,
    TILE,
    field_fabric,
    mosaic,
)
from retrospeedlab.games.quilt_night.layout import (
    CATCHES,
    CLEARED,
    FRAME,
    MISHAPS,
    MODE_TIMER,
    QUILT_SPLITS,
    SPLIT_SIZE,
    STITCHES,
    TIMER,
    TITLE_CLOCK,
    UNLOCKED,
)
from retrospeedlab.games.quilt_night.palette import (
    CREAM,
    DUSK,
    GOLD,
    INK,
    MOON,
    NIGHT,
    OCHRE,
    PLUM,
    ROSE,
    RUST,
    SAGE,
    SILVER,
    SKY,
    SLATE,
    WOOD,
)
from retrospeedlab.games.quilt_night.quilts import QUILT_NAMES
from retrospeedlab.games.quilt_night.sheet import FONT
from retrospeedlab.games.quilt_night.tuning import CENTER, SCREEN_HEIGHT, SCREEN_WIDTH
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple, word
from retrospeedlab.games.shared.title import LOGO_Y, TitleInk, draw_title_text

BLINK = 30
CANDLE_SPOT = (40, 24)
SMOKE_PUFFS = 4
OVER_TILES_TOP = 184
LOGO_STITCH = 6
LOGO_WIDTH = 198
LOGO = "QUILT NIGHT"
LOGO_SCALE = 3
NUMBER = 16
HOOK = "GRAN DOZED OFF. HER NEEDLE SEWS ON."
TITLE_INK = TitleInk(CREAM, INK, GOLD)
LOGO_COLORS = (ROSE, GOLD, SKY, SAGE, OCHRE)
STARS = tuple(((index * 73) % SCREEN_WIDTH, (index * 41) % 110 + 4) for index in range(28))
MOON_SPOT, MOON_RADIUS = (226, 92), 11
SCENE_LEFT, SCENE_TOP, SCENE_WIDTH, SCENE_HEIGHT = 40, 112, 176, 56
SCENE_STRIPS = 4
STRIP_FRAMES = 120
DAWN_BANDS = (NIGHT, DUSK, PLUM, ROSE, OCHRE)
SPLIT_TOP, SPLIT_GAP = 102, 9
SUN_SPOT, SUN_RADIUS = (128, 238), 34
QUILT_LEFT, QUILT_TOP = (SCREEN_WIDTH - PATTERNS * TILE) // 2, 58


def draw_sky(frame: int) -> None:
    pyxel.cls(INK)
    for index, (x, y) in enumerate(STARS):
        if (frame // 8 + index) % 9:
            pyxel.pset(x, y, MOON if index % 3 else SLATE)
    pyxel.circ(*MOON_SPOT, MOON_RADIUS, MOON)
    pyxel.circ(MOON_SPOT[0] + 5, MOON_SPOT[1] - 3, MOON_RADIUS - 2, INK)


def draw_needle_at(x: int, y: int) -> None:
    pyxel.line(x + 1, y, x + 12, y - 11, INK)
    pyxel.line(x, y, x + 11, y - 11, SILVER)
    pyxel.line(x + 1, y - 2, x + 10, y - 11, MOON)
    pyxel.rectb(x + 10, y - 14, 4, 4, SILVER)


def draw_scene(clock: int) -> None:
    left, top, width, height = SCENE_LEFT, SCENE_TOP, SCENE_WIDTH, SCENE_HEIGHT
    pyxel.rect(left - 4, top - 4, width + 8, height + 8, WOOD)
    for y in range(0, height, CLOTH_TILE):
        for x in range(0, width, CLOTH_TILE):
            size = min(CLOTH_TILE, width - x), min(CLOTH_TILE, height - y)
            pyxel.blt(left + x, top + y, CLOTH_BANK, *CLOTH_SPOT, *size)
    strip, progress = divmod(clock % (STRIP_FRAMES * SCENE_STRIPS), STRIP_FRAMES)
    sewn = strip * width // SCENE_STRIPS
    pyxel.blt(left, top, field_fabric(LOG_CABIN), 0, 0, sewn, height)
    seam_x = left + sewn + width // SCENE_STRIPS
    needle_y = top + height - progress * height // STRIP_FRAMES
    pyxel.line(left + sewn, top, left + sewn, top + height, GOLD)
    pyxel.line(seam_x, top + height, seam_x, needle_y, RUST)
    draw_needle_at(seam_x, needle_y)
    moth_x = seam_x + 20 + int(math.sin(clock / 23) * 12) if strip < SCENE_STRIPS - 1 else left + width - 24
    centered_sprite("Moth open" if clock // 6 % 2 else "Moth shut", min(left + width - 8, moth_x), top + 18)


def draw_running_stitch(y: int, width: int, clock: int) -> None:
    left = CENTER - width // 2
    for x in range(left, left + width, LOGO_STITCH):
        pyxel.line(x, y, x + LOGO_STITCH // 2 - 1, y, RUST if (x - left + clock // 4) % (2 * LOGO_STITCH) else GOLD)


def draw_logo(clock: int) -> None:
    colors = tuple(LOGO_COLORS[index % len(LOGO_COLORS)] for index in range(len(LOGO)))
    big_text(CENTER, LOGO_Y + 4 - clock // 10 % 24 // 23, LOGO, colors, LOGO_SCALE)
    draw_running_stitch(LOGO_Y + 32, LOGO_WIDTH, clock)


def draw_title(ram: Memory) -> None:
    clock = word(ram, TITLE_CLOCK)
    draw_sky(clock)
    draw_logo(clock)
    draw_scene(clock)
    draw_title_text(FONT, NUMBER, HOOK, bool(ram[UNLOCKED]), clock, TITLE_INK)


def draw_dawn() -> None:
    band = SCREEN_HEIGHT // len(DAWN_BANDS)
    for index, color in enumerate(DAWN_BANDS):
        pyxel.rect(0, index * band, SCREEN_WIDTH, band, color)
        pyxel.dither(0.5)
        pyxel.rect(0, (index + 1) * band - 4, SCREEN_WIDTH, 4, color)
        pyxel.dither(1.0)


def draw_finished_quilt(frame: int) -> None:
    bank = mosaic()
    width = PATTERNS * TILE
    pyxel.rect(QUILT_LEFT - 4, QUILT_TOP - 4, width + 8, TILE + 8, WOOD)
    for index in range(PATTERNS):
        pyxel.blt(QUILT_LEFT + index * TILE, QUILT_TOP, bank, index * TILE, MOSAIC_TOP, TILE, TILE)
    for x in range(QUILT_LEFT - 2, QUILT_LEFT + width + 2, 6):
        pyxel.line(x, QUILT_TOP - 3, x + 2, QUILT_TOP - 3, CREAM)
        pyxel.line(x, QUILT_TOP + TILE + 2, x + 2, QUILT_TOP + TILE + 2, CREAM)
    glint = QUILT_LEFT + frame * 2 % (width + 40) - 20
    pyxel.dither(0.35)
    pyxel.line(glint, QUILT_TOP, glint + 8, QUILT_TOP + TILE - 1, CREAM)
    pyxel.dither(1.0)


def draw_splits(ram: Memory) -> None:
    for index, name in enumerate(QUILT_NAMES):
        y = SPLIT_TOP + index * SPLIT_GAP
        label(44, y, f"{index + 1} {name}", MOON, 1)
        right_aligned(212, y, stopwatch(triple(ram, QUILT_SPLITS + index * SPLIT_SIZE)), CREAM, 1)


def tally(ram: Memory) -> str:
    return f"{word(ram, STITCHES)} STITCHES  {word(ram, CATCHES)} MOTHS  {word(ram, MISHAPS)} SLIPS"


def draw_win(ram: Memory) -> None:
    frame = ram[FRAME]
    draw_dawn()
    pyxel.circ(*SUN_SPOT, SUN_RADIUS, GOLD)
    pyxel.circ(*SUN_SPOT, SUN_RADIUS - 8, CREAM)
    pyxel.rect(16, 4, SCREEN_WIDTH - 32, 176, INK)
    pyxel.rectb(16, 4, SCREEN_WIDTH - 32, 176, GOLD)
    centered(CENTER, 10, "GRAN WAKES UP WARM", GOLD, 2)
    big_text(CENTER, 28, stopwatch(triple(ram, TIMER)), (CREAM,), 3)
    draw_finished_quilt(frame)
    draw_splits(ram)
    centered(CENTER, 168, tally(ram), SAGE, 1)
    if not ram[MODE_TIMER] and frame // BLINK % 2 == 0:
        pyxel.rect(CENTER - 40, 218, 80, 15, INK)
        centered(CENTER, 222, "PRESS ENTER", CREAM, 1)


def draw_candle(frame: int) -> None:
    x, y = CANDLE_SPOT
    pyxel.rect(x - 10, y + 22, 20, 4, WOOD)
    pyxel.rect(x - 4, y, 8, 22, CREAM)
    pyxel.line(x - 4, y, x - 4, y + 21, MOON)
    pyxel.line(x, y - 4, x, y - 1, INK)
    for step in range(SMOKE_PUFFS):
        rise = (frame // 3 + step * 6) % (SMOKE_PUFFS * 6)
        pyxel.pset(x + int(math.sin((frame + step * 9) / 7) * 3), y - 6 - rise, SLATE)


def draw_sewn_tiles(count: int) -> None:
    shown = min(count, PATTERNS)
    left = CENTER - shown * TILE // 2
    bank = mosaic()
    for index in range(shown):
        pyxel.blt(left + index * TILE, OVER_TILES_TOP, bank, index * TILE, MOSAIC_TOP, TILE, TILE)


def draw_over(ram: Memory) -> None:
    frame = ram[FRAME]
    draw_sky(frame)
    pyxel.rect(24, 60, SCREEN_WIDTH - 48, 116, INK)
    pyxel.rectb(24, 60, SCREEN_WIDTH - 48, 116, ROSE)
    draw_candle(frame)
    centered(CENTER, 70, "THE CANDLE'S OUT", ROSE, 2)
    centered(CENTER, 94, "QUILTS SEWN TONIGHT", MOON, 1)
    big_text(CENTER, 108, str(word(ram, CLEARED)), (GOLD,), 3)
    centered(CENTER, 140, tally(ram), CREAM, 1)
    centered(CENTER, 152, f"TIME {stopwatch(triple(ram, TIMER))}", CREAM, 1)
    draw_sewn_tiles(word(ram, CLEARED))
    if not ram[MODE_TIMER] and frame // BLINK % 2 == 0:
        centered(CENTER, 226, "PRESS ENTER", GOLD, 1)
