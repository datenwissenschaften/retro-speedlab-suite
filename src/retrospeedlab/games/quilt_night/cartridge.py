from retrospeedlab.games.quilt_night import audio, view
from retrospeedlab.games.quilt_night.actorsview import screen
from retrospeedlab.games.quilt_night.codes import LOST, OVER, UNRAVEL, WON, WORLD
from retrospeedlab.games.quilt_night.flow import advance, power_on
from retrospeedlab.games.quilt_night.layout import MODE, PREVIOUS_BUTTONS
from retrospeedlab.games.quilt_night.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.quilt_night.needle import needle_spot
from retrospeedlab.games.quilt_night.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.quilt_night.stage import in_endless, quilt_number
from retrospeedlab.games.shared.pad import pad_bits

TITLE = "Quilt Night"
VERSION = "1.0.2"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram, unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: bytes) -> int:
    return quilt_number(ram)


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return in_endless(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in WORLD:
        return None
    return level(ram), *screen(needle_spot(ram))


def camera(ram: bytes) -> tuple[int, int]:
    return 0, 0


def dead(ram: bytes) -> bool:
    return ram[MODE] in (LOST, UNRAVEL, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
