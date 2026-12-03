from retrospeedlab.games.drumfort.cast import FOES
from retrospeedlab.games.drumfort.codes import CORK, CORKED
from retrospeedlab.games.drumfort.effects import signal
from retrospeedlab.games.drumfort.harm import damage
from retrospeedlab.games.drumfort.layout import FOE_KIND, SHOT_KIND, SHOT_LANE, SHOT_SIZE, SHOT_SLOTS, SHOT_X, SHOTS
from retrospeedlab.games.drumfort.roster import foe_x, foes_in_lane
from retrospeedlab.games.drumfort.tuning import CORK_REACH, CORK_SPEED, SCREEN_RIGHT
from retrospeedlab.games.shared.ram import set_word, word

SHOT_BASES = tuple(range(SHOTS, SHOTS + SHOT_SLOTS * SHOT_SIZE, SHOT_SIZE))
CORK_DAMAGE = 1
OFF_SCREEN = 264


def fire_cork(ram: bytearray, lane: int, x: int) -> bool:
    for base in SHOT_BASES:
        if not ram[base + SHOT_KIND]:
            ram[base + SHOT_KIND], ram[base + SHOT_LANE] = CORK, lane
            set_word(ram, base + SHOT_X, x)
            signal(ram, CORKED)
            return True
    return False


def struck_foe(ram: bytearray, lane: int, x: int) -> int | None:
    touching = [
        base
        for base in foes_in_lane(ram, lane)
        if abs(foe_x(ram, base) - x) <= FOES[ram[base + FOE_KIND]].half_width + CORK_REACH
    ]
    return min(touching, key=lambda base: foe_x(ram, base)) if touching else None


def update_shot(ram: bytearray, base: int) -> None:
    x = word(ram, base + SHOT_X) + CORK_SPEED
    if x >= OFF_SCREEN:
        ram[base : base + SHOT_SIZE] = bytes(SHOT_SIZE)
        return
    set_word(ram, base + SHOT_X, x)
    if x > SCREEN_RIGHT:
        return
    target = struck_foe(ram, ram[base + SHOT_LANE], x)
    if target is not None:
        ram[base : base + SHOT_SIZE] = bytes(SHOT_SIZE)
        damage(ram, target, CORK_DAMAGE, False)


def update_shots(ram: bytearray) -> None:
    for base in SHOT_BASES:
        if ram[base + SHOT_KIND]:
            update_shot(ram, base)
