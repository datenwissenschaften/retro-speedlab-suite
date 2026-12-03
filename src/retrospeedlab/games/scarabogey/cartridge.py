from retrospeedlab.games.scarabogey import audio, view
from retrospeedlab.games.scarabogey.ball import load_ball
from retrospeedlab.games.scarabogey.ballview import lift
from retrospeedlab.games.scarabogey.camera import camera_top
from retrospeedlab.games.scarabogey.codes import AIM, BUST, ENDLESS_OVER, METER, ROLL, SPLASH, WON
from retrospeedlab.games.scarabogey.flow import advance, power_on
from retrospeedlab.games.scarabogey.layout import ENDLESS, HOLE, MODE, PREVIOUS_BUTTONS
from retrospeedlab.games.scarabogey.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.scarabogey.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.scarabogey.stage import hole_number, hole_of
from retrospeedlab.games.scarabogey.tuning import HUD_HEIGHT
from retrospeedlab.games.shared.pad import pad_bits

TITLE = "Scarabogey"
VERSION = "2.0.4"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES
BALL_SHOWN = frozenset({AIM, METER, ROLL, SPLASH, BUST})


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram, unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: bytes) -> int:
    return hole_number(ram)


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return bool(ram[ENDLESS])


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in BALL_SHOWN:
        return None
    ball = load_ball(ram)
    return ram[HOLE], ball.px, ball.py + HUD_HEIGHT - lift(ball)


def camera(ram: bytes) -> tuple[int, int]:
    return 0, camera_top(ram, hole_of(ram))


def dead(ram: bytes) -> bool:
    return ram[MODE] in (BUST, ENDLESS_OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
