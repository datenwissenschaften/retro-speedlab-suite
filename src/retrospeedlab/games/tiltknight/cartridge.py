from retrospeedlab.games.shared.pad import pad_bits
from retrospeedlab.games.tiltknight import audio, view
from retrospeedlab.games.tiltknight.ball import ball_point
from retrospeedlab.games.tiltknight.codes import BALL_MODES, DROP, INTRO, OVER, WON
from retrospeedlab.games.tiltknight.flow import advance, power_on
from retrospeedlab.games.tiltknight.layout import FLOOR, MODE, PREVIOUS_BUTTONS, TOP_FLOOR
from retrospeedlab.games.tiltknight.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.tiltknight.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.tiltknight.stage import cleared, in_endless

TITLE = "Tiltknight"
VERSION = "1.0.4"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram, unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: bytes) -> int:
    return cleared(ram) if in_endless(ram) else ram[TOP_FLOOR]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return in_endless(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in BALL_MODES | {INTRO}:
        return None
    return ram[FLOOR], *ball_point(ram)


def camera(ram: bytes) -> tuple[int, int]:
    return 0, 0


def dead(ram: bytes) -> bool:
    return ram[MODE] in (DROP, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
