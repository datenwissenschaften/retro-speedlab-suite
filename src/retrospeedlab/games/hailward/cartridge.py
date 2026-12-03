from retrospeedlab.games.hailward import audio, view
from retrospeedlab.games.hailward.beam import aim
from retrospeedlab.games.hailward.codes import INTRO, LOST, OVER, WON, WORLD
from retrospeedlab.games.hailward.flow import advance, power_on
from retrospeedlab.games.hailward.layout import MODE, PREVIOUS_BUTTONS, WAVE
from retrospeedlab.games.hailward.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.hailward.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.hailward.stage import cleared, in_endless
from retrospeedlab.games.hailward.trig import UNIT, direction
from retrospeedlab.games.hailward.tuning import LANTERN_X, LANTERN_Y
from retrospeedlab.games.shared.pad import pad_bits

TITLE = "Hailward"
VERSION = "1.0.2"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES
BEAM_MARK = 40
SHOWN = WORLD | {INTRO}


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram, unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: bytes) -> int:
    return cleared(ram) if in_endless(ram) else ram[WAVE]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return in_endless(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in SHOWN:
        return None
    dx, dy = direction(aim(ram))
    return ram[WAVE], LANTERN_X + dx * BEAM_MARK // UNIT, LANTERN_Y + dy * BEAM_MARK // UNIT


def camera(ram: bytes) -> tuple[int, int]:
    return 0, 0


def dead(ram: bytes) -> bool:
    return ram[MODE] in (LOST, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
