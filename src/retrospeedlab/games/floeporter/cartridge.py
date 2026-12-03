from retrospeedlab.games.floeporter import audio, view
from retrospeedlab.games.floeporter.board import stuck
from retrospeedlab.games.floeporter.codes import MELT, OVER, PLAY, WON, WORLD
from retrospeedlab.games.floeporter.flow import advance, power_on
from retrospeedlab.games.floeporter.layout import FLOE, MODE, PREVIOUS_BUTTONS, ROOM
from retrospeedlab.games.floeporter.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.floeporter.roomview import porter_spot
from retrospeedlab.games.floeporter.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.floeporter.stage import cleared, in_endless
from retrospeedlab.games.floeporter.tuning import TILE
from retrospeedlab.games.shared.pad import pad_bits

TITLE = "Floeporter"
VERSION = "2.0.3"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram, unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: bytes) -> int:
    return cleared(ram) if in_endless(ram) else ram[FLOE]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return in_endless(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in WORLD:
        return None
    x, y = porter_spot(ram)
    return ram[ROOM], x + TILE // 2, y + TILE // 2


def camera(ram: bytes) -> tuple[int, int]:
    return 0, 0


def dead(ram: bytes) -> bool:
    return ram[MODE] in (MELT, OVER) or ram[MODE] == PLAY and stuck(ram)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
