from retrospeedlab.games.caromfist import audio, view
from retrospeedlab.games.caromfist.actorsview import BODY_HALF, BODY_HEIGHT, LYING_DROP
from retrospeedlab.games.caromfist.body import camera as street_camera
from retrospeedlab.games.caromfist.body import hero_spot
from retrospeedlab.games.caromfist.codes import DOWN, OVER, WON, WORLD, WRECKED
from retrospeedlab.games.caromfist.districts import BOSS_LOCK, LOCKS_PER_DISTRICT
from retrospeedlab.games.caromfist.flow import advance, power_on
from retrospeedlab.games.caromfist.layout import DISTRICT, HERO_Z, LOCK, MODE, PREVIOUS_BUTTONS
from retrospeedlab.games.caromfist.layout import RAM_SIZE as LAYOUT_RAM_SIZE
from retrospeedlab.games.caromfist.sheet import SPRITES as SHEET_SPRITES
from retrospeedlab.games.caromfist.stage import cleared, in_endless
from retrospeedlab.games.shared.pad import pad_bits

TITLE = "Caromfist"
VERSION = "2.0.4"
RAM_SIZE = LAYOUT_RAM_SIZE
SPRITES = SHEET_SPRITES
KNOCKED = (DOWN, WRECKED)


def reset(ram: bytearray, unlocked: bool) -> None:
    power_on(ram, unlocked)


def step(ram: bytearray, buttons: tuple[bool, ...]) -> None:
    held = pad_bits(buttons)
    advance(ram, held, held & ~ram[PREVIOUS_BUTTONS])
    ram[PREVIOUS_BUTTONS] = held


def level(ram: bytes) -> int:
    return cleared(ram) if in_endless(ram) else ram[DISTRICT]


def won(ram: bytes) -> bool:
    return ram[MODE] in WON


def endless(ram: bytes) -> bool:
    return in_endless(ram)


def hero(ram: bytes) -> tuple[int, int, int] | None:
    if ram[MODE] not in WORLD:
        return None
    x, y = hero_spot(ram)
    area = ram[DISTRICT] * LOCKS_PER_DISTRICT + min(ram[LOCK], BOSS_LOCK)
    if ram[MODE] in KNOCKED:
        return area, x, y - BODY_HALF - LYING_DROP + BODY_HEIGHT // 2
    return area, x, y - ram[HERO_Z] - BODY_HEIGHT // 2


def camera(ram: bytes) -> tuple[int, int]:
    return street_camera(ram), 0


def dead(ram: bytes) -> bool:
    return ram[MODE] in (*KNOCKED, OVER)


def draw(ram: bytes) -> None:
    view.draw(ram)


def load_assets() -> None:
    view.load_assets()
    audio.load_sounds()


def play_sound(ram: bytes) -> None:
    audio.play_sound(ram)
