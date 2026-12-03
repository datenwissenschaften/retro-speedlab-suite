import pyxel

from retrospeedlab.games.caromfist import layout as at
from retrospeedlab.games.caromfist.codes import (
    CAROM_BANNER,
    CHIP,
    CLEAR_BANNER,
    CONFETTI,
    DUST,
    LOCK_BANNER,
    SPARK,
    STAR,
)
from retrospeedlab.games.caromfist.districts import DISTRICTS
from retrospeedlab.games.caromfist.draw import arrow, centered
from retrospeedlab.games.caromfist.palette import BRASS, CORAL, FOAM, FOG, INK, KELP, PEACH, PLUM, SLATE, WHITE, WOOD
from retrospeedlab.games.caromfist.stage import cleared, current_boss, district, district_index, in_endless
from retrospeedlab.games.caromfist.tuning import BANNER_FRAMES, CENTER, SCREEN_WIDTH
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width
from retrospeedlab.games.shared.ram import Memory, triple

BAND_TOP, BAND_HEIGHT = 68, 50
BANNER_Y, BANNER_RISE = 50, 10
BLINK = 8
GO_X, GO_Y = 214, 100
PARTICLE_COLORS = {SPARK: BRASS, DUST: FOG, CHIP: WOOD, STAR: BRASS}
CONFETTI_COLORS = (CORAL, BRASS, FOAM, KELP, PLUM, WHITE)
BIG_HIT = 4
PLATE_PAD, PLATE_HEIGHT = 5, 24


def band() -> None:
    pyxel.rect(0, BAND_TOP, SCREEN_WIDTH, BAND_HEIGHT, INK)
    for y in (BAND_TOP, BAND_TOP + BAND_HEIGHT - 1):
        pyxel.line(0, y, SCREEN_WIDTH - 1, y, SLATE)


def plate(y: int, width: int) -> None:
    pyxel.rect(CENTER - width // 2 - PLATE_PAD, y - PLATE_PAD, width + PLATE_PAD * 2, PLATE_HEIGHT, INK)


def banner_text(ram: Memory) -> tuple[str, int] | None:
    kind = ram[at.BANNER]
    if kind == CAROM_BANNER:
        return f"{ram[at.BANNER_VALUE]} CAROM!", BRASS if ram[at.BANNER_VALUE] < BIG_HIT else CORAL
    if kind == LOCK_BANNER:
        return "FIGHT!", CORAL
    if kind == CLEAR_BANNER:
        return "CLEAR!", FOAM
    return None


def draw_banner(ram: Memory) -> None:
    shown = banner_text(ram) if ram[at.BANNER_TIMER] else None
    if shown is None:
        return
    rise = min(BANNER_RISE, (BANNER_FRAMES - ram[at.BANNER_TIMER]) // 3)
    plate(BANNER_Y - rise, text_width(shown[0], 2))
    centered(CENTER, BANNER_Y - rise, shown[0], shown[1], 2)


def draw_go(ram: Memory) -> None:
    if not ram[at.GO_TIMER] or ram[at.ENGAGED] or ram[at.FRAME] // BLINK % 2:
        return
    centered(GO_X, GO_Y - 4, "GO", BRASS, 2)
    arrow(GO_X + 16, GO_Y, 8, BRASS)


def draw_particles(ram: Memory) -> None:
    for slot in range(at.PARTICLE_SLOTS):
        base = at.PARTICLES + slot * at.PARTICLE_SIZE
        if not ram[base + at.PARTICLE_LIFE]:
            continue
        kind = ram[base + at.PARTICLE_KIND]
        color = CONFETTI_COLORS[slot % len(CONFETTI_COLORS)] if kind == CONFETTI else PARTICLE_COLORS[kind]
        size = 2 if kind in (STAR, CONFETTI, CHIP) else 1
        pyxel.rect(ram[base + at.PARTICLE_X], ram[base + at.PARTICLE_Y], size, size, color)


def draw_popups(ram: Memory) -> None:
    for slot in range(at.POPUP_SLOTS):
        base = at.POPUPS + slot * at.POPUP_SIZE
        if ram[base + at.POPUP_TIMER]:
            value = ram[base + at.POPUP_VALUE]
            big = value >= BIG_HIT
            y = ram[base + at.POPUP_Y] - (4 if big else 0)
            centered(ram[base + at.POPUP_X], y, f"x{value}", CORAL if big else PEACH, 2 if big else 1)


def heading(ram: Memory) -> str:
    if in_endless(ram):
        return f"ENDLESS LOCK {cleared(ram) + 1}"
    return f"DISTRICT {district_index(ram) + 1} OF {len(DISTRICTS)}"


def draw_intro(ram: Memory) -> None:
    band()
    centered(CENTER, BAND_TOP + 6, heading(ram), FOG, 1)
    centered(CENTER, BAND_TOP + 18, "THE OPEN STREET" if in_endless(ram) else district(ram).name, BRASS, 2)
    task = "CLEAR EVERY LOCK" if in_endless(ram) else f"BOSS: {current_boss(ram).name}"
    centered(CENTER, BAND_TOP + 37, task, FOAM, 1)


def draw_down(ram: Memory) -> None:
    band()
    centered(CENTER, BAND_TOP + 10, "KNOCKED DOWN", CORAL, 2)
    left = ram[at.LIVES]
    note = "NO LIVES LEFT" if not left else (f"{left} LIFE LEFT" if left == 1 else f"{left} LIVES LEFT")
    centered(CENTER, BAND_TOP + 32, note, FOG, 1)


def draw_wrecked(ram: Memory) -> None:
    band()
    centered(CENTER, BAND_TOP + 10, "WRECKED!", CORAL, 2)
    centered(CENTER, BAND_TOP + 32, "THE DISTRICT STARTS OVER", FOG, 1)


def draw_clear(ram: Memory) -> None:
    band()
    centered(CENTER, BAND_TOP + 10, "DISTRICT CLEAR!", FOAM, 2)
    split = triple(ram, at.DISTRICT_SPLITS + district_index(ram) * at.SPLIT_SIZE)
    centered(CENTER, BAND_TOP + 32, stopwatch(split), WHITE, 1)


def draw_finale(ram: Memory) -> None:
    band()
    if ram[at.FRAME] // BLINK % 2:
        centered(CENTER, BAND_TOP + 10, "OFF THE PIER HE GOES", BRASS, 2)
    centered(CENTER, BAND_TOP + 32, "THE HARBOR IS OPEN AGAIN", FOAM, 1)
