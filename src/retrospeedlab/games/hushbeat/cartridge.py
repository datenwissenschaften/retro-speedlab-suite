from retrospeedlab.games.hushbeat import audio, view
from retrospeedlab.games.hushbeat.actors import hero_spot
from retrospeedlab.games.hushbeat.codes import CAUGHT, OVER, WON, WORLD
from retrospeedlab.games.hushbeat.flow import advance, power_on
from retrospeedlab.games.hushbeat.layout import CLEARED, HEIST, MODE, PREVIOUS_BUTTONS, ROOM
from retrospeedlab.games.hushbeat.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.hushbeat.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.hushbeat.stage import in_endless
from retrospeedlab.games.hushbeat.tuning import TILE
from retrospeedlab.games.shared.pad import pad_bits
from retrospeedlab.games.shared.ram import word

TITLE = "Hushbeat"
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
    return word(ram, CLEARED) if in_endless(ram) else ram[HEIST]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return in_endless(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in WORLD:
        return None
    x, y = hero_spot(ram)
    return ram[ROOM], x + TILE // 2, y + TILE // 2


def camera(ram: bytes) -> tuple[int, int]:
    return 0, 0


def dead(ram: bytes) -> bool:
    return ram[MODE] in (CAUGHT, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
