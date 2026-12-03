from retrospeedlab.games.keytooth import audio, view
from retrospeedlab.games.keytooth.actors import HALF, TINE_LIFT
from retrospeedlab.games.keytooth.codes import OVER, SHATTER, WON, WORLD
from retrospeedlab.games.keytooth.endless_run import floors_cleared
from retrospeedlab.games.keytooth.flow import advance, power_on
from retrospeedlab.games.keytooth.harm import hero_point
from retrospeedlab.games.keytooth.layout import DEPTH, MODE, PREVIOUS_BUTTONS, ROOM
from retrospeedlab.games.keytooth.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.keytooth.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.keytooth.stage import in_endless
from retrospeedlab.games.keytooth.tuning import PLAYFIELD_TOP
from retrospeedlab.games.keytooth.view import slide
from retrospeedlab.games.shared.pad import pad_bits

TITLE = "Keytooth"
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
    return floors_cleared(ram) if in_endless(ram) else ram[DEPTH]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return in_endless(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in WORLD:
        return None
    x, y = hero_point(ram)
    return ram[ROOM], x, PLAYFIELD_TOP + y - TINE_LIFT + HALF


def camera(ram: bytes) -> tuple[int, int]:
    x, y = slide(ram)
    return -x, -y


def dead(ram: bytes) -> bool:
    return ram[MODE] in (SHATTER, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
