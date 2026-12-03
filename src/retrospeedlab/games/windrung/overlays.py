import pyxel

from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple
from retrospeedlab.games.windrung import layout as at
from retrospeedlab.games.windrung.codes import GUST_BANNER, JET_BANNER, LIFE_BANNER
from retrospeedlab.games.windrung.draw import centered
from retrospeedlab.games.windrung.palette import GOLD, GRASS, INK, MIST, PALE, PEACH, SKY, WHITE
from retrospeedlab.games.windrung.skies import SKIES
from retrospeedlab.games.windrung.stage import (
    at_storm_eye,
    delivery_index,
    in_endless,
    last_delivery,
    sky_index,
    sky_name,
)
from retrospeedlab.games.windrung.tuning import BANNER_FRAMES, DELIVERIES_PER_SKY, VIEW_CENTER, VIEW_WIDTH

BAND_TOP, BAND_HEIGHT = 96, 48
BANNER_Y = 40
BANNER_RISE = 8
BLINK = 8


def band() -> None:
    pyxel.rect(0, BAND_TOP, VIEW_WIDTH, BAND_HEIGHT, INK)
    for y in (BAND_TOP, BAND_TOP + BAND_HEIGHT - 1):
        pyxel.line(0, y, VIEW_WIDTH - 1, y, SKY)


def banner_text(ram: Memory) -> tuple[str, int] | None:
    kind = ram[at.BANNER]
    if kind == GUST_BANNER:
        return "GUST!", GOLD
    if kind == JET_BANNER:
        return "JETSTREAM!", PALE
    if kind == LIFE_BANNER:
        return "+1 BALLOON", GRASS
    return None


def draw_banner(ram: Memory) -> None:
    shown = banner_text(ram) if ram[at.BANNER_TIMER] else None
    if shown is None:
        return
    rise = min(BANNER_RISE, (BANNER_FRAMES - ram[at.BANNER_TIMER]) // 3)
    centered(VIEW_CENTER, BANNER_Y - rise, shown[0], shown[1], 2)


def heading(ram: Memory) -> str:
    if in_endless(ram):
        return "ENDLESS AIRMAIL"
    if at_storm_eye(ram):
        return "THE LAST LETTER"
    sky, delivery = sky_index(ram) + 1, delivery_index(ram) + 1
    return f"SKY {sky} OF {len(SKIES)}  LETTER {delivery} OF {DELIVERIES_PER_SKY}"


def task(ram: Memory) -> str:
    if at_storm_eye(ram):
        return "RIDE THE VORTEX INTO THE EYE"
    return "PICK THE WIND THAT BLOWS YOUR WAY"


def draw_intro(ram: Memory) -> None:
    band()
    centered(VIEW_CENTER, BAND_TOP + 6, heading(ram), MIST, 1)
    centered(VIEW_CENTER, BAND_TOP + 18, sky_name(ram), GOLD, 2)
    centered(VIEW_CENTER, BAND_TOP + 36, task(ram), WHITE, 1)


def draw_clear(ram: Memory) -> None:
    band()
    whole = last_delivery(ram)
    centered(VIEW_CENTER, BAND_TOP + 10, "SKY CLEAR!" if whole else "DELIVERED!", GOLD, 2)
    if whole and not in_endless(ram):
        split = triple(ram, at.SKY_SPLITS + sky_index(ram) * at.SPLIT_SIZE)
        centered(VIEW_CENTER, BAND_TOP + 32, f"{stopwatch(split)}   +1 BALLOON", WHITE, 1)
    else:
        centered(VIEW_CENTER, BAND_TOP + 32, f"BALLOONS {ram[at.LIVES]}", WHITE, 1)


def draw_lost(ram: Memory) -> None:
    band()
    centered(VIEW_CENTER, BAND_TOP + 10, "POP!", PEACH, 2)
    left = ram[at.LIVES]
    note = f"{left} BALLOON LEFT" if left == 1 else f"{left} BALLOONS LEFT"
    centered(VIEW_CENTER, BAND_TOP + 32, note if left else "NO BALLOONS LEFT", MIST, 1)


def draw_collapse(ram: Memory) -> None:
    band()
    centered(VIEW_CENTER, BAND_TOP + 10, "GROUNDED!", PEACH, 2)
    centered(VIEW_CENTER, BAND_TOP + 32, "THE SKY STARTS OVER", MIST, 1)


def draw_finale_band(ram: Memory) -> None:
    band()
    if ram[at.FRAME] // BLINK % 2:
        centered(VIEW_CENTER, BAND_TOP + 10, "THE STORM IS CALM!", GOLD, 2)
    centered(VIEW_CENTER, BAND_TOP + 32, "THE LAST LETTER LANDS DRY", WHITE, 1)
