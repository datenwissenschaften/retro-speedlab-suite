from retrospeedlab.games.fusehop import audio, view
from retrospeedlab.games.fusehop.actorsview import hop_lift
from retrospeedlab.games.fusehop.codes import COLLAPSE, FINALE, LOST, OVER, WON, WORLD
from retrospeedlab.games.fusehop.flow import advance, power_on
from retrospeedlab.games.fusehop.grid import screen_point
from retrospeedlab.games.fusehop.layout import CHAMBER, HERO_X, HERO_Y, MINE, MODE, PREVIOUS_BUTTONS
from retrospeedlab.games.fusehop.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.fusehop.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.fusehop.stage import cleared, in_endless
from retrospeedlab.games.shared.pad import pad_bits

TITLE = "Kickback"
VERSION = "1.0.5"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES
SHOWN = WORLD - {FINALE}


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram, unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: bytes) -> int:
    return cleared(ram) if in_endless(ram) else ram[MINE]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return in_endless(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in SHOWN:
        return None
    x, y = screen_point((ram[HERO_X], ram[HERO_Y]))
    return ram[CHAMBER], x, y - hop_lift(ram)


def camera(ram: bytes) -> tuple[int, int]:
    return 0, 0


def dead(ram: bytes) -> bool:
    return ram[MODE] in (LOST, COLLAPSE, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
