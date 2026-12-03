import pyxel

from retrospeedlab.games.milkhop import layout as at
from retrospeedlab.games.milkhop.codes import DRIFTED, REVERSE_BANNER, SPLASHED, SQUASHED
from retrospeedlab.games.milkhop.districts import CAMPAIGN
from retrospeedlab.games.milkhop.draw import centered
from retrospeedlab.games.milkhop.palette import LEAF, MILK, MUSTARD, NIGHT, RIPPLE, ROSE, STONE
from retrospeedlab.games.milkhop.stage import at_finale, cleared, district_index, district_name, in_endless, quota
from retrospeedlab.games.milkhop.tuning import BANNER_FRAMES, CENTER, SCREEN_WIDTH
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple

BAND_TOP, BAND_HEIGHT = 100, 36
BANNER_Y = 116
BANNER_RISE = 8
BLINK = 8
CAMPAIGN_DISTRICTS = len(CAMPAIGN) - 1
MISHAP_LINES = {SQUASHED: "BUMPED!", SPLASHED: "SPLASH!", DRIFTED: "SWEPT AWAY!"}


def band() -> None:
    pyxel.rect(0, BAND_TOP, SCREEN_WIDTH, BAND_HEIGHT, NIGHT)
    for y in (BAND_TOP, BAND_TOP + BAND_HEIGHT - 1):
        pyxel.line(0, y, SCREEN_WIDTH - 1, y, STONE)


def two_lines(top: tuple[str, int], bottom: tuple[str, int]) -> None:
    band()
    centered(CENTER, BAND_TOP + 5, top[0], top[1], 2)
    centered(CENTER, BAND_TOP + 24, bottom[0], bottom[1], 1)


def draw_banner(ram: Memory) -> None:
    if not ram[at.BANNER_TIMER] or ram[at.BANNER] != REVERSE_BANNER:
        return
    rise = min(BANNER_RISE, (BANNER_FRAMES - ram[at.BANNER_TIMER]) // 3)
    centered(CENTER, BANNER_Y + BANNER_RISE - rise, "TRAFFIC TURNS!", MUSTARD, 2)


def intro_line(ram: Memory) -> str:
    bottles = f"DELIVER {quota(ram)} BOTTLES"
    if in_endless(ram):
        return "HOP NORTH WITH THE BOTTLE"
    if at_finale(ram):
        return f"THE LAST ROUND   {bottles}"
    return f"STOP {district_index(ram) + 1} OF {CAMPAIGN_DISTRICTS}   {bottles}"


def draw_intro(ram: Memory) -> None:
    two_lines((district_name(ram), MUSTARD), (intro_line(ram), MILK))


def draw_clear(ram: Memory) -> None:
    if in_endless(ram):
        centered(CENTER, BANNER_Y, f"STREET {cleared(ram) + 1} DONE!", LEAF, 2)
        return
    split = triple(ram, at.DISTRICT_SPLITS + district_index(ram) * at.SPLIT_SIZE)
    two_lines(("ROUND DONE!", LEAF), (f"SPLIT {stopwatch(split)}   ONE LIFE MORE", MILK))


def draw_lost(ram: Memory) -> None:
    left = ram[at.LIVES]
    note = f"{left} LIFE LEFT" if left == 1 else f"{left} LIVES LEFT"
    two_lines((MISHAP_LINES[ram[at.DEATH]], ROSE), (note if left else "NO LIVES LEFT", MILK))


def draw_spill(ram: Memory) -> None:
    two_lines(("CRATE TIPPED!", ROSE), ("FRESH CRATE. SAME STREETS.", MILK))


def draw_finale(ram: Memory) -> None:
    band()
    if ram[at.FRAME] // BLINK % 2:
        centered(CENTER, BAND_TOP + 5, "MARKET DAY!", MUSTARD, 2)
    centered(CENTER, BAND_TOP + 24, "THE LAST CRATE IS EMPTY", RIPPLE, 1)
