import pyxel

from retrospeedlab.games.quilt_night.cast import HERO, LAB_INK, LAP_Y, blit, gran, notes
from retrospeedlab.games.quilt_night.codes import PATTERNS
from retrospeedlab.games.quilt_night.fabric import MOSAIC_TOP, TILE, mosaic
from retrospeedlab.games.quilt_night.palette import CREAM, DUSK, GOLD, NIGHT, OCHRE, RUST, WOOD
from retrospeedlab.games.quilt_night.sampler import sampler
from retrospeedlab.games.quilt_night.sewing import LAP_SCALE
from retrospeedlab.games.shared.cutscene import Shot
from retrospeedlab.games.shared.lab import FLOOR_Y, draw_bricks

FACE = 13
SWING = 20
SEAM = ((136, 72), (232, 72), (232, 160), (136, 160), (136, 72))
SEAM_FRAMES, CLOSES = 30, 120
CLOCK_SPOT = (72, 92)
WAKE_SPOT = (60, 84)
POPS_OUT, SINGS, WAKES = 10, 24, 96
NOTE_EVERY = 24
GRAN_X = 168


def hand(x: int, y: int, angle: float, length: int, color: int) -> None:
    pyxel.line(x, y, x + pyxel.cos(angle) * length, y + pyxel.sin(angle) * length, color)


def cuckoo_clock(x: int, y: int, time: tuple[int, int], out: int, clock: int) -> None:
    hours, minutes = time
    swing = pyxel.sin(clock * 6) * SWING
    pyxel.line(x, y + 20, x + swing, y + 56, OCHRE)
    pyxel.circ(x + swing, y + 56, 4, GOLD)
    for side in (-8, 8):
        pyxel.line(x + side, y + 20, x + side, y + 44 + side // 4, OCHRE)
        pyxel.elli(x + side - 3, y + 44 + side // 4, 6, 9, WOOD)
    pyxel.tri(x - 30, y - 18, x + 30, y - 18, x, y - 42, RUST)
    pyxel.rect(x - 24, y - 18, 48, 40, WOOD)
    pyxel.circ(x, y + 4, FACE, CREAM)
    for tick in range(12):
        pyxel.pset(x + pyxel.cos(tick * 30) * (FACE - 2), y + 4 + pyxel.sin(tick * 30) * (FACE - 2), NIGHT)
    hand(x, y + 4, minutes * 6 - 90, FACE - 3, NIGHT)
    hand(x, y + 4, (hours + minutes / 60) * 30 - 90, FACE - 6, RUST)
    pyxel.rect(x - 5, y - 16, 10, 8, NIGHT)
    if out:
        blit("Cuckoo", x + min(out, 10), y - 10, True, HERO)


def stitching(clock: int) -> None:
    pyxel.cls(NIGHT)
    draw_bricks(LAB_INK, 0, 26, pyxel.width, FLOOR_Y)
    pyxel.rect(0, FLOOR_Y, pyxel.width, 32, WOOD)
    cuckoo_clock(*CLOCK_SPOT, (5, 55), 0, clock)
    left, top = SEAM[0]
    right, bottom = SEAM[2]
    pyxel.rect(left - 6, top - 6, right - left + 12, bottom - top + 12, DUSK)
    if clock >= CLOSES:
        pyxel.clip(left, top, right - left, bottom - top)
        for row in range(0, bottom - top, TILE):
            for column in range(0, right - left, TILE):
                pyxel.blt(left + column, top + row, mosaic(), 0, MOSAIC_TOP, TILE, TILE, None)
        pyxel.clip()
    done = min(clock, CLOSES)
    for side in range(len(SEAM) - 1):
        (x0, y0), (x1, y1) = SEAM[side], SEAM[side + 1]
        part = max(0, min(SEAM_FRAMES, done - side * SEAM_FRAMES))
        x, y = x0 + (x1 - x0) * part // SEAM_FRAMES, y0 + (y1 - y0) * part // SEAM_FRAMES
        pyxel.line(x0, y0, x, y, GOLD if clock >= CLOSES else RUST)
        if 0 < part < SEAM_FRAMES:
            blit("Bodkin", x + 4, y + 2, False, HERO)


def waking(clock: int) -> None:
    pyxel.cls(NIGHT)
    draw_bricks(LAB_INK, 0, 26, pyxel.width, FLOOR_Y)
    pyxel.dither(0.4)
    pyxel.rect(120, 40, 100, FLOOR_Y - 40, GOLD)
    pyxel.dither(1.0)
    pyxel.rect(0, FLOOR_Y, pyxel.width, 32, WOOD)
    cuckoo_clock(*WAKE_SPOT, (6, 0), max(0, clock - POPS_OUT), clock)
    notes(WAKE_SPOT[0] + 14, WAKE_SPOT[1] - 18, clock - SINGS, NOTE_EVERY)
    rock = gran("Gran awake" if clock >= WAKES else "Gran asleep", GRAN_X, clock, HERO)
    sampler(GRAN_X + rock, LAP_Y, LAP_SCALE, PATTERNS, clock)


CUCKOO_SHOT = Shot(
    180,
    waking,
    (),
    ("SIX O'CLOCK. THE CUCKOO SINGS.", "GRAN WAKES UP WARM."),
    "T240 Q100 @3 V30 O5 L64 C R C",
)
