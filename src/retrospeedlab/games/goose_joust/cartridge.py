from retrospeedlab.games.goose_joust import audio, view
from retrospeedlab.games.goose_joust.actorsview import TALL
from retrospeedlab.games.goose_joust.body import spot
from retrospeedlab.games.goose_joust.codes import OVER, TUMBLE, WON, WORLD
from retrospeedlab.games.goose_joust.flow import advance, power_on
from retrospeedlab.games.goose_joust.layout import ARENA, HERO, MODE, PREVIOUS_BUTTONS
from retrospeedlab.games.goose_joust.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.goose_joust.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.goose_joust.stage import cleared, in_endless
from retrospeedlab.games.goose_joust.tuning import ARENA_TOP
from retrospeedlab.games.shared.pad import pad_bits

TITLE = "Goose Joust"
VERSION = "1.0.2"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram, unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: bytes) -> int:
    return cleared(ram) if in_endless(ram) else ram[ARENA]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return in_endless(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in WORLD:
        return None
    x, y = spot(ram, HERO)
    return ram[ARENA], x, ARENA_TOP + y - TALL // 2


def camera(ram: bytes) -> tuple[int, int]:
    return 0, 0


def dead(ram: bytes) -> bool:
    return ram[MODE] in (TUMBLE, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
