from retrospeedlab.games.saltskid import audio, view
from retrospeedlab.games.saltskid.camera import camera as view_camera
from retrospeedlab.games.saltskid.codes import ENDLESS_OVER, LOST, WON, WORLD
from retrospeedlab.games.saltskid.flow import advance, power_on
from retrospeedlab.games.saltskid.layout import ENDLESS, MODE, PREVIOUS_BUTTONS
from retrospeedlab.games.saltskid.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.saltskid.racers import lift
from retrospeedlab.games.saltskid.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.saltskid.skiff import load_skiff
from retrospeedlab.games.saltskid.stage import race_number
from retrospeedlab.games.saltskid.tuning import HUD_HEIGHT
from retrospeedlab.games.shared.pad import pad_bits

TITLE = "Saltskid"
VERSION = "1.1.3"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram, unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: bytes) -> int:
    return race_number(ram)


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return bool(ram[ENDLESS])


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in WORLD:
        return None
    skiff = load_skiff(ram)
    return level(ram), skiff.px, skiff.py + HUD_HEIGHT - lift(skiff)


def camera(ram: bytes) -> tuple[int, int]:
    return view_camera(ram)


def dead(ram: bytes) -> bool:
    return ram[MODE] in (LOST, ENDLESS_OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
