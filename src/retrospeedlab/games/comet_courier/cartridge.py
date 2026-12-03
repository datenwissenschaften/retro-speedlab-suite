from retrospeedlab.games.comet_courier import audio, view
from retrospeedlab.games.comet_courier.codes import CLEAR, DYING, GAME_OVER, PLAY, WON
from retrospeedlab.games.comet_courier.flow import advance, power_on
from retrospeedlab.games.comet_courier.layout import CAMERA_X, ENDLESS, ENDLESS_CLEARED, LEVEL, MODE, PREVIOUS_BUTTONS
from retrospeedlab.games.comet_courier.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.comet_courier.pip import load_pip
from retrospeedlab.games.comet_courier.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.comet_courier.tuning import PLAYER_HEIGHT, PLAYER_WIDTH, PLAYFIELD_TOP
from retrospeedlab.games.shared.pad import pad_bits
from retrospeedlab.games.shared.ram import word

TITLE = "Pip Express"
VERSION = "2.0.5"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES
TAKES = audio.TAKES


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
    if ram[MODE] not in (PLAY, DYING, CLEAR):
        return None
    pip = load_pip(ram)
    return ram[LEVEL], pip.left + PLAYER_WIDTH // 2, PLAYFIELD_TOP + pip.top + PLAYER_HEIGHT // 2


def camera(ram: bytes) -> tuple[int, int]:
    return word(ram, CAMERA_X), 0


def dead(ram: bytes) -> bool:
    return ram[MODE] in (DYING, GAME_OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)


def load_take(take: str) -> None:
    audio.load_take(take)
