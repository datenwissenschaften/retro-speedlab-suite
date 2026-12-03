from retrospeedlab.games.deepset import audio, view
from retrospeedlab.games.deepset.body import hero_pixel
from retrospeedlab.games.deepset.camera import camera_top
from retrospeedlab.games.deepset.codes import DYING, ENDED, WON, WORLD
from retrospeedlab.games.deepset.endless import cleared, in_endless
from retrospeedlab.games.deepset.flow import advance, power_on
from retrospeedlab.games.deepset.layout import DEPTH, MODE, PREVIOUS_BUTTONS
from retrospeedlab.games.deepset.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.deepset.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.deepset.tuning import HERO_HEIGHT, HERO_WIDTH, PLAYFIELD_TOP
from retrospeedlab.games.shared.pad import pad_bits

TITLE = "Deepset"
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
    return cleared(ram) if in_endless(ram) else ram[DEPTH]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return in_endless(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in WORLD:
        return None
    x, y = hero_pixel(ram)
    return ram[DEPTH], x + HERO_WIDTH // 2, PLAYFIELD_TOP + y + HERO_HEIGHT // 2


def camera(ram: bytes) -> tuple[int, int]:
    return 0, camera_top(ram)


def dead(ram: bytes) -> bool:
    return ram[MODE] in (DYING, ENDED)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
