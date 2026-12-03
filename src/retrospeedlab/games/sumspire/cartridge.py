from retrospeedlab.games.shared.pad import pad_bits
from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.sumspire import audio, view
from retrospeedlab.games.sumspire.art import GLUB_CANVASES
from retrospeedlab.games.sumspire.codes import DYING, ENDLESS_OVER, GAME_OVER, WON, WORLD
from retrospeedlab.games.sumspire.flow import advance, power_on
from retrospeedlab.games.sumspire.glub import load_glub
from retrospeedlab.games.sumspire.layout import ENDLESS, ENDLESS_CLEARED, FLOOR, LEVEL, MODE, PREVIOUS_BUTTONS
from retrospeedlab.games.sumspire.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.sumspire.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.sumspire.tuning import PLAYFIELD_TOP

TITLE = "Sumspire"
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
    return word(ram, ENDLESS_CLEARED) if ram[ENDLESS] else ram[LEVEL]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return bool(ram[ENDLESS])


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in WORLD:
        return None
    glub = load_glub(ram)
    height = GLUB_CANVASES[glub.size][1]
    return ram[FLOOR], glub.center_x, PLAYFIELD_TOP + glub.bottom + 1 - height + height // 2


def camera(ram: bytes) -> tuple[int, int]:
    return 0, 0


def dead(ram: bytes) -> bool:
    return ram[MODE] in (DYING, GAME_OVER, ENDLESS_OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
