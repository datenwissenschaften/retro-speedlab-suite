from retrospeedlab.games.milkhop import audio, view
from retrospeedlab.games.milkhop.actorsview import hop_spot, pose
from retrospeedlab.games.milkhop.codes import LOST, OVER, SPILL, WON, WORLD
from retrospeedlab.games.milkhop.flow import advance, power_on
from retrospeedlab.games.milkhop.layout import MODE, PREVIOUS_BUTTONS
from retrospeedlab.games.milkhop.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.milkhop.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.milkhop.sheet import spot
from retrospeedlab.games.milkhop.stage import cleared, district_index, in_endless
from retrospeedlab.games.milkhop.tuning import FIELD_TOP, TILE
from retrospeedlab.games.milkhop.view import scroll
from retrospeedlab.games.shared.pad import pad_bits

TITLE = "Milkhop"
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
    return cleared(ram) if in_endless(ram) else district_index(ram)


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return in_endless(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in WORLD:
        return None
    x, y, lift = hop_spot(ram, FIELD_TOP)
    return level(ram), x + TILE // 2, y + TILE - spot(pose(ram)).height // 2 - lift


def camera(ram: bytes) -> tuple[int, int]:
    return 0, -scroll(ram)


def dead(ram: bytes) -> bool:
    return ram[MODE] in (LOST, SPILL, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
