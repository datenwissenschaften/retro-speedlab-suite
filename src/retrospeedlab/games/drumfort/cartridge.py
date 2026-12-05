from retrospeedlab.games.drumfort import audio, view
from retrospeedlab.games.drumfort.codes import BREACH_BANNER, GAME_OVER, PLAY, WON
from retrospeedlab.games.drumfort.endless import cleared, endless
from retrospeedlab.games.drumfort.flow import advance, power_on
from retrospeedlab.games.drumfort.grid import LANE_HEIGHT, column_center, lane_top
from retrospeedlab.games.drumfort.layout import (
    BANNER,
    BANNER_KIND,
    CURSOR_COLUMN,
    CURSOR_LANE,
    LEVEL,
    MODE,
    PREVIOUS_BUTTONS,
)
from retrospeedlab.games.drumfort.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.drumfort.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.shared.pad import pad_bits

TITLE = "Drumfort"
VERSION = "2.0.5"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram, unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: bytes) -> int:
    return cleared(ram) if endless(ram) else ram[LEVEL]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] != PLAY:
        return None
    return ram[LEVEL], column_center(ram[CURSOR_COLUMN]), lane_top(ram[CURSOR_LANE]) + LANE_HEIGHT // 2


def camera(ram: bytes) -> tuple[int, int]:
    return 0, 0


def dead(ram: bytes) -> bool:
    return ram[MODE] == GAME_OVER or bool(ram[BANNER]) and ram[BANNER_KIND] == BREACH_BANNER


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
