from retrospeedlab.games.counterfall import audio, view
from retrospeedlab.games.counterfall.actors import KIT_RISE, KIT_SIDE
from retrospeedlab.games.counterfall.codes import DYING, OVER, WON, WORLD
from retrospeedlab.games.counterfall.flow import advance, power_on
from retrospeedlab.games.counterfall.layout import (
    AREA,
    ENDLESS,
    ENDLESS_CLEARED,
    GRAVITY,
    MODE,
    PREVIOUS_BUTTONS,
    ROOM,
    UNLOCKED,
)
from retrospeedlab.games.counterfall.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.counterfall.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.counterfall.sheet import spot
from retrospeedlab.games.counterfall.solids import hero_pixel
from retrospeedlab.games.counterfall.tuning import PLAYFIELD_TOP
from retrospeedlab.games.shared.pad import pad_bits
from retrospeedlab.games.shared.ram import word

TITLE = "Counterfall"
VERSION = "2.0.4"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES
ROOM_BITS = 8
KIT = spot("Kit stand")


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram)
    ram[UNLOCKED] = int(unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: bytes) -> int:
    return word(ram, ENDLESS_CLEARED) if ram[ENDLESS] else ram[AREA]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return bool(ram[ENDLESS])


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in WORLD:
        return None
    x, y = hero_pixel(ram)
    top = PLAYFIELD_TOP + y - (0 if ram[GRAVITY] else KIT_RISE)
    return ram[AREA] << ROOM_BITS | ram[ROOM], x - KIT_SIDE + KIT.width // 2, top + KIT.height // 2


def camera(ram: bytes) -> tuple[int, int]:
    return 0, 0


def dead(ram: bytes) -> bool:
    return ram[MODE] in (DYING, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
