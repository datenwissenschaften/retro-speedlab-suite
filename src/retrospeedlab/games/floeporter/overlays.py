import pyxel

from retrospeedlab.games.floeporter import layout as at
from retrospeedlab.games.floeporter.codes import PAR_BANNER, UNDER_BANNER
from retrospeedlab.games.floeporter.draw import centered
from retrospeedlab.games.floeporter.floes import FLOES
from retrospeedlab.games.floeporter.palette import FROST, GREEN, NIGHT, RED, ROPE, SLATE, WAVE, WHITE
from retrospeedlab.games.floeporter.stage import (
    at_finale,
    cleared,
    floe_index,
    floe_name,
    in_endless,
    last_room,
    room_index,
)
from retrospeedlab.games.floeporter.transitions import thaw_frames
from retrospeedlab.games.floeporter.tuning import BANNER_FRAMES, CENTER, SCREEN_WIDTH
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple

BAND_TOP, BAND_HEIGHT = 190, 36
BANNER_Y = 26
BANNER_RISE = 8
BLINK = 8
CAMPAIGN_FLOES = len(FLOES) - 1


def band() -> None:
    pyxel.rect(0, BAND_TOP, SCREEN_WIDTH, BAND_HEIGHT, NIGHT)
    for y in (BAND_TOP, BAND_TOP + BAND_HEIGHT - 1):
        pyxel.line(0, y, SCREEN_WIDTH - 1, y, SLATE)


def two_lines(top: tuple[str, int], bottom: tuple[str, int]) -> None:
    band()
    centered(CENTER, BAND_TOP + 5, top[0], top[1], 2)
    centered(CENTER, BAND_TOP + 24, bottom[0], bottom[1], 1)


def draw_banner(ram: Memory) -> None:
    if not ram[at.BANNER_TIMER] or ram[at.BANNER] not in (PAR_BANNER, UNDER_BANNER):
        return
    rise = min(BANNER_RISE, (BANNER_FRAMES - ram[at.BANNER_TIMER]) // 3)
    text = "UNDER PAR!" if ram[at.BANNER] == UNDER_BANNER else "PAR!"
    centered(CENTER, BANNER_Y + BANNER_RISE - rise, text, GREEN, 2)


def room_line(ram: Memory) -> str:
    par = f"PAR {ram[at.PAR]}"
    if in_endless(ram):
        return f"{par}   THAW {stopwatch(thaw_frames(ram[at.PAR]))}"
    rooms = len(FLOES[floe_index(ram)].rooms)
    if at_finale(ram):
        return f"THE LAST FLOE   ROOM {room_index(ram) + 1} OF {rooms}   {par}"
    return f"FLOE {floe_index(ram) + 1} OF {CAMPAIGN_FLOES}   ROOM {room_index(ram) + 1} OF {rooms}   {par}"


def draw_intro(ram: Memory) -> None:
    title = f"ROOM {cleared(ram) + 1}" if in_endless(ram) and room_index(ram) else floe_name(ram)
    two_lines((title, ROPE), (room_line(ram), FROST))


def draw_clear(ram: Memory) -> None:
    moves = f"{ram[at.MOVES]} MOVES   PAR {ram[at.PAR]}"
    if last_room(ram) and not in_endless(ram):
        split = triple(ram, at.FLOE_SPLITS + floe_index(ram) * at.SPLIT_SIZE)
        two_lines(("FLOE CLEAR!", GREEN), (f"{moves}   SPLIT {stopwatch(split)}", WHITE))
        return
    two_lines(("ROOM CLEAR!", GREEN), (moves, WHITE))


def draw_finale(ram: Memory) -> None:
    band()
    if ram[at.FRAME] // BLINK % 2:
        centered(CENTER, BAND_TOP + 5, "THE FLOE HOLDS!", ROPE, 2)
    centered(CENTER, BAND_TOP + 24, "NOT ONE CRATE IN THE SEA", FROST, 1)


def draw_melt(ram: Memory) -> None:
    rooms = cleared(ram)
    two_lines(("THE FLOE MELTED", RED), (f"{rooms} {'ROOM' if rooms == 1 else 'ROOMS'} CLEARED", WAVE))
