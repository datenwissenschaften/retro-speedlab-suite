from retrospeedlab.games.blinkwisp import audio, view
from retrospeedlab.games.blinkwisp.actors import SPRITE_LIFT
from retrospeedlab.games.blinkwisp.body import hero_center
from retrospeedlab.games.blinkwisp.codes import DYING, OVER, WON, WORLD
from retrospeedlab.games.blinkwisp.endless_run import cleared
from retrospeedlab.games.blinkwisp.endless_run import endless as endless_run
from retrospeedlab.games.blinkwisp.flow import advance, power_on
from retrospeedlab.games.blinkwisp.layout import AREA, MODE, PREVIOUS_BUTTONS, ROOM, UNLOCKED
from retrospeedlab.games.blinkwisp.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.blinkwisp.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.blinkwisp.sheet import spot
from retrospeedlab.games.blinkwisp.tuning import PLAYFIELD_TOP
from retrospeedlab.games.shared.pad import pad_bits

TITLE = "Blinkwisp"
VERSION = "3.0.3"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES
ROOM_BITS = 8
NELL_HALF_HEIGHT = spot("Nell down").height // 2


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram)
    ram[UNLOCKED] = int(unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: bytes) -> int:
    return cleared(ram) if endless_run(ram) else ram[AREA]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return endless_run(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in WORLD:
        return None
    x, y = hero_center(ram)
    return ram[AREA] << ROOM_BITS | ram[ROOM], x, PLAYFIELD_TOP + y - SPRITE_LIFT + NELL_HALF_HEIGHT


def camera(ram: bytes) -> tuple[int, int]:
    x, y = view.slide(ram)
    return -x, -y


def dead(ram: bytes) -> bool:
    return ram[MODE] in (DYING, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
