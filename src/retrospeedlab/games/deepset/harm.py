from retrospeedlab.games.deepset.body import hero_center, hero_pixel
from retrospeedlab.games.deepset.codes import DIE, DYING, EMBER, HURT, PLAY, SLAG, SPARK, SPIKES
from retrospeedlab.games.deepset.effects import burst, shake, signal
from retrospeedlab.games.deepset.grid import Depth
from retrospeedlab.games.deepset.layout import (
    COMBO,
    DEATHS,
    DEPTH,
    DEPTH_DEATHS,
    HERO_VY,
    HP,
    IFRAMES,
    MODE,
    MODE_TIMER,
)
from retrospeedlab.games.deepset.terrain import box_codes
from retrospeedlab.games.deepset.tuning import (
    COUNT_LIMIT,
    DYING_FRAMES,
    HERO_HEIGHT,
    HERO_WIDTH,
    HURT_BOUNCE,
    MERCY_FRAMES,
)
from retrospeedlab.games.shared.ram import set_word, word

HURT_SHAKE = 6
DEATH_SHAKE = 10
BYTE_LIMIT = 0xFF


def die(ram: bytearray) -> None:
    ram[MODE], ram[MODE_TIMER] = DYING, DYING_FRAMES
    ram[COMBO] = 0
    set_word(ram, DEATHS, min(COUNT_LIMIT, word(ram, DEATHS) + 1))
    ram[DEPTH_DEATHS + ram[DEPTH]] = min(BYTE_LIMIT, ram[DEPTH_DEATHS + ram[DEPTH]] + 1)
    signal(ram, DIE)
    shake(ram, DEATH_SHAKE)
    burst(ram, hero_center(ram), SPARK, 10, 14)
    burst(ram, hero_center(ram), EMBER, 6, 10)


def hurt(ram: bytearray) -> None:
    if ram[IFRAMES] or ram[MODE] != PLAY:
        return
    ram[HP] = max(0, ram[HP] - 1)
    if not ram[HP]:
        die(ram)
        return
    ram[IFRAMES] = MERCY_FRAMES
    set_word(ram, HERO_VY, -HURT_BOUNCE)
    signal(ram, HURT)
    shake(ram, HURT_SHAKE)
    burst(ram, hero_center(ram), SPARK, 6, 10)


def check_hazards(ram: bytearray, depth: Depth) -> None:
    x, y = hero_pixel(ram)
    feet = box_codes(ram, depth, (x + 1, y, HERO_WIDTH - 2, HERO_HEIGHT + 1))
    body = box_codes(ram, depth, (x + 1, y + 2, HERO_WIDTH - 2, HERO_HEIGHT - 2))
    if SPIKES in feet or SLAG in body:
        die(ram)
