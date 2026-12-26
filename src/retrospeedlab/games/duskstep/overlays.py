import pyxel

from retrospeedlab.games.duskstep import layout as at
from retrospeedlab.games.duskstep.campaign import CAMPAIGN
from retrospeedlab.games.duskstep.codes import CHECKPOINT_BANNER, FELL, FLIT_BANNER, SPIKED, TOP_SPEED_BANNER
from retrospeedlab.games.duskstep.draw import centered
from retrospeedlab.games.duskstep.palette import CREAM, INK, LEAF, MOON, ROSE, STONE, SUN
from retrospeedlab.games.duskstep.stage import at_finale, in_endless, route_index, route_name
from retrospeedlab.games.duskstep.tuning import BANNER_FRAMES, CENTER, SCREEN_WIDTH
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple

BAND_TOP, BAND_HEIGHT = 102, 36
BANNER_Y = 109
BANNER_RISE = 6
BLINK = 8
CAMPAIGN_ROUTES = len(CAMPAIGN) - 1
MISHAP_LINES = {FELL: "TUMBLED!", SPIKED: "SNAGGED!"}
BANNER_LINES = {
    CHECKPOINT_BANNER: ("CHECKPOINT", LEAF),
    TOP_SPEED_BANNER: ("TOP PACE!", SUN),
    FLIT_BANNER: ("THE MAGPIE FLITS!", MOON),
}


def band() -> None:
    pyxel.rect(0, BAND_TOP, SCREEN_WIDTH, BAND_HEIGHT, INK)
    for y in (BAND_TOP, BAND_TOP + BAND_HEIGHT - 1):
        pyxel.line(0, y, SCREEN_WIDTH - 1, y, STONE)


def two_lines(top: tuple[str, int], bottom: tuple[str, int]) -> None:
    band()
    centered(CENTER, BAND_TOP + 5, top[0], top[1], 2)
    centered(CENTER, BAND_TOP + 24, bottom[0], bottom[1], 1)


def draw_banner(ram: Memory) -> None:
    if not ram[at.BANNER_TIMER] or ram[at.BANNER] not in BANNER_LINES:
        return
    text, color = BANNER_LINES[ram[at.BANNER]]
    rise = min(BANNER_RISE, (BANNER_FRAMES - ram[at.BANNER_TIMER]) // 3)
    width = len(text) * 6 + 8
    pyxel.rect(CENTER - width // 2, BANNER_Y - 2 + BANNER_RISE - rise, width, 11, INK)
    centered(CENTER, BANNER_Y + BANNER_RISE - rise, text, color, 1)


def intro_line(ram: Memory) -> str:
    if in_endless(ram):
        return "RUN AS FAR AS THE NIGHT GOES"
    if at_finale(ram):
        return "CATCH THE MAGPIE WITH THE PARCEL"
    return f"STOP {route_index(ram) + 1} OF {CAMPAIGN_ROUTES}   POSTBOX AHEAD"


def draw_intro(ram: Memory) -> None:
    two_lines((route_name(ram), SUN), (intro_line(ram), CREAM))


def draw_clear(ram: Memory) -> None:
    split = triple(ram, at.ROUTE_SPLITS + route_index(ram) * at.SPLIT_SIZE)
    two_lines(("LETTER POSTED!", LEAF), (f"SPLIT {stopwatch(split)}   ONE LIFE MORE", CREAM))


def draw_lost(ram: Memory) -> None:
    left = ram[at.LIVES]
    note = f"{left} LIFE LEFT" if left == 1 else f"{left} LIVES LEFT"
    two_lines((MISHAP_LINES[ram[at.DEATH]], ROSE), (note if left else "NO LIVES LEFT", CREAM))


def draw_drop(ram: Memory) -> None:
    two_lines(("THE MAGPIE GOT AWAY!" if at_finale(ram) else "LETTER DROPPED!", ROSE), ("THE ROUTE STARTS OVER", CREAM))


def draw_finale(ram: Memory) -> None:
    band()
    if ram[at.FRAME] // BLINK % 2:
        centered(CENTER, BAND_TOP + 5, "GOT YOU, MAGPIE!", SUN, 2)
    centered(CENTER, BAND_TOP + 24, "THE LAST PARCEL IS SAFE", MOON, 1)
