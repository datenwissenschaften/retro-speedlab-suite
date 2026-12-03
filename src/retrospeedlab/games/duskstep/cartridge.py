from retrospeedlab.games.duskstep import audio, view
from retrospeedlab.games.duskstep.codes import DROP, LOST, OVER, WON, WORLD
from retrospeedlab.games.duskstep.flow import advance, power_on
from retrospeedlab.games.duskstep.fox import camera as view_left
from retrospeedlab.games.duskstep.fox import layer, screen_spot
from retrospeedlab.games.duskstep.layout import MODE, PREVIOUS_BUTTONS
from retrospeedlab.games.duskstep.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.duskstep.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.duskstep.stage import cleared, in_endless, route_index
from retrospeedlab.games.shared.pad import pad_bits

TITLE = "Duskstep"
VERSION = "1.0.3"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram, unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: bytes) -> int:
    return cleared(ram) if in_endless(ram) else route_index(ram)


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return in_endless(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in WORLD:
        return None
    x, y = screen_spot(ram, layer(ram))
    return route_index(ram), x + view_left(ram), y


def camera(ram: bytes) -> tuple[int, int]:
    return view_left(ram), 0


def dead(ram: bytes) -> bool:
    return ram[MODE] in (LOST, DROP, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
