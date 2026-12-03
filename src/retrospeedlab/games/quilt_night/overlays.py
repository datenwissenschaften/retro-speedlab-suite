import pyxel

from retrospeedlab.games.quilt_night.codes import (
    BOBBIN,
    CAUGHT_BANNER,
    FRAYED,
    MOTH,
    QUEEN,
    SNARL,
    SNIPPED,
    SPOOL_BANNER,
    UNPICKED,
)
from retrospeedlab.games.quilt_night.draw import centered, centered_sprite
from retrospeedlab.games.quilt_night.layout import (
    BANNER,
    BANNER_TIMER,
    DEATH,
    FRAME,
    LIVES,
    QUILT_SPLITS,
    SEWN,
    SPLIT_SIZE,
)
from retrospeedlab.games.quilt_night.palette import CREAM, GOLD, INK, MOON, OCHRE, ROSE, RUST, SAGE, SLATE
from retrospeedlab.games.quilt_night.quilt import Quilt
from retrospeedlab.games.quilt_night.quilts import CAMPAIGN
from retrospeedlab.games.quilt_night.stage import at_finale, in_endless, quilt_index
from retrospeedlab.games.quilt_night.tuning import BANNER_FRAMES, CELLS, CENTER, PERCENT, SCREEN_WIDTH
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple, word

BAND_TOP, BAND_HEIGHT = 92, 44
CARD_TOP, CARD_HEIGHT = 70, 92
BANNER_Y = 40
BANNER_RISE = 6
BLINK = 8
ICON_GAP = 22
MISHAPS = {
    UNPICKED: ("UNPICKED!", "A MOTH TUGGED THE THREAD"),
    SNIPPED: ("SNIPPED!", "SNIPS ON THE SEAM"),
    FRAYED: ("FRAYED!", "IT UNRAVELLED UP TO YOU"),
}
BANNERS = {CAUGHT_BANNER: ("MOTH SEWN IN!", SAGE), SPOOL_BANNER: ("OUT OF THREAD!", ROSE)}
FLIER_ICONS = {MOTH: "Moth open", BOBBIN: "Bobbin", QUEEN: "Queen open"}


def band(top: int, height: int) -> None:
    pyxel.rect(0, top, SCREEN_WIDTH, height, INK)
    for y in (top, top + height - 1):
        pyxel.line(0, y, SCREEN_WIDTH - 1, y, SLATE)
    for x in range(4, SCREEN_WIDTH, 8):
        pyxel.line(x, top + 2, x + 3, top + 2, RUST)
        pyxel.line(x, top + height - 3, x + 3, top + height - 3, RUST)


def two_lines(top: tuple[str, int], bottom: tuple[str, int]) -> None:
    band(BAND_TOP, BAND_HEIGHT)
    centered(CENTER, BAND_TOP + 9, top[0], top[1], 2)
    centered(CENTER, BAND_TOP + 29, bottom[0], bottom[1], 1)


def three_lines(top: tuple[str, int], middle: tuple[str, int], bottom: tuple[str, int]) -> None:
    band(BAND_TOP, BAND_HEIGHT + 10)
    centered(CENTER, BAND_TOP + 9, top[0], top[1], 2)
    centered(CENTER, BAND_TOP + 29, middle[0], middle[1], 1)
    centered(CENTER, BAND_TOP + 40, bottom[0], bottom[1], 1)


def draw_banner(ram: Memory) -> None:
    if not ram[BANNER_TIMER] or ram[BANNER] not in BANNERS:
        return
    text, color = BANNERS[ram[BANNER]]
    rise = min(BANNER_RISE, (BANNER_FRAMES - ram[BANNER_TIMER]) // 2)
    width = len(text) * 12 + 12
    top = BANNER_Y + BANNER_RISE - rise
    pyxel.rect(CENTER - width // 2, top - 4, width, 22, INK)
    pyxel.rectb(CENTER - width // 2, top - 4, width, 22, color)
    centered(CENTER, top, text, color, 2)


def hazard_icons(quilt: Quilt) -> list[str]:
    icons = [FLIER_ICONS[flier.kind] for flier in quilt.fliers if flier.kind in FLIER_ICONS]
    icons += ["Snips open"] * bool(quilt.snips) + ["Pin"] * bool(quilt.pins)
    return list(dict.fromkeys(icons))


def draw_icons(quilt: Quilt, y: int) -> None:
    icons = hazard_icons(quilt)
    left = CENTER - (len(icons) - 1) * ICON_GAP // 2
    for index, name in enumerate(icons):
        centered_sprite(name, left + index * ICON_GAP, y)
    if any(flier.kind == SNARL for flier in quilt.fliers):
        x = left + len(icons) * ICON_GAP
        for step in range(8):
            pyxel.pset(x - 8 + step * 2, y + (step % 3) - 1, OCHRE)


def intro_heading(ram: Memory) -> str:
    if in_endless(ram):
        return "ENDLESS NIGHT"
    if at_finale(ram):
        return "THE LAST QUILT"
    return f"QUILT {quilt_index(ram) + 1} OF {len(CAMPAIGN)}"


def draw_intro(ram: Memory, quilt: Quilt) -> None:
    band(CARD_TOP, CARD_HEIGHT)
    centered(CENTER, CARD_TOP + 8, intro_heading(ram), MOON, 1)
    centered(CENTER, CARD_TOP + 20, quilt.name, GOLD, 2)
    centered(CENTER, CARD_TOP + 40, quilt.tagline, CREAM, 1)
    draw_icons(quilt, CARD_TOP + 60)
    centered(CENTER, CARD_TOP + 76, f"SEW {quilt.goal}% OF THE CLOTH", SAGE, 1)


def draw_lost(ram: Memory) -> None:
    title, line = MISHAPS[ram[DEATH]] if ram[DEATH] in MISHAPS else ("OUCH!", "")
    left = ram[LIVES]
    note = "NO THIMBLES LEFT" if not left else f"{left} THIMBLE{'S' if left > 1 else ''} LEFT"
    three_lines((title, ROSE), (line, CREAM), (note, MOON))


def draw_unravel() -> None:
    two_lines(("IT ALL UNRAVELS", ROSE), ("THIS QUILT STARTS OVER", CREAM))


def draw_clear(ram: Memory, quilt: Quilt) -> None:
    sewn = word(ram, SEWN) * PERCENT // CELLS
    split = triple(ram, QUILT_SPLITS + quilt_index(ram) * SPLIT_SIZE)
    tail = f"{sewn}% SEWN" if in_endless(ram) else f"{sewn}% IN {stopwatch(split)}"
    three_lines(("SEWN!", GOLD), (f"{quilt.name}: {tail}", CREAM), ("+1 THIMBLE", SAGE))


def draw_finale(ram: Memory) -> None:
    band(BAND_TOP, BAND_HEIGHT)
    if ram[FRAME] // BLINK % 2:
        centered(CENTER, BAND_TOP + 9, "THE STAR IS SEWN!", GOLD, 2)
    centered(CENTER, BAND_TOP + 29, "THE MOTH QUEEN FLIES OFF AT DAWN", MOON, 1)
