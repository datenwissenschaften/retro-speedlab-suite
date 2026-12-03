from retrospeedlab.games.shared.pad import pad_bits
from retrospeedlab.games.windrung import audio, view
from retrospeedlab.games.windrung.actorsview import BALLOON_TOP
from retrospeedlab.games.windrung.art import BALLOON
from retrospeedlab.games.windrung.balloon import balloon_point
from retrospeedlab.games.windrung.codes import CLEAR, COLLAPSE, INTRO, LOST, OVER, PLAY, WON
from retrospeedlab.games.windrung.field import camera_x
from retrospeedlab.games.windrung.flow import advance, power_on
from retrospeedlab.games.windrung.layout import MODE, PREVIOUS_BUTTONS, SKY
from retrospeedlab.games.windrung.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.windrung.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.windrung.stage import cleared, current_course, delivery_index, in_endless
from retrospeedlab.games.windrung.tuning import FIELD_TOP

TITLE = "Windrung"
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
    return cleared(ram) if in_endless(ram) else ram[SKY]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return in_endless(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in (INTRO, PLAY, LOST, CLEAR):
        return None
    x, y = balloon_point(ram)
    return delivery_index(ram), x, FIELD_TOP + y - BALLOON_TOP + len(BALLOON) // 2


def camera(ram: bytes) -> tuple[int, int]:
    return camera_x(current_course(ram), balloon_point(ram)[0]), 0


def dead(ram: bytes) -> bool:
    return ram[MODE] in (LOST, COLLAPSE, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
