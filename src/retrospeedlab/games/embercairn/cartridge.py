from retrospeedlab.games.embercairn import audio, view
from retrospeedlab.games.embercairn.actors import HALF, LIFT
from retrospeedlab.games.embercairn.codes import CLEAR, DEFEAT, OVER, PLAY, SNUFF, WON
from retrospeedlab.games.embercairn.endless_run import quotas_banked
from retrospeedlab.games.embercairn.flow import advance, power_on
from retrospeedlab.games.embercairn.harm import hero_point
from retrospeedlab.games.embercairn.layout import MODE, NIGHT, PREVIOUS_BUTTONS
from retrospeedlab.games.embercairn.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.embercairn.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.embercairn.stage import in_endless
from retrospeedlab.games.embercairn.tuning import PLAYFIELD_TOP
from retrospeedlab.games.shared.pad import pad_bits

TITLE = "Embercairn"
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
    return quotas_banked(ram) if in_endless(ram) else ram[NIGHT]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return in_endless(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in (PLAY, CLEAR, DEFEAT):
        return None
    x, y = hero_point(ram)
    return ram[NIGHT], x, PLAYFIELD_TOP + y - LIFT + HALF


def camera(ram: bytes) -> tuple[int, int]:
    return 0, 0


def dead(ram: bytes) -> bool:
    return ram[MODE] in (SNUFF, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
