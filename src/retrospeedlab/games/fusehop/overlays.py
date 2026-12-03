import pyxel

from retrospeedlab.games.fusehop import layout as at
from retrospeedlab.games.fusehop.codes import (
    ARMOR_BANNER,
    BORER_BANNER,
    CHAIN_BANNER,
    FREED_BANNER,
    FUSE_BANNER,
    HOP_BANNER,
    JARS_BANNER,
)
from retrospeedlab.games.fusehop.draw import centered
from retrospeedlab.games.fusehop.grid import pins_left
from retrospeedlab.games.fusehop.mines import MINE_NAMES, MINES
from retrospeedlab.games.fusehop.palette import CLAY, CREAM, ICE, INK, MINT, OCHRE, RUST, SKY, STONE
from retrospeedlab.games.fusehop.stage import at_borer, chamber_index, in_endless, last_chamber, mine_index, mine_name
from retrospeedlab.games.fusehop.tuning import BANNER_FRAMES, CENTER, CHAMBERS_PER_MINE, FIELD_LEFT, FIELD_WIDTH
from retrospeedlab.games.shared.clock import FRAMES_PER_SECOND, stopwatch
from retrospeedlab.games.shared.ram import Memory, triple

BAND_TOP, BAND_HEIGHT = 98, 48
BANNER_Y = 40
BANNER_RISE = 8
BLINK = 8


def band() -> None:
    pyxel.rect(FIELD_LEFT, BAND_TOP, FIELD_WIDTH, BAND_HEIGHT, INK)
    for y in (BAND_TOP, BAND_TOP + BAND_HEIGHT - 1):
        pyxel.line(FIELD_LEFT, y, FIELD_LEFT + FIELD_WIDTH - 1, y, SKY)


def fuse_seconds(frames: int) -> str:
    tenths = frames * 10 // FRAMES_PER_SECOND
    return f"{tenths // 10}.{tenths % 10}"


def banner_text(ram: Memory) -> tuple[str, int] | None:
    kind, value = ram[at.BANNER], ram[at.BANNER_VALUE]
    if kind == CHAIN_BANNER:
        return f"CHAIN x{value}!", OCHRE
    if kind == JARS_BANNER:
        return f"JARS x{value}", CREAM
    if kind == FUSE_BANNER:
        return f"FUSE {fuse_seconds(value)}S", ICE
    if kind == HOP_BANNER:
        return "KICKBACK!", MINT
    if kind == ARMOR_BANNER:
        return "ARMORED!", STONE
    if kind == FREED_BANNER:
        return "LIFT FREE!", MINT
    if kind == BORER_BANNER:
        return "DIRECT HIT!" if value else "BORER DOWN!", RUST
    return None


def draw_banner(ram: Memory) -> None:
    shown = banner_text(ram) if ram[at.BANNER_TIMER] else None
    if shown is None:
        return
    rise = min(BANNER_RISE, (BANNER_FRAMES - ram[at.BANNER_TIMER]) // 3)
    centered(CENTER, BANNER_Y - rise, shown[0], shown[1], 2)


def heading(ram: Memory) -> str:
    if in_endless(ram):
        return "ENDLESS MODE"
    if at_borer(ram):
        return "THE FINALE"
    return f"MINE {mine_index(ram) + 1} OF {len(MINES)}  CHAMBER {chamber_index(ram) + 1} OF {CHAMBERS_PER_MINE}"


def task(ram: Memory) -> str:
    if at_borer(ram):
        return "BLAST THE BORER WHILE IT VENTS"
    if pins_left(ram):
        return "BLOW THE PINS, THEN RIDE THE LIFT"
    return "RIDE THE LIFT OUT"


def draw_intro(ram: Memory) -> None:
    band()
    centered(CENTER, BAND_TOP + 6, heading(ram), STONE, 1)
    centered(CENTER, BAND_TOP + 18, mine_name(ram), RUST if at_borer(ram) else OCHRE, 2)
    centered(CENTER, BAND_TOP + 36, task(ram), CREAM, 1)


def draw_clear(ram: Memory) -> None:
    band()
    whole = last_chamber(ram)
    centered(CENTER, BAND_TOP + 10, "MINE CLEAR!" if whole else "LIFT UP!", OCHRE, 2)
    if whole and not in_endless(ram):
        split = triple(ram, at.MINE_SPLITS + min(ram[at.MINE], len(MINE_NAMES) - 1) * at.SPLIT_SIZE)
        centered(CENTER, BAND_TOP + 32, f"{stopwatch(split)}   +1 LIFE", CREAM, 1)
    else:
        centered(CENTER, BAND_TOP + 32, f"LIVES {ram[at.LIVES]}", CREAM, 1)


def draw_lost(ram: Memory) -> None:
    band()
    centered(CENTER, BAND_TOP + 10, "OUCH!", RUST, 2)
    left = ram[at.LIVES]
    note = f"{left} LIFE LEFT" if left == 1 else f"{left} LIVES LEFT"
    centered(CENTER, BAND_TOP + 32, note if left else "NO LIVES LEFT", STONE, 1)


def draw_collapse(ram: Memory) -> None:
    band()
    centered(CENTER, BAND_TOP + 10, "CAVE-IN!", RUST, 2)
    centered(CENTER, BAND_TOP + 32, "THE MINE STARTS OVER", STONE, 1)


def draw_finale_band(ram: Memory) -> None:
    band()
    if ram[at.FRAME] // BLINK % 2:
        centered(CENTER, BAND_TOP + 10, "THE DEEP IS QUIET!", OCHRE, 2)
    centered(CENTER, BAND_TOP + 32, "THE TUNNEL BORER IS SCRAP", CLAY, 1)
