from retrospeedlab.games.goose_joust.arenas import Arena
from retrospeedlab.games.goose_joust.body import place, set_velocity, spot, velocity
from retrospeedlab.games.goose_joust.codes import HURT, SPLASH, TUMBLE
from retrospeedlab.games.goose_joust.effects import feathers, shake
from retrospeedlab.games.goose_joust.eggs import splash
from retrospeedlab.games.goose_joust.layout import (
    BODY_Y,
    HERO,
    HITS_TAKEN,
    INVULNERABLE,
    LIVES,
    MODE,
    MODE_TIMER,
    TUMBLES,
)
from retrospeedlab.games.goose_joust.palette import WHITE
from retrospeedlab.games.goose_joust.tuning import GRAVITY, INVULNERABLE_FRAMES, MAX_FALL, SINK, SUB, TUMBLE_FRAMES
from retrospeedlab.games.shared.ram import set_word, word

BYTE = 0xFF
TUMBLE_POP = -30
TUMBLE_SHAKE = 10
RESCUE_LIFT = -36
LOWEST_FALL = 400


def soaked(ram: bytearray, water: int | None) -> bool:
    return water is not None and spot(ram, HERO)[1] > water + SINK


def tumble(ram: bytearray, water: int | None) -> int:
    x, y = spot(ram, HERO)
    if soaked(ram, water) and water is not None:
        splash(ram, x, water)
    ram[LIVES] = max(0, ram[LIVES] - 1)
    ram[TUMBLES] = min(BYTE, ram[TUMBLES] + 1)
    ram[HITS_TAKEN] = min(BYTE, ram[HITS_TAKEN] + 1)
    feathers(ram, x, y - 8, WHITE)
    shake(ram, TUMBLE_SHAKE)
    set_velocity(ram, HERO, 0, TUMBLE_POP)
    ram[MODE], ram[MODE_TIMER] = TUMBLE, TUMBLE_FRAMES
    return HURT


def rescue(ram: bytearray, water: int) -> int:
    set_word(ram, HERO + BODY_Y, water * SUB)
    set_velocity(ram, HERO, 0, RESCUE_LIFT)
    return SPLASH


def fall(ram: bytearray) -> None:
    vy = min(MAX_FALL, velocity(ram, HERO)[1] + GRAVITY)
    set_velocity(ram, HERO, 0, vy)
    set_word(ram, HERO + BODY_Y, min(LOWEST_FALL * SUB, max(0, word(ram, HERO + BODY_Y) + vy)))


def respawn(ram: bytearray, arena: Arena) -> None:
    place(ram, HERO, *arena.start)
    ram[INVULNERABLE] = INVULNERABLE_FRAMES
