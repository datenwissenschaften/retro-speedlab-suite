from retrospeedlab.games.shared.pad import pad_bits
from retrospeedlab.games.sluicewell import audio, view
from retrospeedlab.games.sluicewell.codes import IDLE, JAM, OVER, PLAY, WON
from retrospeedlab.games.sluicewell.flow import advance, power_on
from retrospeedlab.games.sluicewell.layout import ACTIVE, LOCK, MODE, PREVIOUS_BUTTONS
from retrospeedlab.games.sluicewell.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.sluicewell.piece import active_cells
from retrospeedlab.games.sluicewell.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.sluicewell.stage import cleared, in_endless
from retrospeedlab.games.sluicewell.tuning import CELL, WELL_LEFT, WELL_TOP

TITLE = "Lockkeeper Wren"
VERSION = "2.0.4"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram, unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: bytes) -> int:
    return cleared(ram) if in_endless(ram) else ram[LOCK]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return in_endless(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] != PLAY or ram[ACTIVE] == IDLE:
        return None
    columns, rows = zip(*active_cells(ram), strict=True)
    return (
        level(ram),
        WELL_LEFT + (min(columns) + max(columns) + 1) * CELL // 2,
        WELL_TOP + (min(rows) + max(rows) + 1) * CELL // 2,
    )


def camera(ram: bytes) -> tuple[int, int]:
    return 0, 0


def dead(ram: bytes) -> bool:
    return ram[MODE] in (JAM, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
