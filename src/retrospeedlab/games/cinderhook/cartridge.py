from retrospeedlab.games.cinderhook import audio, view
from retrospeedlab.games.cinderhook.actors import SPRITE_TOP
from retrospeedlab.games.cinderhook.codes import DYING, OVER, WON, WORLD
from retrospeedlab.games.cinderhook.flow import advance, power_on
from retrospeedlab.games.cinderhook.layout import (
    CAMERA_X,
    ENDLESS,
    ENDLESS_CLEARED,
    MODE,
    PREVIOUS_BUTTONS,
    STAGE,
    UNLOCKED,
)
from retrospeedlab.games.cinderhook.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.cinderhook.motion import hero_pixel
from retrospeedlab.games.cinderhook.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.cinderhook.sheet import spot
from retrospeedlab.games.cinderhook.tuning import PLAYFIELD_TOP
from retrospeedlab.games.shared.pad import pad_bits
from retrospeedlab.games.shared.ram import Memory, word

TITLE = "Cinderhook"
VERSION = "2.0.4"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES
FLICK_HALF_HEIGHT = spot("Flick stand").height // 2


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram)
    ram[UNLOCKED] = int(unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: Memory) -> int:
    return word(ram, ENDLESS_CLEARED) if ram[ENDLESS] else ram[STAGE]


def won(ram: Memory) -> bool:
    return ram[MODE] in WON


def endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def hero(ram: Memory) -> tuple[int, int, int] | None:
    if ram[MODE] not in WORLD:
        return None
    x, y = hero_pixel(ram)
    return ram[STAGE], x, PLAYFIELD_TOP + y - SPRITE_TOP + FLICK_HALF_HEIGHT


def camera(ram: Memory) -> tuple[int, int]:
    return word(ram, CAMERA_X), 0


def dead(ram: Memory) -> bool:
    return ram[MODE] in (DYING, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
