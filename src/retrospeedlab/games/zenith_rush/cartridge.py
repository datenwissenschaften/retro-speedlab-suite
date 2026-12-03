from retrospeedlab.games.shared.pad import pad_bits
from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.zenith_rush import audio, view
from retrospeedlab.games.zenith_rush.codes import CLEAR, DYING, GAME_OVER, INTRO, PLAY, WON
from retrospeedlab.games.zenith_rush.course import cleared, endless_on
from retrospeedlab.games.zenith_rush.flow import advance, power_on
from retrospeedlab.games.zenith_rush.layout import LEVEL, MODE, PREVIOUS_BUTTONS, SCROLL, SHIP_X, SHIP_Y
from retrospeedlab.games.zenith_rush.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.zenith_rush.sheet import SPRITES as SHEET_SPRITES

TITLE = "Parry Swift"
VERSION = "1.2.6"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram, unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: bytes) -> int:
    return cleared(ram) if endless_on(ram) else ram[LEVEL]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return endless_on(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in (INTRO, PLAY, DYING, CLEAR):
        return None
    return level(ram), ram[SHIP_X], ram[SHIP_Y] - word(ram, SCROLL)


def camera(ram: bytes) -> tuple[int, int]:
    return 0, -word(ram, SCROLL)


def dead(ram: bytes) -> bool:
    return ram[MODE] in (DYING, GAME_OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
